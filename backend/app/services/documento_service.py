# Orquestra o ciclo de vida dos documentos: valida a matrícula, delega as regras de permissão
# à DocumentoPolicy, delega o disco ao ArquivoStorage e delega as regras pedagógicas de cada
# nível de ensino ao plugin ativo (Hot Spots injetados via dependencies.py).
#
# FROZEN SPOT: o algoritmo de cada caso de uso (Template Method) mora aqui e nunca muda.
# HOT SPOT: tudo que é vocabulário, prompt, rubrica ou curadoria vem do NivelEnsinoPlugin.

from pathlib import Path

from fastapi import UploadFile

from app.core.framework.contracts import NivelEnsinoPlugin
from app.core.utils.search_helper import buscar_links_por_termos, buscar_links_detalhados
from app.models import Usuario, Documento, TipoDocumento, UserRole
from app.repositories.documento_repository import DocumentoRepository
from app.repositories.matricula_repository import MatriculaRepository
from app.schemas.documento_schemas import (
    MatriculaDocumentosResponse,
    DocumentoResponse,
    ResumoIAResponse,
    IAResumoInternal,
)
from app.core.exceptions import (
    PermissaoNegadaError,
    RecursoNaoEncontradoError
)
from app.core.utils.storage import ArquivoStorage
from app.core.utils.pdf_extractor import PDFExtractor
from app.services.ia.ia_client import GroqClient
from app.services.documento_permissions import DocumentoPolicy
from app.schemas.ia_schemas import (
    TutorAlunoResponse,
    IATutorAlunoInternal,
    IAAdaptacaoInternal,
    IAAcessibilidadeInternal,
)


class DocumentoService:
    def __init__(
        self,
        documento_repo: DocumentoRepository,
        matricula_repo: MatriculaRepository,
        policy: DocumentoPolicy,
        pdf_extractor: PDFExtractor,
        ia_client: GroqClient,
        storage: ArquivoStorage,
        # --- HOT SPOTS: o nível de ensino plugado define prompt, rubrica e curadoria ---
        plugin: NivelEnsinoPlugin,
    ):
        self.documento_repo = documento_repo
        self.matricula_repo = matricula_repo
        self.policy = policy
        self.pdf_extractor = pdf_extractor
        self.ia_client = ia_client
        self.storage = storage
        self.plugin = plugin

    # --- 1. UPLOAD DE DOCUMENTO ---
    # FROZEN SPOT: validação de vínculo, gravação em disco e persistência de metadados.
    def salvar_documento(
        self,
        matricula_id: int,
        titulo: str,
        tipo: TipoDocumento,
        arquivo: UploadFile,
        usuario_logado: Usuario
    ) -> Documento:
        # Busca a matrícula no banco
        matricula = self.matricula_repo.buscar_por_id(matricula_id)
        if not matricula:
            raise RecursoNaoEncontradoError(f"Matrícula com ID '{matricula_id}' não encontrada.")

        # Regra de Apenas o Aluno da matrícula pode enviar pro Professor / apenas o Professor pro Aluno
        self.policy.exigir_envio_permitido(usuario_logado, matricula)

        # Grava o arquivo físico no disco com nome único
        caminho_destino = self.storage.salvar_upload(arquivo)

        # Cria a entidade Documento e registra no banco
        novo_documento = Documento(
            titulo=titulo.strip(),
            tipo=tipo,
            caminho_arquivo=caminho_destino,
            matricula_id=matricula.id,
            remetente_id=usuario_logado.id
        )

        return self.documento_repo.salvar(novo_documento)

    # --- 2. LISTAGEM EM DUAS LISTAS POR MATRÍCULA ---
    # FROZEN SPOT: controle de acesso baseado em relacionamento (aluno, professor, coordenador).
    def listar_documentos_matricula(
        self,
        matricula_id: int,
        usuario_logado: Usuario
    ) -> MatriculaDocumentosResponse:
        matricula = self.matricula_repo.buscar_por_id(matricula_id)
        if not matricula:
            raise RecursoNaoEncontradoError(f"Matrícula com ID '{matricula_id}' não encontrada.")

        # Regra de Acesso: Aluno da matrícula, Professor da matrícula e Coordenadores
        if not self.policy.pode_visualizar_matricula(usuario_logado, matricula):
            raise PermissaoNegadaError("Você não tem permissão para visualizar os documentos desta matrícula.")

        documentos = self.documento_repo.listar_por_matricula(matricula_id)

        # Separa exatamente nas duas listas
        enviados_aluno = []
        enviados_professor = []

        for doc in documentos:
            doc_schema = DocumentoResponse.model_validate(doc)
            if doc.remetente_id == matricula.aluno_id:
                enviados_aluno.append(doc_schema)
            elif doc.remetente_id == matricula.professor_id:
                enviados_professor.append(doc_schema)

        return MatriculaDocumentosResponse(
            matricula_id=matricula.id,
            enviados_pelo_aluno=enviados_aluno,
            enviados_pelo_professor=enviados_professor
        )

    # --- 3. DOWNLOAD DE DOCUMENTO ---
    # FROZEN SPOT: checagem de vínculo e resolução do arquivo físico.
    def obter_documento_para_download(
        self,
        documento_id: int,
        usuario_logado: Usuario
    ) -> tuple[str, str]:
        """
        Valida a segurança e retorna (caminho_fisico, nome_sugerido_para_download).
        """
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError(f"Documento com ID '{documento_id}' não encontrado.")

        matricula = documento.matricula
        if not matricula:
            raise RecursoNaoEncontradoError("Matrícula associada a este documento não foi localizada.")

        # Confere se o usuário logado tem permissão para baixar este documento
        if not self.policy.pode_baixar(usuario_logado, matricula):
            raise PermissaoNegadaError("Você não tem permissão para baixar este documento.")

        if not Path(documento.caminho_arquivo).exists():
            raise RecursoNaoEncontradoError("Arquivo físico não foi encontrado no servidor.")

        # Monta um nome amigável para o arquivo baixado
        extensao = Path(documento.caminho_arquivo).suffix
        nome_download = f"{documento.titulo}{extensao}"

        return documento.caminho_arquivo, nome_download

    # --- 4. DELETAR DOCUMENTOS ---
    # FROZEN SPOT: permissão de exclusão + remoção do disco e do banco.
    def deletar_documento(self, documento_id: int, usuario_logado: Usuario):
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError(f"Documento com ID '{documento_id}' não encontrado.")

        # Só quem enviou o documento ou o Coordenador pode apagá-lo
        if not self.policy.pode_excluir(usuario_logado, documento):
            raise PermissaoNegadaError("Você não tem permissão para excluir este documento.")

        # Remove o arquivo físico (se existir) e o registro do banco
        self.storage.remover(documento.caminho_arquivo)
        self.documento_repo.deletar(documento)

    # --- 5. RESUMO COM IA ---
    # FROZEN SPOT: busca o documento, checa permissão, extrai o PDF e dispara a IA.
    def gerar_resumo(self, documento_id: int, usuario_logado: Usuario) -> ResumoIAResponse:
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError("Documento não encontrado.")

        # Valida se quem está logado tem direito de ler o resumo
        if not self.policy.pode_acessar_resumo(documento, usuario_logado):
            raise PermissaoNegadaError("Você não tem permissão para acessar o resumo deste documento.")

        # Abre o arquivo PDF no disco e extrai todo o conteúdo de texto legível
        texto_cru = self.pdf_extractor.extrair_texto(documento.caminho_arquivo)
        if not texto_cru:
            raise ValueError("O documento está vazio ou é ilegível.")

        # [HOT SPOT] Instruções de resumo do nível de ensino (laudo, plano de aula, atividade...)
        prompt = self.plugin.resumo_strategy.construir_prompt(texto_cru, documento.tipo)

        # [FROZEN] Executa na IA com failover automático de chaves e valida o JSON
        dados_ia = self.ia_client.executar_estruturado(prompt, IAResumoInternal)

        # Se a IA sugeriu termos de estudo, faz buscas reais
        termos = dados_ia.termos_busca
        links_reais = buscar_links_por_termos(termos) if termos else []

        # Monta a resposta para o front-end
        return ResumoIAResponse(
            titulo_documento=dados_ia.titulo_documento,
            resumo_geral=dados_ia.resumo_geral,
            pontos_chave=dados_ia.pontos_chave,
            proximos_passos_ou_recomendacoes=dados_ia.proximos_passos_ou_recomendacoes,
            links_estudo=links_reais,
            aviso_ia=dados_ia.aviso_ia
        )

    # --- 6. TUTOR DE ESTUDOS PERSONALIZADO (VISÃO DO ALUNO) ---
    # FROZEN SPOT: Template Method da tutoria. O passo a passo é sempre o mesmo;
    # o plugin decide como o prompt é escrito e como os termos são refinados.
    def gerar_tutoria_documento(self, documento_id: int, usuario_logado: Usuario) -> TutorAlunoResponse:
        # [FROZEN] apenas estudantes
        if usuario_logado.role != UserRole.ALUNO:
            raise PermissaoNegadaError("O Tutor de Estudos Personalizado é exclusivo para alunos.")

        # [FROZEN] Confere se o documento da atividade existe no banco
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError("Atividade não encontrada.")

        # [FROZEN] Valida se quem está pedindo faz parte daquela matrícula (aluno, professor ou tutor)
        if not self.policy.pode_acessar_resumo(documento, usuario_logado):
            raise PermissaoNegadaError("Você não tem permissão para acessar esta atividade.")

        # [FROZEN] Extrai o texto bruto do PDF da atividade
        texto_atividade = self.pdf_extractor.extrair_texto(documento.caminho_arquivo)
        if not texto_atividade:
            raise ValueError("O arquivo da atividade está vazio ou é ilegível.")

        # [FROZEN] Preferências salvas na matrícula
        matricula = documento.matricula
        preferencias = (matricula.preferencias_do_aluno or "").strip() or "Nenhuma preferência específica cadastrada."

        # [FROZEN] Laudos médicos anexados na mesma matrícula
        resumo_laudo = self._coletar_laudos_matricula(
            matricula.id,
            vazio="Nenhum laudo médico anexado na disciplina.",
        )

        # [HOT SPOT] O nível de ensino constrói a persona/lógica do prompt de tutoria
        prompt = self.plugin.tutor_strategy.construir_prompt(
            texto_atividade=texto_atividade,
            resumo_laudo=resumo_laudo,
            preferencias=preferencias,
        )

        # [FROZEN] Executa na IA com failover automático de chaves
        try:
            dados_ia = self.ia_client.executar_estruturado(prompt, IATutorAlunoInternal)
        except Exception as e:
            raise RuntimeError(f"Falha ao gerar tutoria com a IA: {str(e)}")

        # [HOT SPOT] Refina os termos de busca conforme a faixa etária/nível de ensino
        termos_refinados = self.plugin.search_refiner.refinar_termos(
            termos=dados_ia.termos_busca_duckduckgo,
            contexto=f"{resumo_laudo} {preferencias}",
        )

        # [FROZEN] Busca links reais na web e devolve o contrato padrão
        links_reais = buscar_links_detalhados(termos_refinados)

        # Devolve o contrato completo para o front-end montar o modal do Tutor
        return TutorAlunoResponse(
            explicacao_pedagogica=dados_ia.explicacao_pedagogica,
            passo_a_passo_resolucao=dados_ia.passo_a_passo_resolucao,
            links_recomendados=links_reais
        )

    # --- 7. ADAPTAÇÃO INTELIGENTE DE MATERIAIS (VISÃO DO PROFESSOR E COORDENADOR) ---
    # FROZEN SPOT: permissão, PDF e laudos fixos; o plugin define as diretrizes e o foco.
    def gerar_adaptacao_documento(self, documento_id: int, usuario_logado: Usuario) -> IAAdaptacaoInternal:
        # A adaptação de materiais é um guia metodológico para quem ensina: professores e coordenadores
        if usuario_logado.role not in (UserRole.PROFESSOR, UserRole.COORDENADOR):
            raise PermissaoNegadaError("A adaptação de materiais é exclusiva para professores e coordenadores.")

        # Confere se o documento (plano de aula ou atividade) existe no banco
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError("Documento não encontrado.")

        # Valida se quem está pedindo faz parte daquela matrícula (aluno, professor ou coordenador)
        if not self.policy.pode_acessar_resumo(documento, usuario_logado):
            raise PermissaoNegadaError("Você não tem permissão para acessar este documento.")

        # Extrai o texto bruto do PDF do material pedagógico
        texto_material = self.pdf_extractor.extrair_texto(documento.caminho_arquivo)
        if not texto_material:
            raise ValueError("O arquivo do material está vazio ou é ilegível.")

        # Laudos médicos anexados na mesma matrícula dão contexto clínico à adaptação
        resumo_laudo = self._coletar_laudos_matricula(
            documento.matricula_id,
            vazio="Nenhum laudo médico anexado nesta matrícula.",
        )

        # [HOT SPOT] Instruções/diretrizes institucionais do nível de ensino
        prompt = self.plugin.adaptacao_strategy.construir_prompt(
            texto_material=texto_material,
            tipo_documento=documento.tipo,
            resumo_laudo=resumo_laudo,
        )

        # [FROZEN] Executa na IA com failover automático de chaves
        return self.ia_client.executar_estruturado(prompt, IAAdaptacaoInternal)

    # --- 8. TERMÔMETRO DE ACESSIBILIDADE DUA ---
    # FROZEN SPOT: permissão, PDF e validação do JSON; o plugin define a régua (0-100).
    def gerar_avaliacao_acessibilidade_documento(self, documento_id: int, current_user: Usuario) -> IAAcessibilidadeInternal:
        """
        Extrai o texto de um documento PDF cadastrado e executa a avaliação de acessibilidade DUA.
        Exclusivo para PROFESSOR e COORDENADOR.
        """
        if current_user.role not in (UserRole.PROFESSOR, UserRole.COORDENADOR):
            raise PermissaoNegadaError("A avaliação de acessibilidade é exclusiva para professores e coordenadores.")

        # 1. Busca o documento no banco de dados usando o repositório correto
        documento = self.documento_repo.buscar_por_id(documento_id)
        if not documento:
            raise RecursoNaoEncontradoError(f"Documento com ID '{documento_id}' não encontrado.")

        # 2. Checa a permissão de acesso ao documento
        if not self.policy.pode_acessar_resumo(documento, current_user):
            raise PermissaoNegadaError("Você não tem permissão para acessar este documento.")

        # 3. Extrai o texto do PDF usando o extrator injetado na classe
        texto_extraido = self.pdf_extractor.extrair_texto(documento.caminho_arquivo)
        if not texto_extraido or len(texto_extraido.strip()) < 10:
            raise ValueError("O arquivo do documento está vazio ou contém texto ilegível para análise.")

        # 4. [HOT SPOT] A rubrica do nível de ensino define os pesos e critérios do termômetro
        prompt = self.plugin.acessibilidade_rubrica.gerar_prompt_avaliacao(texto_extraido)

        # 5. [FROZEN] Executa na IA com failover e valida o schema
        return self.ia_client.executar_estruturado(prompt, IAAcessibilidadeInternal, max_tokens=500)

    # --- Auxiliares (Frozen Spots) ---

    # FROZEN SPOT: coleta os textos dos laudos médicos da matrícula, tolerando PDFs ilegíveis.
    def _coletar_laudos_matricula(self, matricula_id: int, vazio: str) -> str:
        todos_docs = self.documento_repo.listar_por_matricula(matricula_id)
        laudos_textos = []
        for doc in todos_docs:
            if doc.tipo == TipoDocumento.LAUDO_MEDICO:
                try:
                    txt = self.pdf_extractor.extrair_texto(doc.caminho_arquivo)
                    if txt:
                        laudos_textos.append(f"[{doc.titulo}]: {txt[:1000]}")
                except Exception:
                    # Se algum PDF de laudo falhar na leitura, ignora e segue sem travar o fluxo
                    pass

        return "\n".join(laudos_textos) if laudos_textos else vazio

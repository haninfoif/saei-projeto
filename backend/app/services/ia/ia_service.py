# Orquestra os três fluxos de IA que partem de texto livre: tutoria de estudos,
# adaptação de materiais e Termômetro DUA. Tanto os routers quanto o
# DocumentoService delegam para cá, então a sequência
# [HOT SPOT] -> [FROZEN] -> [HOT SPOT] -> [FROZEN] existe em um único lugar.
#
# FROZEN SPOT: a ordem dos passos e as travas de acesso (dirigidas pelas flags do
# nível de ensino) são do framework.
# HOT SPOT: persona, diretrizes, rubrica e refino de busca vêm do NivelEnsinoPlugin.

from app.core.exceptions import PermissaoNegadaError
from app.core.framework.contracts import NivelEnsinoPlugin
from app.core.utils.search_helper import buscar_links_detalhados
from app.models import TipoDocumento, Usuario, UserRole
from app.schemas.ia_schemas import (
    IAAcessibilidadeInternal,
    IAAdaptacaoInternal,
    IATutorAlunoInternal,
    TutorAlunoResponse,
)
from app.services.ia.ia_client import GroqClient

# Perfis que podem usar a tutoria quando o nível não a restringe ao aluno.
PAPEIS_COM_TUTORIA = (UserRole.ALUNO, UserRole.PROFESSOR, UserRole.COORDENADOR)


class IAService:
    def __init__(self, ia_client: GroqClient, plugin: NivelEnsinoPlugin):
        self.ia_client = ia_client
        # --- HOT SPOT: o nível de ensino plugado define prompt, rubrica, refino e flags ---
        self.plugin = plugin

    # --- Travas de acesso (FlagsNivel) ---

    # FROZEN SPOT: quem pode pedir tutoria é decidido pela flag do plugin, não pelo núcleo.
    def exigir_acesso_tutoria(self, usuario_logado: Usuario) -> None:
        flags = self.plugin.config.flags
        if flags.tutor_exclusivo_aluno:
            if usuario_logado.role != UserRole.ALUNO:
                raise PermissaoNegadaError(
                    "O Tutor de Estudos Personalizado é um recurso exclusivo para estudantes."
                )
        elif usuario_logado.role not in PAPEIS_COM_TUTORIA:
            raise PermissaoNegadaError(
                "Seu perfil não tem acesso ao Tutor de Estudos Personalizado."
            )

    # FROZEN SPOT: a adaptação é um guia de mediação, sempre de quem ensina.
    @staticmethod
    def exigir_acesso_adaptacao(usuario_logado: Usuario) -> None:
        if usuario_logado.role not in (UserRole.PROFESSOR, UserRole.COORDENADOR):
            raise PermissaoNegadaError(
                "A adaptação de materiais é exclusiva para professores e coordenadores."
            )

    # FROZEN SPOT: o Termômetro DUA também é uma ferramenta de docência/coordenação.
    @staticmethod
    def exigir_acesso_acessibilidade(usuario_logado: Usuario) -> None:
        if usuario_logado.role not in (UserRole.PROFESSOR, UserRole.COORDENADOR):
            raise PermissaoNegadaError(
                "A avaliação de acessibilidade é exclusiva para professores e coordenadores."
            )

    # FROZEN SPOT: normaliza textos opcionais que entram nos prompts.
    @staticmethod
    def _texto_ou_padrao(valor: str | None, padrao: str) -> str:
        return (valor or "").strip() or padrao

    # --- 1. TUTOR DE ESTUDOS PERSONALIZADO ---
    # FROZEN SPOT: Template Method da tutoria (trava -> prompt -> IA -> refino -> busca).
    def executar_tutoria(
        self,
        texto_atividade: str,
        usuario_logado: Usuario,
        resumo_laudo: str | None = None,
        preferencias: str | None = None,
        mensagem_laudo_ausente: str = "Nenhum laudo informado.",
        mensagem_preferencias_ausente: str = "Nenhuma preferência informada.",
    ) -> TutorAlunoResponse:
        # [FROZEN] Trava de acesso definida pelas flags do nível de ensino
        self.exigir_acesso_tutoria(usuario_logado)

        # [FROZEN] Flag do plugin: níveis que exigem laudo não geram tutoria sem ele
        laudo_informado = (resumo_laudo or "").strip()
        if not laudo_informado and self.plugin.config.flags.exige_laudo_para_tutoria:
            raise ValueError(
                "A tutoria de estudos deste nível de ensino exige um laudo médico anexado."
            )

        resumo_laudo = laudo_informado or mensagem_laudo_ausente
        preferencias = self._texto_ou_padrao(preferencias, mensagem_preferencias_ausente)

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

        return TutorAlunoResponse(
            explicacao_pedagogica=dados_ia.explicacao_pedagogica,
            passo_a_passo_resolucao=dados_ia.passo_a_passo_resolucao,
            links_recomendados=links_reais,
        )

    # --- 2. ADAPTAÇÃO INTELIGENTE DE MATERIAIS ---
    # FROZEN SPOT: permissão, prompt do plugin e chamada estruturada à IA.
    def executar_adaptacao(
        self,
        texto_material: str,
        tipo_documento: TipoDocumento,
        usuario_logado: Usuario,
        resumo_laudo: str | None = None,
        mensagem_laudo_ausente: str = "Nenhum laudo informado.",
    ) -> IAAdaptacaoInternal:
        # [FROZEN] Apenas professores e coordenadores
        self.exigir_acesso_adaptacao(usuario_logado)

        # [HOT SPOT] Instruções/diretrizes institucionais do nível de ensino
        prompt = self.plugin.adaptacao_strategy.construir_prompt(
            texto_material=texto_material,
            tipo_documento=tipo_documento,
            resumo_laudo=self._texto_ou_padrao(resumo_laudo, mensagem_laudo_ausente),
        )

        # [FROZEN] Executa na IA com failover automático de chaves
        return self.ia_client.executar_estruturado(prompt, IAAdaptacaoInternal)

    # --- 3. TERMÔMETRO DE ACESSIBILIDADE DUA ---
    # FROZEN SPOT: permissão, rubrica do plugin e chamada estruturada à IA.
    def executar_avaliacao_acessibilidade(
        self,
        texto_material: str,
        usuario_logado: Usuario,
    ) -> IAAcessibilidadeInternal:
        # [FROZEN] Permissão restrita a professor e coordenador
        self.exigir_acesso_acessibilidade(usuario_logado)

        # [HOT SPOT] A rubrica do nível de ensino define os pesos e critérios do termômetro
        prompt = self.plugin.acessibilidade_rubrica.gerar_prompt_avaliacao(texto_material)

        # [FROZEN] Executa na IA com failover e valida o schema
        return self.ia_client.executar_estruturado(prompt, IAAcessibilidadeInternal, max_tokens=500)

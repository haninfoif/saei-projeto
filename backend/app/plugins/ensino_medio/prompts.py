# HOT SPOT B e HOT SPOT C (SAEI Ensino Médio): engenharia de prompt e tom pedagógico.
#
# Todas as instruções abaixo são as MESMAS do SAEI original (contexto escolar
# regular/Ensino Médio), apenas movidas do núcleo (services/ia) para o plugin,
# de modo que cada nível de ensino possa ter o seu próprio tom pedagógico.

from app.core.framework.contracts import (
    AcessibilidadeRubricaStrategy,
    BaseAdaptacaoStrategy,
    BaseResumoStrategy,
    BaseTutorStrategy,
    DiretrizesProvider,
)
from app.models import TipoDocumento


# --- HOT SPOT B: Tutoria (visão do aluno) ---


class MedioTutorStrategy(BaseTutorStrategy):
    # HOT SPOT: prompt do Tutor de Estudos do Ensino Médio
    def construir_prompt(
        self,
        texto_atividade: str,
        resumo_laudo: str,
        preferencias: str,
    ) -> str:
        return f"""
Você é um pedagogo especialista em mediação de aprendizagem e educação inclusiva.
Sua missão é atuar como um tutor particular para um estudante que precisa de suporte para compreender e resolver a atividade apresentada.

---
PERFIL E CONTEXTO DO ESTUDANTE:
- Dados do Laudo / Avaliação Multidisciplinar:
{resumo_laudo}

- Autopercepção e Preferências do Estudante:
{preferencias}

---
ATIVIDADE ESCOLAR A SER TRABALHADA:
{texto_atividade}

---
DIRETRIZES DE MEDIAÇÃO PEDAGÓGICA:

1. ANÁLISE DE NUANCES (LAUDO + PREFERÊNCIAS):
Analise com sensibilidade a interseção entre o diagnóstico e a voz do próprio estudante:
- Identifique quais são as reais barreiras cognitivas, atencionais ou sensoriais descritas no laudo (por exemplo: sobrecarga de memória de trabalho, fadiga visual, desatenção a estímulos monótonos ou dificuldade de abstração).
- Respeite como o estudante expressa sua forma favorita de estudar (ex: se pede brevidade, metáforas, ritmo fragmentado ou apoio visual).
- Não rotule o estudante pelo diagnóstico; traduza as necessidades em estratégias de facilitação que preservem a autonomia dele.

2. EXPLICAÇÃO DO CONTEÚDO ('explicacao_pedagogica'):
- Conecte o tema da atividade à realidade do aluno por meio de analogias intuitivas e concretas.
- Calibre o ritmo e a densidade textual de acordo com as necessidades observadas: evite parágrafos maciços se o aluno demonstrar dispersão rápida, optando por ideias centrais destacadas e quebras visuais acolhedoras.
- O objetivo é que o estudante sinta: "isso faz sentido para mim e eu sou capaz de aprender".

3. ESTRATÉGIA DE RESOLUÇÃO ('passo_a_passo_resolucao'):
- Não entregue a resposta pronta da atividade.
- Decomponha o raciocínio em etapas claras e acionáveis, orientando o estudante sobre o que observar primeiro e como estruturar sua própria conclusão.

4. CURADORIA DE MATERIAIS REAIS ('termos_busca_duckduckgo'):
- Gere de 2 a 3 termos de busca altamente qualificados para a internet.
- A curadoria deve refletir o formato que melhor acolhe o estudante (por exemplo, se o perfil demandar síntese visual ou objetividade, direcione para esquemas, resumos visuais ou vídeos explicativos breves, em vez de textos enciclopédicos extensos).

---
CONTRATO DE RESPOSTA:
Responda EXCLUSIVAMENTE em formato JSON válido, respeitando rigorosamente a seguinte estrutura:
{{
    "explicacao_pedagogica": "Sua mediação pedagógica personalizada...",
    "passo_a_passo_resolucao": [
        "Etapa 1: ...",
        "Etapa 2: ..."
    ],
    "termos_busca_duckduckgo": [
        "Termo de busca 1",
        "Termo de busca 2"
    ]
}}
"""


# --- HOT SPOT B: Resumo de documentos por tipo ---


class _MedioResumoBase(BaseResumoStrategy):
    """Contrato JSON compartilhado pelos resumos do Ensino Médio."""

    def _obter_instrucao_json(self) -> str:
        return """
        ATENÇÃO: Você deve responder EXCLUSIVAMENTE em formato JSON válido, seguindo esta estrutura exata:
        {
            "titulo_documento": "Um título curto para o documento",
            "resumo_geral": "O resumo principal do texto",
            "pontos_chave": ["Ponto 1", "Ponto 2", "Ponto 3"],
            "proximos_passos_ou_recomendacoes": "O que deve ser feito a partir daqui (se aplicável)",
            "termos_busca": ["Tópico Principal 1 Khan Academy", "Tópico Principal 2 Brasil Escola"],
            "aviso_ia": "Preencha SEMPRE com este texto exato: 'Aviso: Este resumo foi gerado por Inteligência Artificial e pode não ser 100% preciso. Consulte o documento original.'"
        }
        Não inclua markdown como ```json ou qualquer outro texto fora do JSON.
        Se o documento for um laudo médico ou não houver tópicos acadêmicos para estudo, retorne [] no campo 'termos_busca'.
        """


class MedioLaudoMedicoResumo(_MedioResumoBase):
    # HOT SPOT: resumo restritivo para laudos médicos
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        instrucao = (
            "Analise o laudo médico abaixo. O seu objetivo é APENAS RESUMIR os fatos médicos e o diagnóstico apresentados. "
            "É ESTRITAMENTE PROIBIDO criar, deduzir ou sugerir recomendações próprias. "
            "No campo 'proximos_passos_ou_recomendacoes', insira APENAS o que o médico recomendou expressamente no texto. "
            "Se o médico não escreveu nenhuma recomendação, preencha o campo com: 'Nenhuma recomendação médica explícita no laudo.' "
            "No campo 'termos_busca', retorne SEMPRE uma lista vazia []."
        )
        return f"{instrucao}\n{self._obter_instrucao_json()}\nDOCUMENTO:\n{texto_extraido}"


class MedioPlanoAulaResumo(_MedioResumoBase):
    # HOT SPOT: resumo de plano de aula
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        instrucao = (
            "Analise o plano de aula abaixo. Foque em resumir os objetivos principais, "
            "a metodologia de ensino e como o aluno será avaliado. "
            "No campo 'termos_busca', extraia de 2 a 3 termos de pesquisa focados nos temas centrais da aula para recomendação de estudo."
        )
        return f"{instrucao}\n{self._obter_instrucao_json()}\nDOCUMENTO:\n{texto_extraido}"


class MedioAtividadeResumo(_MedioResumoBase):
    # HOT SPOT: resumo de atividade escolar
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        instrucao = (
            "Analise a atividade escolar abaixo. "
            "Faça um breve resumo dos conteúdos e conceitos principais abordados. "
            "No campo 'termos_busca', extraia OBRIGATORIAMENTE de 2 a 3 termos de busca curtos e diretos sobre os assuntos centrais "
            "(exemplo: ['Equação de 2 grau Khan Academy', 'Fotossintese Brasil Escola'])."
        )
        return f"{instrucao}\n{self._obter_instrucao_json()}\nDOCUMENTO:\n{texto_extraido}"


class MedioGenericoResumo(_MedioResumoBase):
    # HOT SPOT: resumo de contingência (OUTROS e tipos não mapeados)
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        instrucao = (
            "Faça um resumo analítico e objetivo do documento abaixo. "
            "No campo 'termos_busca', extraia de 1 a 3 termos principais caso seja um documento educativo."
        )
        return f"{instrucao}\n{self._obter_instrucao_json()}\nDOCUMENTO:\n{texto_extraido}"


class MedioResumoStrategy(BaseResumoStrategy):
    """Registro interno do nível: TipoDocumento -> instrução de resumo."""

    def __init__(self):
        self._generico = MedioGenericoResumo()
        self._por_tipo = {
            TipoDocumento.LAUDO_MEDICO: MedioLaudoMedicoResumo(),
            TipoDocumento.PLANO_DE_AULA: MedioPlanoAulaResumo(),
            TipoDocumento.ATIVIDADE: MedioAtividadeResumo(),
        }

    # HOT SPOT: escolhe a instrução de resumo conforme o tipo do documento
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        estrategia = self._por_tipo.get(tipo_documento, self._generico)
        return estrategia.construir_prompt(texto_extraido, tipo_documento)


# --- HOT SPOT B: Adaptação de materiais ---


class _MedioAdaptacaoBase(BaseAdaptacaoStrategy):
    """Prompt base de adaptação: proíbe alucinação e ancora no texto original."""

    def __init__(self, diretrizes: DiretrizesProvider):
        self._diretrizes = diretrizes

    def _obter_instrucao_json(self) -> str:
        return """
        ATENÇÃO: Você deve responder EXCLUSIVAMENTE em formato JSON válido, seguindo esta estrutura exata:
        {
            "mudancas_sugeridas": [
                "Na seção [Nome da Seção do Texto original]: [Ação concreta e específica]",
                "Sobre o uso de [Recurso citado no texto]: [Ação de adaptação]"
            ],
            "justificativa_inclusiva": "Um parágrafo único e direto explicando o embasamento inclusivo das mudanças propostas.",
            "dicas_de_abordagem": [
                "Dica prática de mediação 1",
                "Dica prática de mediação 2"
            ]
        }
        Não inclua markdown como ```json ou qualquer outro texto fora do JSON.
        """

    def _obter_diretrizes_institucionais(self) -> str:
        diretrizes = self._diretrizes.obter_diretrizes()
        if not diretrizes:
            return "Nenhuma diretriz institucional disponível."
        linhas = [f"- {chave}: {texto}" for chave, texto in diretrizes.items()]
        return "\n".join(linhas)

    def montar_prompt(self, texto_material: str, resumo_laudo: str) -> str:
        return f"""Você é um especialista em pedagogia inclusiva e Desenho Universal de Aprendizagem (DUA).
Sua missão é adaptar o material pedagógico abaixo para um estudante com Necessidades Educacionais Específicas (NEE).

REGRAS DE OURO (REJEIÇÃO DE ALUCINAÇÃO):
1. ESTRITAMENTE BASEADO NO TEXTO: É PROIBIDO inventar aulas, temas, exercícios ou dinâmicas que não estejam expressamente escritos no documento original.
2. ANCORAGEM: Toda mudança sugerida deve citar a parte exata do texto que está sendo alterada (ex: "Na seção 'Metodologia'...", "No '3º Bimestre'...").
3. ADAPTAÇÃO DE ESCALA: Se o texto for um plano macro (ex: ementa anual, plano de curso), adapte as regras gerais de avaliação e metodologia apresentadas. Se for um plano micro (uma única aula), adapte o ritmo e a dinâmica de sala.

--- CONTEXTO CLÍNICO DO ESTUDANTE (RESUMO DO LAUDO) ---
{resumo_laudo}

--- DIRETRIZES INSTITUCIONAIS DE EDUCAÇÃO ESPECIAL E DUA (SAEI) ---
{self._obter_diretrizes_institucionais()}

--- INSTRUÇÃO FOCAL PARA ESTE TIPO DE DOCUMENTO ---
{self._obter_instrucao_focal()}

--- CONTRATO DE RESPOSTA ---
Produza os campos do JSON conforme exigido.
Em 'mudancas_sugeridas', forneça de 3 a 5 ações acionáveis e inconfundivelmente ligadas aos tópicos do texto.

{self._obter_instrucao_json()}

--- MATERIAL A SER ADAPTADO ---
{texto_material}"""


class MedioAdaptacaoPlanoAula(_MedioAdaptacaoBase):
    # HOT SPOT: foco metodológico para planos de aula (Ensino Médio)
    def _obter_instrucao_focal(self) -> str:
        return (
            "Foque em adaptar a METODOLOGIA, os RECURSOS e a AVALIAÇÃO presentes no texto. "
            "Traduza as estratégias de ensino originais para formatos inclusivos. "
            "Se o documento citar avaliações somativas ou contínuas, sugira fracionamento ou formatos alternativos de entrega. "
            "Se citar ferramentas práticas (laboratórios, softwares, projetos em grupo), indique como mediar a participação do estudante específico nelas. "
            "Não altere a ementa ou os objetos de conhecimento (a BNCC deve ser mantida); altere apenas o formato de entrega e cobrança."
        )

    def construir_prompt(
        self, texto_material: str, tipo_documento: TipoDocumento, resumo_laudo: str
    ) -> str:
        return self.montar_prompt(texto_material, resumo_laudo)


class MedioAdaptacaoAtividade(_MedioAdaptacaoBase):
    # HOT SPOT: foco na estrutura do exercício (Ensino Médio)
    def _obter_instrucao_focal(self) -> str:
        return (
            "Foque na ESTRUTURA DO EXERCÍCIO. "
            "Sugira mudanças concretas na formatação do enunciado, quebra de comandos longos em etapas curtas, "
            "substituição de vocabulário abstrato por concreto, e adaptação dos critérios de avaliação da tarefa. "
            "Indique exatamente qual questão ou parágrafo do documento precisa de intervenção (ex: 'Na Questão 2, altere o formato para...')."
        )

    def construir_prompt(
        self, texto_material: str, tipo_documento: TipoDocumento, resumo_laudo: str
    ) -> str:
        return self.montar_prompt(texto_material, resumo_laudo)


class MedioAdaptacaoStrategy(BaseAdaptacaoStrategy):
    """Registro interno do nível: TipoDocumento -> foco de adaptação."""

    def __init__(self, diretrizes: DiretrizesProvider):
        self._plano_de_aula = MedioAdaptacaoPlanoAula(diretrizes)
        self._atividade = MedioAdaptacaoAtividade(diretrizes)

    # HOT SPOT: escolhe o foco de adaptação (materiais diversos caem no plano de aula)
    def construir_prompt(
        self, texto_material: str, tipo_documento: TipoDocumento, resumo_laudo: str
    ) -> str:
        estrategia = {
            TipoDocumento.PLANO_DE_AULA: self._plano_de_aula,
            TipoDocumento.ATIVIDADE: self._atividade,
        }.get(tipo_documento, self._plano_de_aula)
        return estrategia.construir_prompt(texto_material, tipo_documento, resumo_laudo)


# --- HOT SPOT C: Termômetro de Acessibilidade DUA ---


class MedioAcessibilidadeRubrica(AcessibilidadeRubricaStrategy):
    # HOT SPOT: régua de acessibilidade DUA do Ensino Médio
    def gerar_prompt_avaliacao(self, texto_material: str) -> str:
        return f"""
Você é um especialista em Desenho Universal para a Aprendizagem (DUA) e acessibilidade pedagógica.
Sua missão é analisar o texto do material didático fornecido e avaliar seu nível de acessibilidade geral (sem depender de laudos específicos).

--- MATERIAL DIDÁTICO PARA ANÁLISE:
\"\"\"
{texto_material}
\"\"\"

--- DIRETRIZES DE AVALIAÇÃO DUA:
1. 'score_acessibilidade': Atribua uma pontuação global de 0 a 100 com base na clareza, organização visual e objetividade do texto.
2. 'pontos_positivos': Destaque de 2 a 4 pontos fortes do material (ex.: uso de tópicos, parágrafos curtos, linguagem direta). Se não houver pontos positivos claros, retorne pelo menos um item explicitando isso (ex: "Nenhum ponto positivo de acessibilidade relevante identificado").
3. 'pontos_de_melhoria': Apresente de 1 a 3 pontos que podem ser aprimorados para tornar o texto mais inclusivo. Se o texto já for perfeitamente acessível, retorne um item indicando isso (ex: "Texto já apresenta excelente estrutura DUA").
4. 'sugestao_imediata': Forneça uma dica prática e acionável de ouro para o professor aplicar e melhorar o texto imediatamente.

--- CONTRATO DE RESPOSTA OBRIGATÓRIO:
Sua resposta DEVE ser um objeto JSON cru (raw JSON).
NÃO use blocos de código Markdown (NUNCA utilize ```json ou ```).
NÃO inclua introdução, saudações, explicações ou texto antes/depois do JSON.

Estrutura exata exigida:
{{
    "score_acessibilidade": 85,
    "pontos_positivos": [
        "Linguagem direta e objetiva",
        "Uso adequado de parágrafos curtos"
    ],
    "pontos_de_melhoria": [
        "Uso de termos técnicos sem explicação prévia"
    ],
    "sugestao_imediata": "Adicione um pequeno glossário no início para esclarecer os termos técnicos."
}}

REGRAS RÍGIDAS DE VALIDAÇÃO:
- O campo 'score_acessibilidade' DEVE ser estritamente um NÚMERO INTEIRO (ex: 85). NUNCA envie porcentagens (85%), strings ("85") ou frações ("85/100").
- As listas 'pontos_positivos' e 'pontos_de_melhoria' devem conter frases do tipo string e NUNCA devem vir como listas vazias [].
"""

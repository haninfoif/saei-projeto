# Plugin do SAEI Ensino Médio (o padrão atual da plataforma).
#
# Cada classe abaixo é um Hot Spot: o framework só conhece os contratos de
# app.core.framework.contracts e chama estes objetos nos pontos de extensão
# dos services. Para criar outro nível de ensino, copie esta pasta e troque as
# implementações, registrando-a em app/plugins/__init__.py.

from pathlib import Path

from app.core.framework.contracts import (
    FlagsNivel,
    JSONDiretrizesProvider,
    NivelEnsinoConfig,
    NivelEnsinoPlugin,
    Vocabulario,
)
from app.plugins.ensino_medio.policies import MedioPreferenciasPolicy
from app.plugins.ensino_medio.prompts import (
    MedioAcessibilidadeRubrica,
    MedioAdaptacaoStrategy,
    MedioResumoStrategy,
    MedioTutorStrategy,
)
from app.plugins.ensino_medio.search import MedioSearchRefiner

DIRETORIZES_JSON = Path(__file__).resolve().parent / "diretrizes.json"


class MedioConfig(NivelEnsinoConfig):
    """HOT SPOT A: vocabulário, papéis e flags do Ensino Médio."""

    @property
    def slug(self) -> str:
        return "ENSINO_MEDIO"

    @property
    def nome(self) -> str:
        return "Ensino Médio"

    @property
    def vocabulario(self) -> Vocabulario:
        return Vocabulario(
            nivel="Ensino Médio",
            aluno="Aluno",
            professor="Professor",
            coordenador="Coordenação",
            disciplina="Disciplina",
            vinculo="Matrícula",
            documento="Documento",
        )

    @property
    def flags(self) -> FlagsNivel:
        return FlagsNivel(
            tutor_exclusivo_aluno=True,
            preferencias_editaveis_pelo_aluno=True,
            exige_laudo_para_tutoria=False,
        )


# Base normativa (BNCC / Educação Especial) carregada em memória pelo provider.
MEDIO_DIRETRIZES_PROVIDER = JSONDiretrizesProvider(DIRETORIZES_JSON)

ENSINO_MEDIO_PLUGIN = NivelEnsinoPlugin(
    config=MedioConfig(),
    resumo_strategy=MedioResumoStrategy(),
    tutor_strategy=MedioTutorStrategy(),
    adaptacao_strategy=MedioAdaptacaoStrategy(MEDIO_DIRETRIZES_PROVIDER),
    acessibilidade_rubrica=MedioAcessibilidadeRubrica(),
    search_refiner=MedioSearchRefiner(),
    preferencias_policy=MedioPreferenciasPolicy(),
    diretrizes=MEDIO_DIRETRIZES_PROVIDER,
)

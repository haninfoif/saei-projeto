# Núcleo extensível do framework SAEI: exporta os contratos (Hot Spots) que cada
# plugin de nível de ensino precisa implementar para adaptar a plataforma.

from app.core.framework.contracts import (
    AcessibilidadeRubricaStrategy,
    BaseAdaptacaoStrategy,
    BaseResumoStrategy,
    BaseTutorStrategy,
    DiretrizesProvider,
    FlagsNivel,
    JSONDiretrizesProvider,
    NivelEnsinoConfig,
    NivelEnsinoPlugin,
    PreferenciasOwnershipPolicy,
    SearchQueryRefinerStrategy,
    Vocabulario,
)

__all__ = [
    "AcessibilidadeRubricaStrategy",
    "BaseAdaptacaoStrategy",
    "BaseResumoStrategy",
    "BaseTutorStrategy",
    "DiretrizesProvider",
    "FlagsNivel",
    "JSONDiretrizesProvider",
    "NivelEnsinoConfig",
    "NivelEnsinoPlugin",
    "PreferenciasOwnershipPolicy",
    "SearchQueryRefinerStrategy",
    "Vocabulario",
]

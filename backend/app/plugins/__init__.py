# Registro central de plugins (Hot Spots) do framework SAEI.
#
# Para lançar uma nova instância do framework (ex.: SAEI Educação Infantil),
# basta criar a pasta do plugin, implementar os contratos de
# app.core.framework.contracts e adicionar a entrada em PLUGINS_DISPONIVEIS.
# Nenhum router, repositório ou service precisa ser alterado.

from functools import lru_cache

from app.core.config import settings
from app.core.framework.contracts import NivelEnsinoPlugin


def _carregar_ensino_medio() -> NivelEnsinoPlugin:
    from app.plugins.ensino_medio import ENSINO_MEDIO_PLUGIN

    return ENSINO_MEDIO_PLUGIN


# Nome do plugin (valor de SAEI_PLUGIN) -> fábrica da instância.
PLUGINS_DISPONIVEIS = {
    "ENSINO_MEDIO": _carregar_ensino_medio,
    # "ENSINO_INFANTIL": _carregar_ensino_infantil,  # TODO: implementar o plugin
    # "ENSINO_SUPERIOR": _carregar_ensino_superior,  # TODO: implementar o plugin
}


def carregar_plugin(nome: str) -> NivelEnsinoPlugin:
    """Resolve o plugin pelo nome configurado em SAEI_PLUGIN."""
    chave = (nome or "").strip().upper()
    if chave not in PLUGINS_DISPONIVEIS:
        disponiveis = ", ".join(sorted(PLUGINS_DISPONIVEIS)) or "(nenhum)"
        raise ValueError(
            f"Plugin '{nome}' não encontrado. Plugins disponíveis: {disponiveis}."
        )
    return PLUGINS_DISPONIVEIS[chave]()


# FROZEN SPOT: o framework resolve o plugin ativo uma única vez por processo.
@lru_cache(maxsize=1)
def obter_plugin_ativo() -> NivelEnsinoPlugin:
    return carregar_plugin(settings.saei_plugin)

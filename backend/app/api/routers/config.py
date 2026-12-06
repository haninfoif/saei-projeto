# Rota de configuração do framework. Entrega ao React o manifesto do plugin ativo
# (vocabulário, papéis e flags do nível de ensino), sem que o front conheça
# nenhuma classe concreta de plugin.
#
# FROZEN SPOT: o formato da resposta; HOT SPOT: o conteúdo, definido pelo plugin.

from fastapi import APIRouter, Depends

from app.api.dependencies import get_plugin
from app.core.framework.contracts import NivelEnsinoPlugin

router = APIRouter(prefix="/config", tags=["Configuração do Framework"])


@router.get(
    "/plugin",
    summary="Manifesto do plugin de nível de ensino ativo",
)
def obter_plugin_ativo(plugin: NivelEnsinoPlugin = Depends(get_plugin)) -> dict:
    return plugin.config.manifesto()

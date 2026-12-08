# Responsabilidade única: consultar a web (DuckDuckGo) para transformar os tópicos de estudo sugeridos pela IA em links reais e navegáveis.
# Evita alucinações de URLs por parte da LLM, garantindo que o front-end receba apenas endereços verdadeiros da internet.
#
# FROZEN SPOT: o motor de curadoria (conexão DuckDuckGo, descarte de links quebrados
# e filtro de domínios indesejados) é do framework. Quais modificadores de busca
# aplicar a cada nível de ensino é responsabilidade do Hot Spot
# SearchQueryRefinerStrategy, que entrega os termos já refinados para cá.

import logging

from ddgs import DDGS

logger = logging.getLogger(__name__)

# Domínios descartados por padrão (enciclopédias longas pouco úteis para mediação)
DOMINIO_PADRAO_BLOQUEADO = "wikipedia.org"


# FROZEN SPOT: único motor de busca; os dois formatos públicos abaixo delegam para ele.
def _buscar(
    termos: list[str],
    max_por_termo: int,
    dominio_bloqueado: str,
) -> list[dict]:
    """
    Consulta o DuckDuckGo para cada termo e devolve o primeiro resultado aceito,
    no formato {titulo, url}. Um domínio bloqueado vazio desliga o filtro.
    """
    links_encontrados = []

    # Se a IA não sugeriu termos de pesquisa, encerra na hora
    if not termos:
        logger.info("Nenhum termo de busca foi fornecido pela IA.")
        return links_encontrados

    logger.info(f"Buscando links no DuckDuckGo para os termos refinados: {termos}")

    try:
        with DDGS() as ddgs:
            for termo in termos:
                # Ignora termos vazios, nulos ou que não sejam texto válido
                if not termo or not isinstance(termo, str):
                    continue

                resultados = list(ddgs.text(termo.strip(), max_results=max_por_termo))

                # Pega o primeiro resultado que não seja do domínio bloqueado
                for item in resultados:
                    url = item.get("href", "")
                    if not url:
                        continue
                    if dominio_bloqueado and dominio_bloqueado in url:
                        continue
                    links_encontrados.append({
                        "titulo": item.get("title", termo.strip()),
                        "url": url,
                    })
                    break
                else:
                    logger.warning(f"Nenhum resultado encontrado no DuckDuckGo para o termo: '{termo}'")

    except Exception as e:
        # Registra a falha no log sem interromper a execução da API
        logger.error(f"Erro ao realizar busca no DuckDuckGo: {e}", exc_info=True)

    return links_encontrados


# FROZEN SPOT: busca simples (primeiro link real de cada termo), usada no resumo.
def buscar_links_por_termos(termos: list[str]) -> list[str]:
    """
    Recebe os termos de busca sugeridos pela IA e devolve o primeiro link real
    encontrado para cada assunto.
    """
    return [item["url"] for item in _buscar(termos, max_por_termo=1, dominio_bloqueado="")]


# FROZEN SPOT: recebe os termos já refinados pelo plugin e devolve título + URL reais.
def buscar_links_detalhados(
    termos: list[str],
    max_por_termo: int = 2,
    dominio_bloqueado: str = DOMINIO_PADRAO_BLOQUEADO,
) -> list[dict]:
    """
    Recebe termos de busca (já refinados pelo Hot Spot SearchQueryRefinerStrategy),
    consulta o DuckDuckGo e devolve o primeiro resultado não bloqueado de cada termo.
    """
    return _buscar(termos, max_por_termo=max_por_termo, dominio_bloqueado=dominio_bloqueado)

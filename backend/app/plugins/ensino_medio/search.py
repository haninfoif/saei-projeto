# HOT SPOT D (SAEI Ensino Médio): curadoria de links na web.
# Mantém exatamente o refinamento do SAEI original: detecta no contexto (laudo +
# preferências) a necessidade de materiais curtos/visuais e ajusta os termos
# enviados ao DuckDuckGo (motor frozen em app/core/utils/search_helper.py).

from app.core.framework.contracts import SearchQueryRefinerStrategy


class MedioSearchRefiner(SearchQueryRefinerStrategy):
    # HOT SPOT: modificadores de busca do Ensino Médio
    def refinar_termos(self, termos: list[str], contexto: str) -> list[str]:
        contexto_inclusao = (contexto or "").lower()

        # Detecta se há necessidade de formatos curtos, visuais ou dinâmicos
        precisa_texto_curto = any(
            chave in contexto_inclusao
            for chave in ["tdah", "dislexia", "concentra", "curto", "resumo", "tópico", "breve", "direto", "atenção"]
        )
        prefere_video_visual = any(
            chave in contexto_inclusao
            for chave in ["vídeo", "video", "visual", "assistir", "animação", "imagem", "mapa mental"]
        )

        sufixo_ajuste = ""
        if precisa_texto_curto and not prefere_video_visual:
            # Adiciona modificador de resumo e exclui enciclopédias longas
            sufixo_ajuste = " resumo em tópicos -wikipedia"
        elif prefere_video_visual:
            sufixo_ajuste = " video explicativo curto"

        return [
            f"{termo.strip()}{sufixo_ajuste}"
            for termo in termos
            if termo and isinstance(termo, str)
        ]

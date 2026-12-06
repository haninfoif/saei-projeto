# Plugin do SAEI Ensino Superior (ainda NÃO implementado).
#
# Quando for implementado, esta pasta deve conter:
#   __init__.py   -> ENSINO_SUPERIOR_PLUGIN (vocabulário + flags + classes)
#   diretrizes.json -> normativas universitárias / Núcleo de Acessibilidade (NAI)
#   prompts.py    -> SuperiorPromptBuilder (linguagem acadêmica madura)
#   search.py     -> SuperiorSearchRefiner (SciELO, ementas, videoaulas)
#   policies.py   -> SuperiorPreferenciasPolicy (o próprio discente edita)
#
# Depois basta registrá-lo em app/plugins/__init__.py e definir
# SAEI_PLUGIN=ENSINO_SUPERIOR no .env.

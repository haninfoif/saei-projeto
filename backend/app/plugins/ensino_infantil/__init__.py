# Plugin do SAEI Educação Infantil (ainda NÃO implementado).
#
# Quando for implementado, esta pasta deve conter:
#   __init__.py   -> ENSINO_INFANTIL_PLUGIN (vocabulário + flags + classes)
#   diretrizes.json -> base normativa BNCC da Educação Infantil
#   prompts.py    -> InfantilPromptBuilder (roteiro lúdico/sensorial para o mediador)
#   search.py     -> InfantilSearchRefiner ("atividade lúdica brincadeira -artigo")
#   policies.py   -> InfantilPreferenciasPolicy (só RESPONSÁVEL/COORDENADOR edita)
#
# Depois basta registrá-lo em app/plugins/__init__.py e definir
# SAEI_PLUGIN=ENSINO_INFANTIL no .env.

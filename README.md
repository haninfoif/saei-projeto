# SAEI Framework — Sistema de Apoio à Educação Inclusiva

Framework orientado a objetos para plataformas de apoio à inclusão educacional, com **FastAPI + PostgreSQL** (backend) e **React + Vite** (frontend), orquestrado com Docker Compose. As funcionalidades de IA (resumo de documentos, tutor de estudos, adaptação de materiais e Termômetro de Acessibilidade DUA) usam a API da **Groq**.

O núcleo do framework é **invariante** (Frozen Spots) e delega tudo o que é pedagógico — vocabulário, prompts, critérios de acessibilidade, curadoria de links e permissões de preferências — para **plugins de nível de ensino** (Hot Spots), aplicando o princípio de Inversão de Controle (IoC): *"não nos ligue, nós ligamos para você"*.

---

## Arquitetura do framework

### Frozen Spots (o motor que nunca muda)

| Componente | O que o framework garante |
| ---------- | ------------------------- |
| `services/documento_service.py` | Ciclo de vida do documento: validação do vínculo, gravação em disco, persistência de metadados, extração de texto, coleta de laudos e orquestração das chamadas de IA (Template Method). |
| `services/ia/ia_client.py` (`GroqClient`) | Conexão com a API, retry/**failover entre chave primária e reserva**, parse estrito do JSON via Pydantic (`model_validate_json`) e encapsulamento de erros em `RuntimeError`. |
| `services/ia/ia_service.py` (`IAService`) | Fluxo único de tutoria, adaptação e Termômetro DUA: travas de acesso dirigidas pelas `FlagsNivel` do plugin + a sequência **[HOT SPOT] → [FROZEN] → [HOT SPOT] → [FROZEN]**. Routers e `DocumentoService` apenas delegam. |
| `core/utils/search_helper.py` | Curadoria externa: consulta ao DuckDuckGo para transformar termos sugeridos pela IA em links reais (evita alucinação de URLs). |
| `services/documento_permissions.py` + `MatriculaService` | Controle de acesso baseado em relacionamento (aluno da matrícula, docente responsável, coordenação). |
| `MatriculaService.criar_matricula` | Fluxo de vinculação tripartite: Aprendiz + Educador + Unidade Curricular. |

### Hot Spots (o que cada nível de ensino pluga)

Todos os contratos estão em `backend/app/core/framework/contracts.py`:

| Hot Spot | Contrato | Papel |
| -------- | -------- | ----- |
| A | `NivelEnsinoConfig` | Vocabulário institucional, papéis e flags do nível (`/config/plugin` entrega o manifesto ao React). As flags `tutor_exclusivo_aluno`, `exige_laudo_para_tutoria` e `preferencias_editaveis_pelo_aluno` são aplicadas pelo backend (`IAService` e `MatriculaService`). |
| B | `BaseTutorStrategy`, `BaseAdaptacaoStrategy`, `BaseResumoStrategy` | Engenharia de prompt e tom pedagógico (ludicidade x linguagem acadêmica). |
| C | `AcessibilidadeRubricaStrategy` | Critérios e pesos do Termômetro DUA (0 a 100). |
| D | `SearchQueryRefinerStrategy` | Modificadores de busca enviados ao DuckDuckGo. |
| E | `PreferenciasOwnershipPolicy` | Quem pode escrever em `preferencias_do_aluno`. |

Um plugin agrega um valor para cada Hot Spot em um `NivelEnsinoPlugin`:

```python
NivelEnsinoPlugin(
    config=...,
    resumo_strategy=...,
    tutor_strategy=...,
    adaptacao_strategy=...,
    acessibilidade_rubrica=...,
    search_refiner=...,
    preferencias_policy=...,
    diretrizes=...,  # provedor das diretrizes institucionais (JSON do plugin)
)
```

### Onde os dois se encontram

- `services/documento_service.py`: o fluxo é fixo; nos pontos marcados `[HOT SPOT]` ele chama `plugin.tutor_strategy`, `plugin.adaptacao_strategy`, `plugin.resumo_strategy`, `plugin.acessibilidade_rubrica` e `plugin.search_refiner`.
- `services/matricula_service.py`: `atualizar_preferencias_do_aluno` busca/valida/persiste (frozen) e delega a permissão a `plugin.preferencias_policy`.
- `api/dependencies.py`: **Ponto de Configuração** — lê `SAEI_PLUGIN` e injeta o plugin nos services. Nenhum router, repositório ou core de service conhece a classe concreta do nível de ensino.

### Estrutura de pastas (backend)

```
backend/app/
├── core/
│   ├── framework/contracts.py     # contratos dos Hot Spots + NivelEnsinoPlugin
│   └── utils/                     # pdf_extractor, search_helper, storage (Frozen)
├── db/ models/ repositories/ schemas/   # Frozen
├── services/                      # Frozen Spots (Template Methods)
│   └── ia/                        # GroqClient com failover + IAService (Frozen)
├── api/
│   ├── dependencies.py            # injeção do plugin (Ponto de Configuração)
│   └── routers/config.py          # GET /config/plugin (manifesto para o React)
└── plugins/                       # HOT SPOTS
    ├── __init__.py                # PLUGINS_DISPONIVEIS + obter_plugin_ativo()
    ├── ensino_medio/              # IMPLEMENTADO (regras idênticas ao SAEI original)
    │   ├── __init__.py            # ENSINO_MEDIO_PLUGIN
    │   ├── diretrizes.json
    │   ├── prompts.py             # tutor, resumo, adaptação e rubrica DUA
    │   ├── search.py              # MedioSearchRefiner
    │   └── policies.py            # MedioPreferenciasPolicy
    ├── ensino_infantil/           # esqueleto (a implementar)
    └── ensino_superior/           # esqueleto (a implementar)
```

### Criando um novo nível de ensino (ex.: Educação Infantil)

1. Copie `backend/app/plugins/ensino_medio/` para `backend/app/plugins/ensino_infantil/`.
2. Ajuste vocabulário/flags (`NivelEnsinoConfig`), `diretrizes.json`, os prompts, o refinador de busca e a política de preferências.
3. Registre a fábrica em `PLUGINS_DISPONIVEIS` (`backend/app/plugins/__init__.py`).
4. Defina `SAEI_PLUGIN=ENSINO_INFANTIL` no `.env`.

Nenhuma linha de router, repositório ou core de service precisa ser alterada.

---

## Pré-requisitos

- Docker e Docker Compose instalados.

## Configurando o `.env`

As chaves ficam no arquivo `.env` na raiz do projeto (ele é ignorado pelo Git, então não vai parar no repositório).

1. Copie o modelo e abra o arquivo para editar:

   ```bash
   cp .env.example .env
   ```

2. **Gere as chaves** em [console.groq.com/keys](https://console.groq.com/keys):
   - Crie uma conta ou faça login em [console.groq.com](https://console.groq.com/);
   - No menu **API Keys**, clique em **Create API Key**;
   - Dê um nome à chave (ex.: `saei-primaria`) e copie o valor (começa com `gsk_`). **A Groq mostra a chave só uma vez** — salve na hora.

3. Preencha o `.env` com duas chaves (pode criar duas chaves distintas no console):

   ```bash
   GROQ_API_KEY=gsk_sua_chave_primaria
   GROQ_API_KEY_B=gsk_sua_chave_reserva
   SAEI_PLUGIN=ENSINO_MEDIO
   ```

   - `GROQ_API_KEY` é a **chave primária**, usada em todas as chamadas.
   - `GROQ_API_KEY_B` é a **chave reserva ("plano B")**: se a primária falhar na hora da requisição (chave inválida, cota estourada, instabilidade), o backend tenta a reserva automaticamente. O usuário só vê erro se **as duas** falharem. Se a primária estiver saudável, a reserva não é tocada.
   - `SAEI_PLUGIN` escolhe o plugin de nível de ensino ativo (hoje: `ENSINO_MEDIO`).

## Executando o sistema

Na raiz do projeto:

```bash
docker compose up -d --build
```

Depois acesse:

| Serviço  | URL                          |
| -------- | ---------------------------- |
| Frontend | http://localhost:5173        |
| API      | http://localhost:8000        |
| Swagger  | http://localhost:8000/docs   |

Para parar: `docker compose down`. Mudanças no `.env` exigem recriar o container do backend: `docker compose up -d` (sem `--build`, basta recriar).

## Endpoints

Todos os endpoints originais do SAEI foram preservados (`/auth`, `/usuarios`, `/aluno`, `/coordenador`, `/disciplinas`, `/matriculas`, `/documentos`, `/ia`). O framework acrescenta:

| Método | Rota | Descrição |
| ------ | ---- | --------- |
| GET | `/config/plugin` | Manifesto do plugin ativo (slug, nome, vocabulário e flags) para o front-end montar a interface por nível de ensino. |

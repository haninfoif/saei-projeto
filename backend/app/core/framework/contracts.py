# Contratos do framework SAEI (Hot Spots).
#
# Este módulo é o coração do princípio de Inversão de Controle (IoC) aplicado à
# plataforma: o núcleo (services, repositories, routers) chama estas interfaces
# abstratas e NUNCA conhece a implementação concreta. Cada plugin de nível de
# ensino (Ensino Médio, Infantil, Superior...) fornece a sua implementação.
#
# "Não nos ligue, nós ligamos para você": o fluxo é sempre do framework para o
# plugin, nos pontos exatos definidos pelos Template Methods dos services.

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from app.models import TipoDocumento


# --- HOT SPOT A: identidade institucional (vocabulário, papéis e flags) ---


@dataclass(frozen=True)
class Vocabulario:
    """Nomes que a instância do framework usa para as entidades do domínio."""

    nivel: str          # ex.: "Ensino Médio"
    aluno: str          # ex.: "Estudante" / "Criança" / "Discente"
    professor: str      # ex.: "Professor" / "Docente"
    coordenador: str    # ex.: "Coordenação" / "Núcleo de Acessibilidade (NAI)"
    disciplina: str     # ex.: "Disciplina" / "Campo de Experiência" / "Componente Curricular"
    vinculo: str        # ex.: "Matrícula" / "Vínculo"
    documento: str      # ex.: "Documento" / "Material"


@dataclass(frozen=True)
class FlagsNivel:
    """Comportamentos ligados/desligados por nível de ensino (expostos ao front)."""

    tutor_exclusivo_aluno: bool = True
    preferencias_editaveis_pelo_aluno: bool = True
    exige_laudo_para_tutoria: bool = False


class NivelEnsinoConfig(ABC):
    """HOT SPOT A: identidade institucional e base de conhecimento do nível."""

    @property
    @abstractmethod
    def slug(self) -> str:
        """Identificador usado em SAEI_PLUGIN (ex.: 'ENSINO_MEDIO')."""

    @property
    @abstractmethod
    def nome(self) -> str:
        """Nome legível do nível de ensino."""

    @property
    @abstractmethod
    def vocabulario(self) -> Vocabulario:
        ...

    @property
    def flags(self) -> FlagsNivel:
        return FlagsNivel()

    # FROZEN SPOT: o formato do manifesto entregue ao front-end é do framework;
    # o plugin só preenche o conteúdo (vocabulário e flags).
    def manifesto(self) -> dict[str, Any]:
        return {
            "slug": self.slug,
            "nome": self.nome,
            "vocabulario": asdict(self.vocabulario),
            "flags": asdict(self.flags),
        }


# --- HOT SPOT B: engenharia de prompt e tom pedagógico ---


class BaseTutorStrategy(ABC):
    """HOT SPOT B: persona e profundidade cognitiva da tutoria de estudos."""

    @abstractmethod
    def construir_prompt(
        self,
        texto_atividade: str,
        resumo_laudo: str,
        preferencias: str,
    ) -> str:
        ...


class BaseAdaptacaoStrategy(ABC):
    """HOT SPOT B: diretrizes de adaptação de material (plano de aula/atividade)."""

    @abstractmethod
    def construir_prompt(
        self,
        texto_material: str,
        tipo_documento: TipoDocumento,
        resumo_laudo: str,
    ) -> str:
        ...


class BaseResumoStrategy(ABC):
    """HOT SPOT B: instruções de sumarização por tipo de documento."""

    @abstractmethod
    def construir_prompt(self, texto_extraido: str, tipo_documento: TipoDocumento) -> str:
        ...


# --- HOT SPOT C: régua do Termômetro DUA ---


class AcessibilidadeRubricaStrategy(ABC):
    """HOT SPOT C: critérios e pesos da avaliação de acessibilidade (0 a 100)."""

    @abstractmethod
    def gerar_prompt_avaliacao(self, texto_material: str) -> str:
        ...


# --- HOT SPOT D: curadoria de links na web ---


class SearchQueryRefinerStrategy(ABC):
    """HOT SPOT D: filtros/modificadores aplicados aos termos antes da busca web."""

    @abstractmethod
    def refinar_termos(self, termos: list[str], contexto: str) -> list[str]:
        ...


# --- HOT SPOT E: permissão de edição das preferências do aluno ---


class PreferenciasOwnershipPolicy(ABC):
    """HOT SPOT E: quem pode escrever em ``preferencias_do_aluno``."""

    mensagem_negacao: str = "Você não tem permissão para editar estas preferências."

    @abstractmethod
    def pode_editar_preferencias(self, matricula, usuario) -> bool:
        ...


# --- Provedor de diretrizes institucionais (substitui o JSON estático) ---


class DiretrizesProvider(ABC):
    """Fonte das diretrizes normativas carregadas nos prompts de adaptação."""

    @abstractmethod
    def obter_diretrizes(self) -> dict[str, str]:
        ...


class JSONDiretrizesProvider(DiretrizesProvider):
    """Carrega as diretrizes de um JSON dentro da pasta do plugin (com cache em RAM)."""

    def __init__(self, caminho_arquivo: str | Path):
        self._caminho = Path(caminho_arquivo)
        self._cache: dict[str, str] | None = None

    # FROZEN SPOT (do framework): leitura tolerante a falhas, sem quebrar a API.
    def obter_diretrizes(self) -> dict[str, str]:
        if self._cache is not None:
            return self._cache
        try:
            import json

            with open(self._caminho, "r", encoding="utf-8") as arquivo:
                self._cache = json.load(arquivo)
        except FileNotFoundError:
            print(f"Erro: o arquivo de diretrizes não foi encontrado em: {self._caminho}")
            self._cache = {}
        except json.JSONDecodeError:
            print(f"Erro: o arquivo {self._caminho} está corrompido ou não é um JSON válido.")
            self._cache = {}
        return self._cache


# --- O plugin completo: agrega um valor para cada Hot Spot ---


@dataclass(frozen=True)
class NivelEnsinoPlugin:
    """Instância plugável de um nível de ensino (o que dependencies.py injeta)."""

    config: NivelEnsinoConfig
    resumo_strategy: BaseResumoStrategy
    tutor_strategy: BaseTutorStrategy
    adaptacao_strategy: BaseAdaptacaoStrategy
    acessibilidade_rubrica: AcessibilidadeRubricaStrategy
    search_refiner: SearchQueryRefinerStrategy
    preferencias_policy: PreferenciasOwnershipPolicy
    diretrizes: DiretrizesProvider = field(repr=False)

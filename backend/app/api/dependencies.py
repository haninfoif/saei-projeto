# Centraliza a Injeção de Dependências do FastAPI. Ele fabrica os objetos de Service fornecendo os repositórios necessários e valida quem é o usuário portador do token JWT
#
# FROZEN SPOT: este é também o Ponto de Configuração do framework. É aqui que o
# plugin ativo (lido de SAEI_PLUGIN) é injetado nos services — nenhum router,
# service ou repositório conhece a classe concreta do nível de ensino.

from typing import Annotated
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core import auth
from app.core.framework.contracts import NivelEnsinoPlugin
from app.db.database import get_db
from app.plugins import obter_plugin_ativo

from app.repositories.usuario_repository import UsuarioRepository
from app.services.usuario_service import UsuarioService
from app.repositories.aluno_repository import AlunoRepository
from app.repositories.professor_repository import ProfessorRepository
from app.repositories.disciplina_repository import DisciplinaRepository
from app.repositories.matricula_repository import MatriculaRepository
from app.repositories.documento_repository import DocumentoRepository
from app.services.documento_service import DocumentoService

from app.services.disciplina_service import DisciplinaService
from app.services.matricula_service import MatriculaService
from app.repositories.coordenador_repository import CoordenadorRepository
from app.services.aluno_service import AlunoService
from app.services.coordenador_service import CoordenadorService
from app.services.auth_service import AuthService
from app.core.utils.storage import ArquivoStorage
from app.core.utils.pdf_extractor import PDFExtractor
from app.services.documento_permissions import DocumentoPolicy
from app.services.ia.ia_client import GroqClient
from app.services.ia.ia_service import IAService


# --- Ponto de Configuração do framework ---
# FROZEN SPOT: resolve o plugin definido em SAEI_PLUGIN e o disponibiliza aos services.
def get_plugin() -> NivelEnsinoPlugin:
    return obter_plugin_ativo()


# Fábrica do cliente de IA (failover de chaves e parse JSON — invariante).
def get_ia_client() -> GroqClient:
    return GroqClient()


# Fábrica do serviço de IA (tutoria, adaptação e acessibilidade a partir de texto).
# Injetar aqui permite trocar a Groq por um fake via app.dependency_overrides.
def get_ia_service(
    ia_client: GroqClient = Depends(get_ia_client),
    plugin: NivelEnsinoPlugin = Depends(get_plugin),
) -> IAService:
    return IAService(ia_client=ia_client, plugin=plugin)


# Fábrica do serviço de usuário. O FastAPI chama get_db() para pegar a conexão com o banco, instancia o UsuarioRepository e o AlunoRepository com ela, e injeta os dois no UsuarioService. Quem pedir service = Depends(get_usuario_service) na rota já recebe o serviço pronto.
def get_usuario_service(db: Session = Depends(get_db)) -> UsuarioService:
    return UsuarioService(
        usuario_repo=UsuarioRepository(db),
        aluno_repo=AlunoRepository(db),
        professor_repo=ProfessorRepository(db)
    )

# Fábrica do serviço de autenticação (login e emissão de JWT)
def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(
        usuario_repo=UsuarioRepository(db),
        aluno_repo=AlunoRepository(db)
    )

# Pega quem é o usuário atual
def get_current_user(
    token: Annotated[str, Depends(auth.oauth2_scheme)], 
    service: UsuarioService = Depends(get_usuario_service)
):
    # Decodifica o JWT. Se a assinatura estiver violada ou o token estiver expirado, retorna None
    user_id = auth.verify_access_token(token)
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")

    # Vai até o banco buscar os dados reais do usuário dono do crachá. Se o ID não for um número válido, lança erro de token malformado.
    try:
        user = service.buscar_usuario(int(user_id))
        return user
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token malformado")

#--- os outros serviços, monta cada um com seus respectivos repositórios compartilhando a mesma sessão db da requisição.
# Construtor do Service de Acompanhamento

# Construtor do Service de Disciplina
def get_disciplina_service(db: Session = Depends(get_db)) -> DisciplinaService:
    return DisciplinaService(DisciplinaRepository(db))

# Construtor do Service de Matrícula
# FROZEN SPOT: persistência do vínculo; o Hot Spot é a política de preferências do plugin.
def get_matricula_service(
    db: Session = Depends(get_db),
    plugin: NivelEnsinoPlugin = Depends(get_plugin),
) -> MatriculaService:
    return MatriculaService(
        matricula_repo=MatriculaRepository(db),
        professor_repo=ProfessorRepository(db),
        disciplina_repo=DisciplinaRepository(db),
        aluno_repo=AlunoRepository(db),
        ownership_policy=plugin.preferencias_policy,
        # [FROZEN] flag exposta pelo plugin: o aluno pode editar as próprias preferências?
        flags=plugin.config.flags,
    )

# Construtor do Service de Coordenador
def get_coordenador_service(db: Session = Depends(get_db)) -> CoordenadorService:
    return CoordenadorService(
        coordenador_repo=CoordenadorRepository(db)
    )

# Construtor do Service de Aluno
def get_aluno_service(db: Session = Depends(get_db)) -> AlunoService:
    return AlunoService(
        aluno_repo=AlunoRepository(db)
    )

# Construtor do Service de Documentos
# FROZEN SPOT: o fluxo (upload, permissões, PDF, IA) é do framework; o plugin
# entra apenas nos Hot Spots de prompt, rubrica e curadoria de busca.
def get_documento_service(
    db: Session = Depends(get_db),
    plugin: NivelEnsinoPlugin = Depends(get_plugin),
    ia_client: GroqClient = Depends(get_ia_client),
    ia_service: IAService = Depends(get_ia_service),
) -> DocumentoService:
    return DocumentoService(
        policy=DocumentoPolicy(),
        pdf_extractor=PDFExtractor(),
        ia_client=ia_client,
        ia_service=ia_service,
        storage=ArquivoStorage(),
        documento_repo=DocumentoRepository(db),
        matricula_repo=MatriculaRepository(db),
        plugin=plugin,
    )

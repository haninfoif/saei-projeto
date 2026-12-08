# Rotas de Inteligência Artificial. O router é fino: valida o payload e delega ao
# IAService (texto livre) ou ao DocumentoService (documento salvo). As regras
# pedagógicas e as flags de acesso vêm do plugin ativo (HOT SPOTS).

from fastapi import APIRouter, Depends, HTTPException, status
from app.models import Usuario
from app.api.dependencies import (
    get_current_user,
    get_documento_service,
    get_ia_service,
)
from app.services.documento_service import DocumentoService
from app.services.ia.ia_service import IAService
from app.schemas.ia_schemas import (
    TutorAlunoRequest,
    TutorAlunoResponse,
    AdaptarMaterialRequest,
    IAAdaptacaoInternal,
    AvaliarAcessibilidadeRequest,
    IAAcessibilidadeInternal,
)

router = APIRouter(prefix="/ia", tags=["Inteligência Artificial"])


# Endpoint que recebe o payload JSON direto
@router.post(
    "/tutor-aluno",
    response_model=TutorAlunoResponse,
    status_code=status.HTTP_200_OK,
    summary="Tutor de Estudos Personalizado (Exclusivo para Alunos)"
)
def tutor_estudos_personalizado(
    dados: TutorAlunoRequest,
    current_user: Usuario = Depends(get_current_user),
    service: IAService = Depends(get_ia_service),
):
    try:
        # A trava de acesso (e a exigência de laudo) é do IAService, dirigida pelas
        # flags do plugin ativo: o Ensino Médio restringe ao aluno.
        return service.executar_tutoria(
            texto_atividade=dados.texto_atividade,
            usuario_logado=current_user,
            resumo_laudo=dados.resumo_laudo,
            preferencias=dados.preferencias_aluno,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


# Endpoint integrado para o botão "Estudar com o Tutor" num PDF de Atividade do Aluno
@router.post(
    "/tutor-aluno/documento/{documento_id}",
    response_model=TutorAlunoResponse,
    status_code=status.HTTP_200_OK,
    summary="Tutor de Estudos Personalizado a partir de um documento PDF"
)
def tutor_estudos_por_documento(
    documento_id: int,
    service: DocumentoService = Depends(get_documento_service),
    current_user: Usuario = Depends(get_current_user)
):
    try:
        return service.gerar_tutoria_documento(documento_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


# Adaptação Inteligente de Materiais a partir do texto enviado pelo cliente
# (Visão do Professor e do Coordenador — guia metodológico de inclusão em sala)
@router.post(
    "/adaptar-material",
    response_model=IAAdaptacaoInternal,
    status_code=status.HTTP_200_OK,
    summary="Adaptação Inteligente de Planos de Aula e Atividades"
)
def adaptar_material(
    dados: AdaptarMaterialRequest,
    current_user: Usuario = Depends(get_current_user),
    service: IAService = Depends(get_ia_service),
):
    try:
        return service.executar_adaptacao(
            texto_material=dados.texto_material,
            tipo_documento=dados.tipo_documento,
            usuario_logado=current_user,
            resumo_laudo=dados.resumo_laudo,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


# Endpoint integrado para o botão "Adaptar Material" num PDF de Plano de Aula/Atividade
# (extrai o texto do arquivo, puxa os laudos da matrícula e delega à mesma lógica acima)
@router.post(
    "/adaptar-material/documento/{documento_id}",
    response_model=IAAdaptacaoInternal,
    status_code=status.HTTP_200_OK,
    summary="Adaptação Inteligente de Material a partir de um documento PDF"
)
def adaptar_material_documento(
    documento_id: int,
    service: DocumentoService = Depends(get_documento_service),
    current_user: Usuario = Depends(get_current_user)
):
    try:
        return service.gerar_adaptacao_documento(documento_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


# Termômetro de Acessibilidade DUA (Foco no Professor e Coordenador)
@router.post(
    "/avaliar-acessibilidade",
    response_model=IAAcessibilidadeInternal,
    status_code=status.HTTP_200_OK,
    summary="Termômetro de Acessibilidade (DUA) de Materiais Didáticos"
)
def avaliar_acessibilidade(
    dados: AvaliarAcessibilidadeRequest,
    current_user: Usuario = Depends(get_current_user),
    service: IAService = Depends(get_ia_service),
):
    try:
        return service.executar_avaliacao_acessibilidade(
            texto_material=dados.texto_material,
            usuario_logado=current_user,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))


# Endpoint integrado para o botão "Termômetro DUA" num PDF de Atividade/Plano de Aula
@router.post(
    "/avaliar-acessibilidade/documento/{documento_id}",
    response_model=IAAcessibilidadeInternal,
    status_code=status.HTTP_200_OK,
    summary="Termômetro de Acessibilidade (DUA) a partir de um documento PDF"
)
def avaliar_acessibilidade_documento(
    documento_id: int,
    service: DocumentoService = Depends(get_documento_service),
    current_user: Usuario = Depends(get_current_user)
):
    try:
        return service.gerar_avaliacao_acessibilidade_documento(documento_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

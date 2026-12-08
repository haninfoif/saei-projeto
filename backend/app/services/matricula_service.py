# Gerencia os vínculos entre estudantes, professores e matérias. Garante que os três elementos existam antes de efetuar o vínculo e permite a troca de professor responsável.

from app.core.framework.contracts import FlagsNivel, PreferenciasOwnershipPolicy
from app.models import Usuario, UserRole
from app.schemas.matricula_schemas import MatriculaCreate, MatriculaResponse, MatriculasProfessorResponse
from app.repositories.matricula_repository import MatriculaRepository
from app.repositories.professor_repository import ProfessorRepository
from app.repositories.disciplina_repository import DisciplinaRepository
from app.repositories.aluno_repository import AlunoRepository
from app.core.exceptions import (
    PermissaoNegadaError, 
    RecursoNaoEncontradoError, 
    VinculoJaExistenteError
)
from app.core.permissoes import exigir_coordenador

class MatriculaService:
    def __init__(
        self, 
        matricula_repo: MatriculaRepository,
        professor_repo: ProfessorRepository,
        disciplina_repo: DisciplinaRepository,
        aluno_repo: AlunoRepository,
        # --- HOT SPOT: quem pode editar as preferências depende do nível de ensino ---
        ownership_policy: PreferenciasOwnershipPolicy,
        # --- HOT SPOT A: flag do nível que liga/desliga a edição pelo próprio aluno ---
        flags: FlagsNivel = FlagsNivel(),
    ):
        self.matricula_repo = matricula_repo
        self.professor_repo = professor_repo
        self.disciplina_repo = disciplina_repo
        self.aluno_repo = aluno_repo
        self.ownership_policy = ownership_policy
        self.flags = flags

    # FROZEN SPOT: validação de integridade referencial em camada de aplicação
    def criar_matricula(self, dados: MatriculaCreate, usuario_logado: Usuario) -> MatriculaResponse:
        # Apenas a coordenação pode mexer nas matrículas
        exigir_coordenador(usuario_logado, "Apenas coordenadores podem gerenciar matrículas.")
        
        # Busca pelas chaves naturais
        aluno = self.aluno_repo.buscar_por_matricula(dados.aluno_matricula)
        if not aluno:
            raise RecursoNaoEncontradoError(f"Aluno com matrícula '{dados.aluno_matricula}' não encontrado.")
            
        professor = self.professor_repo.buscar_por_email(dados.professor_email)
        if not professor:
            raise RecursoNaoEncontradoError(f"Professor com e-mail '{dados.professor_email}' não encontrado.")
            
        disciplina = self.disciplina_repo.buscar_por_codigo(dados.disciplina_codigo)
        if not disciplina:
            raise RecursoNaoEncontradoError(f"Disciplina com código '{dados.disciplina_codigo}' não encontrada.")
            
        # Previne duplicidade
        if self.matricula_repo.buscar_por_aluno_e_disciplina(aluno.usuario_id, disciplina.id):
            raise VinculoJaExistenteError("Este aluno já está matriculado nesta disciplina.")

        # Cria a matrícula no banco
        matricula_salva = self.matricula_repo.criar(
            aluno_id=aluno.usuario_id, 
            professor_id=professor.usuario_id, 
            disciplina_id=disciplina.id
        )
        return MatriculaResponse.model_validate(matricula_salva)

    # FROZEN SPOT: confere se a matrícula existe, valida o novo professor e executa a troca.
    def mudar_professor(self, matricula_id: int, novo_professor_email: str, usuario_logado: Usuario) -> MatriculaResponse:
        exigir_coordenador(usuario_logado, "Apenas coordenadores podem gerenciar matrículas.")
        
        matricula = self.matricula_repo.buscar_por_id(matricula_id)
        if not matricula:
            raise RecursoNaoEncontradoError("Matrícula não encontrada.")
            
        novo_professor = self.professor_repo.buscar_por_email(novo_professor_email)
        if not novo_professor:
            raise RecursoNaoEncontradoError(f"Novo professor com e-mail '{novo_professor_email}' não encontrado.")
            
        matricula_atualizada = self.matricula_repo.atualizar_professor(matricula, novo_professor.usuario_id)
        return MatriculaResponse.model_validate(matricula_atualizada)

    # FROZEN SPOT: busca, valida via Hot Spot e persiste as preferências de aprendizado.
    def atualizar_preferencias_do_aluno(
        self, matricula_id: int, preferencias: str, usuario_logado: Usuario
    ) -> MatriculaResponse:
        matricula = self.matricula_repo.buscar_por_id(matricula_id)
        if not matricula:
            raise RecursoNaoEncontradoError("Matrícula não encontrada.")

        # [FROZEN] Flag do plugin: níveis em que a edição é do responsável/professor
        if usuario_logado.role == UserRole.ALUNO and not self.flags.preferencias_editaveis_pelo_aluno:
            raise PermissaoNegadaError(
                "As preferências de aprendizado deste nível de ensino não são editáveis pelo aluno."
            )

        # [HOT SPOT] No Ensino Médio verifica se é o próprio aluno; no Infantil, o responsável legal.
        if not self.ownership_policy.pode_editar_preferencias(matricula, usuario_logado):
            raise PermissaoNegadaError(self.ownership_policy.mensagem_negacao)

        matricula_atualizada = self.matricula_repo.atualizar_preferencias(matricula, preferencias)
        return MatriculaResponse.model_validate(matricula_atualizada)

    #--- Métodos restritos à coordenação para cancelar vínculos ou emitir a lista completa de todas as matrículas cadastradas.
    def deletar_matricula(self, matricula_id: int, usuario_logado: Usuario):
        exigir_coordenador(usuario_logado, "Apenas coordenadores podem gerenciar matrículas.")
        
        matricula = self.matricula_repo.buscar_por_id(matricula_id)
        if not matricula:
            raise RecursoNaoEncontradoError("Matrícula não encontrada.")
            
        self.matricula_repo.deletar(matricula)

    def listar_todas(self, usuario_logado: Usuario) -> list[MatriculaResponse]:
        exigir_coordenador(usuario_logado, "Apenas coordenadores podem gerenciar matrículas.")
        matriculas = self.matricula_repo.listar_todas()
        return [MatriculaResponse.model_validate(m) for m in matriculas]
    #---

    # Listagem de matrículas do Professor
    def listar_sob_responsabilidade_por_usuario_logado_professor(
        self, usuario_logado: Usuario
    ) -> MatriculasProfessorResponse:
        
        if usuario_logado.role == UserRole.PROFESSOR:
            matriculas = self.matricula_repo.listar_por_professor(usuario_logado.id)
            # O schema MatriculaResponse é quem faz o mapeamento (mesma regra da listagem da coordenação)
            return MatriculasProfessorResponse(
                matriculas=[MatriculaResponse.model_validate(m) for m in matriculas]
            )
        else:
            raise PermissaoNegadaError("Apenas professores podem visualizar a lista com suas próprias matrículas.")

    # Listagem de matrículas do Aluno (painel do aluno)
    def listar_sob_responsabilidade_por_usuario_logado_aluno(
        self, usuario_logado: Usuario
    ) -> list[MatriculaResponse]:

        if usuario_logado.role == UserRole.ALUNO:
            matriculas = self.matricula_repo.listar_por_aluno(usuario_logado.id)
            # O schema MatriculaResponse é quem faz o mapeamento (mesma regra das demais listagens)
            return [MatriculaResponse.model_validate(m) for m in matriculas]
        else:
            raise PermissaoNegadaError("Apenas alunos podem visualizar a lista com suas próprias matrículas.")
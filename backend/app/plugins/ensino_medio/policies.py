# HOT SPOT E (SAEI Ensino Médio): quem pode editar preferencias_do_aluno.
# No Ensino Médio a regra do SAEI original é: apenas o próprio ALUNO dono da
# matrícula tem permissão de escrita.

from app.core.framework.contracts import PreferenciasOwnershipPolicy
from app.models import UserRole


class MedioPreferenciasPolicy(PreferenciasOwnershipPolicy):
    mensagem_negacao = "Apenas o aluno dono desta matrícula pode alterar suas preferências de aprendizado."

    # HOT SPOT: permissão de edição das preferências no Ensino Médio
    def pode_editar_preferencias(self, matricula, usuario) -> bool:
        return (
            usuario.role == UserRole.ALUNO
            and matricula.aluno_id == usuario.id
        )

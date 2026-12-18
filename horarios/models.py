from django.db import models


class Docente(models.Model):
    """Docente que pode ser alocado em aulas."""

    matricula = models.CharField(max_length=20, unique=True)
    nome = models.CharField(max_length=200)
    campus = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.nome} ({self.matricula})"


class Disciplina(models.Model):
    """Componente curricular."""

    codigo = models.CharField(max_length=20, unique=True)
    nome = models.CharField(max_length=200)
    carga_horaria = models.PositiveSmallIntegerField(help_text="Carga horária total, em horas.")

    def __str__(self):
        return f"{self.codigo} - {self.nome}"


class Aula(models.Model):
    """Uma aula alocada em um horário da semana (uma linha da grade)."""

    class DiaSemana(models.IntegerChoices):
        SEGUNDA = 1, "Segunda-feira"
        TERCA = 2, "Terça-feira"
        QUARTA = 3, "Quarta-feira"
        QUINTA = 4, "Quinta-feira"
        SEXTA = 5, "Sexta-feira"
        SABADO = 6, "Sábado"

    disciplina = models.ForeignKey(Disciplina, on_delete=models.PROTECT, related_name="aulas")
    docente = models.ForeignKey(Docente, on_delete=models.PROTECT, related_name="aulas")
    turma = models.CharField(max_length=30)
    dia_semana = models.PositiveSmallIntegerField(choices=DiaSemana.choices)
    hora_inicio = models.TimeField()
    hora_fim = models.TimeField()
    sala = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["dia_semana", "hora_inicio", "turma"]
        constraints = [
            # Restrições rígidas (hard constraints) do problema de horários:
            # um docente não pode estar em duas aulas no mesmo horário...
            models.UniqueConstraint(
                fields=["docente", "dia_semana", "hora_inicio"],
                name="uniq_docente_dia_hora",
            ),
            # ...e uma turma não pode ter duas aulas no mesmo horário.
            models.UniqueConstraint(
                fields=["turma", "dia_semana", "hora_inicio"],
                name="uniq_turma_dia_hora",
            ),
        ]

    def __str__(self):
        return f"{self.turma} - {self.disciplina.codigo} - {self.get_dia_semana_display()} {self.hora_inicio:%H:%M}"

from rest_framework import serializers

from .models import Aula, Disciplina, Docente


class DocenteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Docente
        fields = ["id", "matricula", "nome", "campus"]


class DisciplinaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Disciplina
        fields = ["id", "codigo", "nome", "carga_horaria"]


class AulaSerializer(serializers.ModelSerializer):
    docente_nome = serializers.CharField(source="docente.nome", read_only=True)
    disciplina_codigo = serializers.CharField(source="disciplina.codigo", read_only=True)
    dia_semana_display = serializers.CharField(source="get_dia_semana_display", read_only=True)

    class Meta:
        model = Aula
        fields = [
            "id",
            "turma",
            "disciplina",
            "disciplina_codigo",
            "docente",
            "docente_nome",
            "dia_semana",
            "dia_semana_display",
            "hora_inicio",
            "hora_fim",
            "sala",
        ]
        # As restrições de unicidade são verificadas em validate(), com
        # mensagens por campo; o banco continua protegido pelas constraints.
        validators = []

    def validate(self, attrs):
        def valor(nome):
            if nome in attrs:
                return attrs[nome]
            return getattr(self.instance, nome, None)

        inicio, fim = valor("hora_inicio"), valor("hora_fim")
        if inicio is not None and fim is not None and fim <= inicio:
            raise serializers.ValidationError({"hora_fim": "Deve ser posterior à hora de início."})

        mesmo_horario = Aula.objects.filter(dia_semana=valor("dia_semana"), hora_inicio=inicio)
        if self.instance is not None:
            mesmo_horario = mesmo_horario.exclude(pk=self.instance.pk)

        if mesmo_horario.filter(docente=valor("docente")).exists():
            raise serializers.ValidationError(
                {"docente": "Conflito: o docente já possui aula neste dia e horário."}
            )
        if mesmo_horario.filter(turma=valor("turma")).exists():
            raise serializers.ValidationError(
                {"turma": "Conflito: a turma já possui aula neste dia e horário."}
            )
        return attrs


# --- Importação de docentes (entrada) ---------------------------------------
class DocenteImportacaoItemSerializer(serializers.Serializer):
    matricula = serializers.CharField(max_length=20)
    nome = serializers.CharField(max_length=200)
    campus = serializers.CharField(max_length=50)


class ImportacaoDocentesSerializer(serializers.Serializer):
    docentes = DocenteImportacaoItemSerializer(many=True, allow_empty=False)


class ResultadoImportacaoSerializer(serializers.Serializer):
    criados = serializers.IntegerField()
    atualizados = serializers.IntegerField()


# --- Exportação do horário (saída; usado também para documentar o contrato) --
class ExportacaoHorarioSerializer(serializers.Serializer):
    versao = serializers.CharField()
    gerado_em = serializers.DateTimeField()
    total = serializers.IntegerField()
    aulas = AulaSerializer(many=True)

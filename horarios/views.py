from django.db import transaction
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.response import Response

from .models import Aula, Disciplina, Docente
from .serializers import (
    AulaSerializer,
    DisciplinaSerializer,
    DocenteSerializer,
    ExportacaoHorarioSerializer,
    ImportacaoDocentesSerializer,
    ResultadoImportacaoSerializer,
)


class LeituraAutenticadaEscritaStaff(BasePermission):
    """Qualquer usuário autenticado lê; somente staff cria, altera ou remove."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff


class DocenteViewSet(viewsets.ModelViewSet):
    """CRUD de docentes, com importação em lote."""

    queryset = Docente.objects.all().order_by("nome")
    serializer_class = DocenteSerializer
    permission_classes = [LeituraAutenticadaEscritaStaff]

    @extend_schema(request=ImportacaoDocentesSerializer, responses=ResultadoImportacaoSerializer)
    @action(detail=False, methods=["post"], url_path="importacao")
    def importacao(self, request):
        """Cria ou atualiza docentes (chave: matrícula) em uma única transação."""
        entrada = ImportacaoDocentesSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)

        criados = atualizados = 0
        with transaction.atomic():
            for item in entrada.validated_data["docentes"]:
                _, criado = Docente.objects.update_or_create(
                    matricula=item["matricula"],
                    defaults={"nome": item["nome"], "campus": item["campus"]},
                )
                if criado:
                    criados += 1
                else:
                    atualizados += 1
        return Response({"criados": criados, "atualizados": atualizados})


class DisciplinaViewSet(viewsets.ModelViewSet):
    """CRUD de disciplinas."""

    queryset = Disciplina.objects.all().order_by("codigo")
    serializer_class = DisciplinaSerializer
    permission_classes = [LeituraAutenticadaEscritaStaff]


@extend_schema_view(
    list=extend_schema(
        parameters=[
            OpenApiParameter("docente", int, description="Filtra pelo id do docente."),
            OpenApiParameter("turma", str, description="Filtra pelo código da turma."),
            OpenApiParameter("dia_semana", int, description="Filtra pelo dia (1=segunda ... 6=sábado)."),
            OpenApiParameter("campus", str, description="Filtra pelo campus do docente."),
        ]
    )
)
class AulaViewSet(viewsets.ModelViewSet):
    """CRUD de aulas (alocações) com detecção de conflitos e exportação."""

    queryset = Aula.objects.select_related("docente", "disciplina")
    serializer_class = AulaSerializer
    permission_classes = [LeituraAutenticadaEscritaStaff]

    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return qs
        p = self.request.query_params
        if p.get("docente"):
            qs = qs.filter(docente_id=p["docente"])
        if p.get("turma"):
            qs = qs.filter(turma=p["turma"])
        if p.get("dia_semana"):
            qs = qs.filter(dia_semana=p["dia_semana"])
        if p.get("campus"):
            qs = qs.filter(docente__campus=p["campus"])
        return qs

    @extend_schema(
        parameters=[OpenApiParameter("campus", str, description="Exporta apenas o campus indicado.")],
        responses=ExportacaoHorarioSerializer,
    )
    @action(detail=False, methods=["get"], url_path="exportacao")
    def exportacao(self, request):
        """Exporta o horário completo (sem paginação) em JSON versionado."""
        aulas = AulaSerializer(self.get_queryset(), many=True).data
        return Response(
            {
                "versao": "1.0",
                "gerado_em": timezone.now().isoformat(),
                "total": len(aulas),
                "aulas": aulas,
            }
        )

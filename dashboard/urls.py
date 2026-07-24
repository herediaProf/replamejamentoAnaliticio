from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AlunoViewSet,
    ComponenteCurricularViewSet,
    CronogramaSemanalViewSet,
    DesempenhoDescritorViewSet,
    ExportarCSVView,
    ImportarPlanilhaView,
    UnidadeCurricularViewSet,
)

# Configuração do Roteador (Sem o prefixo extra)
router = DefaultRouter()
router.register(r"componentes", ComponenteCurricularViewSet)
router.register(r"unidades", UnidadeCurricularViewSet)
router.register(r"cronogramas", CronogramaSemanalViewSet)
router.register(r"alunos", AlunoViewSet)
router.register(r"desempenhos", DesempenhoDescritorViewSet)

urlpatterns = [
    # Inclui os endpoints do router diretamente na raiz
    path("", include(router.urls)),
    # Endpoints utilitários
    path("exportar-csv/", ExportarCSVView.as_view(), name="exportar-csv"),
    path(
        "importar-planilha/",
        ImportarPlanilhaView.as_view(),
        name="importar-planilha",
    ),
]

import csv
from typing import Generator

from django.db.models import Avg, Count, Q, Value
from django.db.models.functions import Coalesce, Trim
from django.http import HttpResponse, StreamingHttpResponse
from django.shortcuts import render
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .importer import ImportadorPlanilhaPedagógica
from .models import (
    Aluno,
    ComponenteCurricular,
    CronogramaSemanal,
    DesempenhoDescritor,
    UnidadeCurricular,
)
from .serializers import (
    AlunoSerializer,
    ComponenteCurricularSerializer,
    CronogramaSemanalSerializer,
    DesempenhoDescritorSerializer,
    UnidadeCurricularSerializer,
)


class Echo:
    """Objeto auxiliar para permitir streaming direto de linhas CSV via StreamingHttpResponse."""

    def write(self, value: str) -> str:
        return value


class ComponenteCurricularViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ComponenteCurricular.objects.all()
    serializer_class = ComponenteCurricularSerializer
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "codigo"]
    ordering_fields = ["nome", "codigo"]


class UnidadeCurricularViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UnidadeCurricular.objects.select_related("componente").all()
    serializer_class = UnidadeCurricularSerializer
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["componente"]


class CronogramaSemanalViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CronogramaSemanal.objects.select_related(
        "unidade", "unidade__componente"
    ).all()
    serializer_class = CronogramaSemanalSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["bimestre", "unidade"]


class AlunoViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Aluno.objects.all().order_by("nome")
    serializer_class = AlunoSerializer
    pagination_class = None
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_fields = ["turma", "situacao", "escola"]
    search_fields = ["nome", "ra"]
    ordering_fields = ["nome", "total_faltas"]

    @action(detail=True, methods=["get"])
    def analytics(self, request: Request, pk=None) -> Response:
        """
        Retorna o perfil analítico individual do aluno:
        - Comparativo de Radar (Aluno vs Média da Turma)
        - Engajamento (Performance vs Frequência)
        - Descritores em Alerta (< 50% de acertos)
        """
        aluno = self.get_object()
        total_aulas_estimadas = 200
        bimestres = [1, 2]

        desempenhos_aluno_qs = DesempenhoDescritor.objects.filter(
            aluno=aluno, bimestre__in=bimestres
        )
        desempenhos_turma_qs = DesempenhoDescritor.objects.filter(
            aluno__turma=aluno.turma, bimestre__in=bimestres
        )

        media_geral_aluno = (
            desempenhos_aluno_qs.aggregate(media=Avg("porcentagem_acertos"))["media"]
            or 0.0
        )
        media_geral_turma = (
            desempenhos_turma_qs.aggregate(media=Avg("porcentagem_acertos"))["media"]
            or 0.0
        )

        # Mapeamento dinâmico de notas por componente
        mapa_aluno_fk = {
            item["componente_id"]: item["media"]
            for item in desempenhos_aluno_qs.filter(componente__isnull=False)
            .values("componente_id")
            .annotate(media=Avg("porcentagem_acertos"))
        }
        mapa_aluno_txt = {
            item["disciplina_limpa"]: item["media"]
            for item in desempenhos_aluno_qs.annotate(
                disciplina_limpa=Trim("disciplina")
            )
            .values("disciplina_limpa")
            .annotate(media=Avg("porcentagem_acertos"))
        }

        mapa_turma_fk = {
            item["componente_id"]: item["media"]
            for item in desempenhos_turma_qs.filter(componente__isnull=False)
            .values("componente_id")
            .annotate(media=Avg("porcentagem_acertos"))
        }
        mapa_turma_txt = {
            item["disciplina_limpa"]: item["media"]
            for item in desempenhos_turma_qs.annotate(
                disciplina_limpa=Trim("disciplina")
            )
            .values("disciplina_limpa")
            .annotate(media=Avg("porcentagem_acertos"))
        }

        faltas_aluno = aluno.total_faltas or 0
        frequencia_pct = max(
            0.0,
            min(
                100.0,
                round(
                    ((total_aulas_estimadas - faltas_aluno) / total_aulas_estimadas)
                    * 100,
                    1,
                ),
            ),
        )

        componentes = ComponenteCurricular.objects.all().only("id", "nome", "codigo")
        dados_radar = []
        dados_engajamento = []

        for comp in componentes:
            val_aluno = mapa_aluno_fk.get(comp.id)
            if val_aluno is None:
                val_aluno = mapa_aluno_txt.get(comp.nome, media_geral_aluno)

            val_turma = mapa_turma_fk.get(comp.id)
            if val_turma is None:
                val_turma = mapa_turma_txt.get(comp.nome, media_geral_turma)

            label_nome = comp.nome[:20] + "..." if len(comp.nome) > 20 else comp.nome
            val_aluno_f = round(float(val_aluno or 0.0), 1)
            val_turma_f = round(float(val_turma or 0.0), 1)

            dados_radar.append(
                {
                    "disciplina": label_nome,
                    "codigo": comp.codigo or f"C{comp.id}",
                    "aluno": val_aluno_f,
                    "turma": val_turma_f,
                }
            )

            dados_engajamento.append(
                {
                    "disciplina": comp.codigo or label_nome[:10],
                    "desempenho": val_aluno_f,
                    "frequencia": frequencia_pct,
                }
            )

        # Intervenções Críticas
        intervencoes = (
            desempenhos_aluno_qs.filter(porcentagem_acertos__lt=50.0)
            .values(
                "descritor_codigo",
                "descritor_texto",
                "porcentagem_acertos",
                "disciplina",
            )
            .order_by("porcentagem_acertos")[:6]
        )

        lista_intervencoes = [
            {
                "descritor_codigo": item["descritor_codigo"],
                "descritor_texto": item["descritor_texto"],
                "porcentagem_acertos": round(item["porcentagem_acertos"], 1),
                "componente__nome": item["disciplina"] or "Geral / Matriz Técnico",
            }
            for item in intervencoes
        ]

        return Response(
            {
                "aluno": {
                    "id": aluno.id,
                    "nome": aluno.nome,
                    "ra": aluno.ra,
                    "turma": aluno.turma,
                    "escola": aluno.escola,
                    "faltas": faltas_aluno,
                    "frequencia_percentual": frequencia_pct,
                    "media_geral": round(float(media_geral_aluno), 1),
                    "situacao": aluno.situacao,
                    "bimestres": bimestres,
                },
                "radar": dados_radar,
                "engajamento": dados_engajamento,
                "intervencoes": lista_intervencoes,
            }
        )

    @action(detail=False, methods=["get"], url_path="em-risco")
    def em_risco(self, request: Request) -> Response:
        """
        QUERY 1: Retorna lista de alunos em situação de Risco Crítico
        (Média Geral < 50% E Faltas > 15).
        """
        alunos = (
            Aluno.objects.filter(situacao="Ativo")
            .annotate(
                media_acertos=Coalesce(
                    Avg("desempenhos__porcentagem_acertos"), Value(0.0)
                )
            )
            .filter(Q(media_acertos__lt=50.0) & Q(total_faltas__gt=15))
            .values(
                "id", "nome", "ra", "turma", "escola", "total_faltas", "media_acertos"
            )
            .order_by("media_acertos")
        )
        return Response(list(alunos))

    @action(detail=False, methods=["get"], url_path="criticos-disciplina")
    def criticos_disciplina(self, request: Request) -> Response:
        """
        QUERY 2: Retorna alunos com desempenho abaixo do limite em uma disciplina específica.
        Params: ?disciplina_codigo=2700&limite=50.0
        """
        codigo_componente = request.query_params.get("disciplina_codigo")
        limite_nota = float(request.query_params.get("limite", 50.0))

        if not codigo_componente:
            return Response(
                {"error": "O parâmetro 'disciplina_codigo' é obrigatório."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        alunos = (
            Aluno.objects.filter(
                desempenhos__componente__codigo=codigo_componente,
                desempenhos__porcentagem_acertos__lt=limite_nota,
            )
            .annotate(media_disciplina=Avg("desempenhos__porcentagem_acertos"))
            .values(
                "id",
                "nome",
                "ra",
                "turma",
                "escola",
                "total_faltas",
                "media_disciplina",
            )
            .distinct()
            .order_by("media_disciplina")
        )
        return Response(list(alunos))

    @action(detail=False, methods=["get"])
    def turma_analytics(self, request: Request) -> Response:
        """Visão consolidada da turma com categorização de risco pedagógico."""
        turma = request.query_params.get("turma", "3ª SÉRIE C - DS")

        alunos_com_media = Aluno.objects.filter(turma=turma).annotate(
            media_calculada=Coalesce(
                Avg("desempenhos__porcentagem_acertos"), Value(0.0)
            )
        )

        distribuicao_risco = {"CRITICO": 0, "ATENCAO": 0, "OK": 0}
        for aluno in alunos_com_media:
            faltas = aluno.total_faltas or 0
            media = aluno.media_calculada

            if faltas > 15 or (0.0 < media < 50.0):
                distribuicao_risco["CRITICO"] += 1
            elif faltas > 10 or (50.0 <= media < 65.0):
                distribuicao_risco["ATENCAO"] += 1
            else:
                distribuicao_risco["OK"] += 1

        medias_componentes = (
            DesempenhoDescritor.objects.filter(
                Q(aluno__turma=turma) | Q(aluno__ra__icontains="TURMA")
            )
            .values("componente__nome", "componente__codigo")
            .annotate(media_acertos=Avg("porcentagem_acertos"))
            .order_by("componente__codigo")
        )

        return Response(
            {
                "turma": turma,
                "total_alunos": alunos_com_media.count(),
                "distribuicao_risco": distribuicao_risco,
                "desempenho_por_componente": list(medias_componentes),
            }
        )


class DesempenhoDescritorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DesempenhoDescritor.objects.select_related("aluno", "componente").all()
    serializer_class = DesempenhoDescritorSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["bimestre", "aluno", "componente"]
    search_fields = ["disciplina", "descritor_codigo", "descritor_texto"]

    @action(detail=False, methods=["get"], url_path="descritores-criticos")
    def descritores_criticos(self, request: Request) -> Response:
        """
        QUERY 3: Identifica descritores gargalos da turma (média da turma < 50%).
        Params: ?turma=3ª SÉRIE C - DS
        """
        nome_turma = request.query_params.get("turma")
        qs = DesempenhoDescritor.objects.all()

        if nome_turma:
            qs = qs.filter(aluno__turma=nome_turma)

        descritores = (
            qs.values(
                "componente__nome",
                "componente__codigo",
                "descritor_codigo",
                "descritor_texto",
            )
            .annotate(media_descritor=Avg("porcentagem_acertos"))
            .filter(media_descritor__lt=50.0)
            .order_by("media_descritor")
        )
        return Response(list(descritores))

    @action(detail=False, methods=["get"])
    def resumo_bimestre(self, request: Request) -> Response:
        """Agrupa desempenho geral por disciplina e bimestre para tendências."""
        dados = (
            DesempenhoDescritor.objects.annotate(
                disciplina_limpa=Coalesce(Trim("disciplina"), Value(""))
            )
            .values("disciplina_limpa", "bimestre")
            .annotate(
                media_acertos=Avg("porcentagem_acertos"),
                total_questoes=Count("id"),
            )
            .order_by("bimestre", "disciplina_limpa")
        )

        resultado = [
            {
                "disciplina": item["disciplina_limpa"] or "Desenvolvimento de Sistemas",
                "bimestre": item["bimestre"],
                "media_acertos": round(item["media_acertos"] or 0.0, 1),
                "total_questoes": item["total_questoes"],
            }
            for item in dados
        ]

        return Response(resultado)


class ExportarCSVView(APIView):
    """Exportação otimizada via StreamingHttpResponse."""

    def get(self, request: Request) -> StreamingHttpResponse:
        def stream_csv() -> Generator[str, None, None]:
            pseudo_buffer = Echo()
            writer = csv.writer(pseudo_buffer)

            yield writer.writerow(
                [
                    "RA",
                    "Aluno",
                    "Turma",
                    "Componente",
                    "Código Descritor",
                    "Descrição",
                    "% Acertos",
                    "Intervenção Prioritária",
                ]
            )

            desempenhos = DesempenhoDescritor.objects.select_related(
                "aluno", "componente"
            ).iterator(chunk_size=1000)

            for d in desempenhos:
                yield writer.writerow(
                    [
                        d.aluno.ra if d.aluno else "N/A",
                        d.aluno.nome if d.aluno else "Geral",
                        d.aluno.turma if d.aluno else "N/A",
                        (
                            d.componente.codigo
                            if d.componente
                            else (d.disciplina or "N/A")
                        ),
                        d.descritor_codigo,
                        d.descritor_texto,
                        d.porcentagem_acertos,
                        "SIM" if (d.porcentagem_acertos or 0.0) < 50.0 else "NÃO",
                    ]
                )

        response = StreamingHttpResponse(
            stream_csv(), content_type="text/csv; charset=utf-8-sig"
        )
        response["Content-Disposition"] = (
            'attachment; filename="relatorio_eduanalytica.csv"'
        )
        return response


class ImportarPlanilhaView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request: Request, *args, **kwargs) -> Response:
        file_obj = request.FILES.get("file")

        if not file_obj:
            return Response(
                {"error": "Nenhum arquivo foi enviado."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        extensao = file_obj.name.split(".")[-1].lower()
        if extensao not in ["csv", "xlsx", "xls"]:
            return Response(
                {
                    "error": "Formato de arquivo inválido. Envie um arquivo .csv, .xls ou .xlsx."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            total = ImportadorPlanilhaPedagógica.processar_arquivo(
                file_obj, file_obj.name
            )
            return Response(
                {
                    "message": f"Sucesso! {total} registros foram importados/atualizados."
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return Response(
                {"error": f"Erro no processamento: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )


def index(request):
    """View principal da Dashboard (Renderização SSR)."""
    total_alunos = Aluno.objects.count()
    total_componentes = ComponenteCurricular.objects.count()

    descritores_criticos = (
        DesempenhoDescritor.objects.filter(porcentagem_acertos__lt=50.0)
        .select_related("componente")
        .order_by("porcentagem_acertos")[:5]
    )

    context = {
        "total_alunos": total_alunos,
        "total_componentes": total_componentes,
        "descritores_criticos": descritores_criticos,
    }
    return render(request, "dashboard/index.html", context)

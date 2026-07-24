from django.contrib import admin
from .models import (
    ComponenteCurricular,
    UnidadeCurricular,
    CronogramaSemanal,
    Aluno,
    DesempenhoDescritor,
)


@admin.register(ComponenteCurricular)
class ComponenteAdmin(admin.ModelAdmin):
    list_display = ("codigo", "nome", "aulas_semanais")
    search_fields = ("codigo", "nome")


@admin.register(UnidadeCurricular)
class UnidadeAdmin(admin.ModelAdmin):
    list_display = ("codigo_unidade", "nome_unidade", "componente")
    list_filter = ("componente",)


@admin.register(CronogramaSemanal)
class CronogramaAdmin(admin.ModelAdmin):
    list_display = ("semana", "bimestre", "tema_da_semana", "tipo_ch", "unidade")
    list_filter = ("bimestre", "unidade__componente")


@admin.register(Aluno)
class AlunoAdmin(admin.ModelAdmin):
    list_display = ("ra", "nome", "escola", "turma", "situacao", "total_faltas")
    search_fields = ("nome", "ra", "escola")
    list_filter = ("escola", "turma", "situacao")


@admin.register(DesempenhoDescritor)
class DesempenhoAdmin(admin.ModelAdmin):
    list_display = ("aluno", "descritor_codigo", "porcentagem_acertos", "bimestre")
    search_fields = ("aluno__nome", "aluno__ra", "descritor_codigo")
    list_filter = ("bimestre", "aluno__turma", "aluno__escola")

from rest_framework import serializers
from .models import (
    ComponenteCurricular,
    UnidadeCurricular,
    CronogramaSemanal,
    Aluno,
    DesempenhoDescritor,
)


class ComponenteCurricularSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComponenteCurricular
        fields = ["id", "codigo", "nome", "aulas_semanais"]


class UnidadeCurricularSerializer(serializers.ModelSerializer):
    componente_nome = serializers.ReadOnlyField(source="componente.nome")
    componente_codigo = serializers.ReadOnlyField(source="componente.codigo")

    class Meta:
        model = UnidadeCurricular
        fields = [
            "id",
            "componente",
            "componente_nome",
            "componente_codigo",
            "codigo_unidade",
            "nome_unidade",
        ]


class CronogramaSemanalSerializer(serializers.ModelSerializer):
    unidade_nome = serializers.ReadOnlyField(source="unidade.nome_unidade")
    componente_nome = serializers.ReadOnlyField(source="unidade.componente.nome")

    class Meta:
        model = CronogramaSemanal
        fields = [
            "id",
            "unidade",
            "unidade_nome",
            "componente_nome",
            "semana",
            "bimestre",
            "tema_da_semana",
            "tipo_ch",
        ]


class AlunoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aluno
        fields = [
            "id",
            "ra",
            "nome",
            "turma",
            "situacao",
            "total_faltas",
        ]


class DesempenhoDescritorSerializer(serializers.ModelSerializer):
    aluno_nome = serializers.ReadOnlyField(source="aluno.nome")
    aluno_ra = serializers.ReadOnlyField(source="aluno.ra")
    componente_nome = serializers.ReadOnlyField(source="componente.nome")
    componente_codigo = serializers.ReadOnlyField(source="componente.codigo")

    class Meta:
        model = DesempenhoDescritor
        fields = [
            "id",
            "aluno",
            "aluno_nome",
            "aluno_ra",
            "componente",
            "componente_nome",
            "componente_codigo",
            "serie",
            "disciplina",
            "aula",
            "questao",
            "descritor_codigo",
            "descritor_texto",
            "porcentagem_acertos",
            "bimestre",
            "created_at",
        ]

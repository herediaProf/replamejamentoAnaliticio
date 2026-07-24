from django.db import models


class ComponenteCurricular(models.Model):
    codigo = models.CharField("Código", max_length=50, blank=True, null=True)
    nome = models.CharField("Nome da Disciplina", max_length=255)
    aulas_semanais = models.PositiveIntegerField("Aulas Semanais", default=2)

    class Meta:
        verbose_name = "Componente Curricular"
        verbose_name_plural = "Componentes Curriculares"
        ordering = ["nome"]
        indexes = [
            models.Index(fields=["codigo"], name="idx_componente_codigo"),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.nome}" if self.codigo else self.nome


class UnidadeCurricular(models.Model):
    componente = models.ForeignKey(
        ComponenteCurricular,
        on_delete=models.CASCADE,
        related_name="unidades",
        verbose_name="Componente Curricular",
    )
    codigo_unidade = models.CharField(
        "Código da Unidade", max_length=50, blank=True, null=True
    )
    nome_unidade = models.CharField("Nome da Unidade", max_length=255)

    class Meta:
        verbose_name = "Unidade Curricular"
        verbose_name_plural = "Unidades Curriculares"
        ordering = ["componente", "codigo_unidade"]
        constraints = [
            models.UniqueConstraint(
                fields=["componente", "codigo_unidade"],
                name="unique_componente_unidade",
            )
        ]

    def __str__(self):
        if self.codigo_unidade:
            return f"{self.codigo_unidade} - {self.nome_unidade}"
        return self.nome_unidade


class Aluno(models.Model):
    ra = models.CharField("RA do Aluno", max_length=30, unique=True)
    nome = models.CharField("Nome Completo", max_length=255)
    escola = models.CharField(
        "Escola", max_length=255, default="E.E. Maria José da Penha Frugoli"
    )
    turma = models.CharField("Turma", max_length=100)
    situacao = models.CharField("Situação", max_length=50, default="Ativo")
    total_faltas = models.PositiveIntegerField("Total de Faltas", default=0)

    class Meta:
        verbose_name = "Aluno"
        verbose_name_plural = "Alunos"
        ordering = ["escola", "turma", "nome"]
        indexes = [
            # Otimiza filtros por escola e turma no dashboard
            models.Index(fields=["escola", "turma"], name="idx_aluno_escola_turma"),
        ]

    def __str__(self):
        return f"{self.nome} ({self.ra}) - {self.turma}"


class CronogramaSemanal(models.Model):
    unidade = models.ForeignKey(
        UnidadeCurricular,
        on_delete=models.CASCADE,
        related_name="cronogramas",
        verbose_name="Unidade Curricular",
    )
    semana = models.PositiveIntegerField("Semana Letiva")
    bimestre = models.PositiveIntegerField("Bimestre", default=1)
    tema_da_semana = models.TextField("Tema da Semana")
    tipo_ch = models.CharField(
        "Tipo de Carga Horária", max_length=50, default="Presencial"
    )

    class Meta:
        verbose_name = "Cronograma Semanal"
        verbose_name_plural = "Cronogramas Semanais"
        ordering = ["bimestre", "semana"]
        constraints = [
            models.UniqueConstraint(
                fields=["unidade", "bimestre", "semana"],
                name="unique_cronograma_unidade_bimestre_semana",
            )
        ]

    def __str__(self):
        return f"Bimestre {self.bimestre} | Sem. {self.semana} - {self.unidade.nome_unidade}"


class DesempenhoDescritor(models.Model):
    aluno = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="desempenhos",
        null=True,
        blank=True,
        verbose_name="Aluno",
    )
    componente = models.ForeignKey(
        ComponenteCurricular,
        on_delete=models.SET_NULL,
        related_name="desempenhos",
        null=True,
        blank=True,
        verbose_name="Componente Curricular",
    )
    disciplina = models.CharField(
        "Nome da Disciplina (redundante/cache)",
        max_length=255,
        blank=True,
        null=True,
    )
    descritor_codigo = models.CharField("Código do Descritor", max_length=100)
    descritor_texto = models.TextField("Texto do Descritor")
    porcentagem_acertos = models.FloatField("Porcentagem de Acertos", default=0.0)
    bimestre = models.PositiveIntegerField("Bimestre", default=1)
    questao = models.CharField("Questão", max_length=20, blank=True, null=True)

    class Meta:
        verbose_name = "Desempenho por Descritor"
        verbose_name_plural = "Desempenhos por Descritores"
        indexes = [
            # Acelera relatórios de alunos vs matérias por bimestre
            models.Index(
                fields=["aluno", "componente", "bimestre"],
                name="idx_desempenho_aluno_comp_bim",
            ),
            # Acelera matrizes de calor por descritor no PostgreSQL
            models.Index(fields=["descritor_codigo"], name="idx_desempenho_descritor"),
        ]
        constraints = [
            # Evita registrar o mesmo descritor/questão duplicado no mesmo bimestre para um aluno
            models.UniqueConstraint(
                fields=[
                    "aluno",
                    "componente",
                    "descritor_codigo",
                    "questao",
                    "bimestre",
                ],
                name="unique_desempenho_aluno_questao_bim",
            )
        ]

    def __str__(self):
        aluno_nome = self.aluno.nome if self.aluno else "Perfil Sintético"
        return f"{aluno_nome} - {self.descritor_codigo} ({self.porcentagem_acertos}%)"

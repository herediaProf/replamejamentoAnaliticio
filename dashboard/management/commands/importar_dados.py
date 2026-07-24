import csv
import re
import os
import pandas as pd
from django.core.management.base import BaseCommand
from dashboard.models import (
    ComponenteCurricular,
    UnidadeCurricular,
    CronogramaSemanal,
    Aluno,
    DesempenhoDescritor,
)


class Command(BaseCommand):
    help = (
        "Popula o banco de dados do EduAnalytica a partir dos arquivos na pasta dados/"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--pasta",
            type=str,
            default="dados",
            help="Caminho da pasta com os arquivos",
        )

    def handle(self, *args, **options):
        pasta_dados = options["pasta"]

        # --- 1. IMPORTAR MATRIZ CURRICULAR (EXCEL / SIS) ---
        arquivo_excel = os.path.join(
            pasta_dados,
            "4. Ensino Médio - Itinerário Técnico - Escopo-sequência - 2ª série.xlsx",
        )

        if os.path.exists(arquivo_excel):
            self.stdout.write(
                self.style.SUCCESS(f"📌 Processando Matriz Curricular: {arquivo_excel}")
            )

            df_sis = pd.read_excel(arquivo_excel, sheet_name="SIS", skiprows=1)
            df_sis.columns = [
                "ch_tipo",
                "componente_nome",
                "componente_codigo",
                "aulas_semanais",
                "unidade_nome",
                "unidade_codigo",
                "tema_semana",
                "semana",
                "bimestre",
            ]
            df_sis = df_sis.dropna(subset=["componente_nome", "semana"])

            for _, row in df_sis.iterrows():
                comp, _ = ComponenteCurricular.objects.get_or_create(
                    codigo=str(row["componente_codigo"]).strip(),
                    defaults={
                        "nome": str(row["componente_nome"]).strip(),
                        "aulas_semanais": (
                            int(row["aulas_semanais"])
                            if pd.notnull(row["aulas_semanais"])
                            else 3
                        ),
                    },
                )

                unid, _ = UnidadeCurricular.objects.get_or_create(
                    componente=comp,
                    codigo_unidade=str(row["unidade_codigo"]).strip(),
                    defaults={"nome_unidade": str(row["unidade_nome"]).strip()},
                )

                CronogramaSemanal.objects.get_or_create(
                    unidade=unid,
                    semana=int(row["semana"]),
                    defaults={
                        "tema_da_semana": str(row["tema_semana"]).strip(),
                        "tipo_ch": (
                            str(row["ch_tipo"]).strip()[0].upper()
                            if pd.notnull(row["ch_tipo"])
                            else "T"
                        ),
                        "bimestre": (
                            int(row["bimestre"]) if pd.notnull(row["bimestre"]) else 1
                        ),
                    },
                )
            self.stdout.write(self.style.SUCCESS("✅ Matriz Curricular importada!"))

        # --- 2. IMPORTAR DESCRITORES E DESEMPENHO (CSV POR QUESTÃO) ---
        csv_2bi = os.path.join(pasta_dados, "RESULTADOS POR QUESTÃO2BI(Export).csv")

        if os.path.exists(csv_2bi):
            self.stdout.write(
                self.style.SUCCESS(f"📌 Processando Descritores do 2º Bi: {csv_2bi}")
            )
            df_questoes = pd.read_csv(csv_2bi, sep=None, engine="python")

            df_questoes.columns = [
                c.replace("\ufeff", "").strip() for c in df_questoes.columns
            ]

            aluno_turma, _ = Aluno.objects.get_or_create(
                ra="TURMA_2C",
                defaults={"nome": "MÉDIA DA TURMA 2ª C", "turma": "2ª SÉRIE C"},
            )

            count_descritores = 0
            for _, row in df_questoes.iterrows():
                desc_cod = str(row.get("Descritor", "")).strip()
                disciplina_nome = str(row.get("Disciplina", "")).strip()

                acertos_raw = (
                    str(row.get("(%) Acertos", "0"))
                    .replace("%", "")
                    .replace(",", ".")
                    .strip()
                )
                try:
                    pct_acertos = float(acertos_raw)
                except ValueError:
                    pct_acertos = 0.0

                if desc_cod and desc_cod != "nan":
                    comp = ComponenteCurricular.objects.filter(
                        nome__icontains=disciplina_nome
                    ).first()
                    DesempenhoDescritor.objects.create(
                        aluno=aluno_turma,
                        componente=comp,
                        descritor_codigo=desc_cod,
                        descritor_texto=f"Questão {row.get('Questão', '')} - Aula {row.get('Aula', '')}",
                        porcentagem_acertos=pct_acertos,
                        bimestre=2,
                    )
                    count_descritores += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {count_descritores} registros de descritores importados!"
                )
            )

        # --- 3. IMPORTAR ALUNOS E NOTAS (MAPÃO CSV) ---
        mapao_file = next(
            (f for f in os.listdir(pasta_dados) if "Mapão" in f or "(Mapão).csv" in f),
            None,
        )
        if mapao_file:
            path_mapao = os.path.join(pasta_dados, mapao_file)
            self.stdout.write(
                self.style.SUCCESS(f"📌 Processando Mapão da Turma: {path_mapao}")
            )

            count_alunos = 0
            with open(path_mapao, mode="r", encoding="utf-8", errors="ignore") as f:
                reader = csv.reader(f, delimiter=";")
                linhas = list(reader)

                # Localiza a linha onde começa a tabela de alunos (após o cabeçalho "ALUNO")
                start_idx = None
                for idx, row in enumerate(linhas):
                    if row and len(row) > 0 and "ALUNO" in row[0].upper():
                        start_idx = idx
                        break

                if start_idx is not None:
                    # Pula a linha do cabeçalho "ALUNO" e a linha dos subcabeçalhos "Nº/M/F/AC"
                    for idx_linha, row in enumerate(linhas[start_idx + 2 :], start=1):
                        if not row or not row[0]:
                            continue

                        nome_aluno = row[0].strip()
                        situacao = row[1].strip() if len(row) > 1 else ""

                        # Ignora linhas de rodapé com resumos ou totais
                        if any(
                            term in nome_aluno.upper()
                            for term in ["TOTAL", "MÉDIA", "AULAS"]
                        ):
                            continue

                        # O Mapão da SED não exibe o RA explicitamente no CSV, geramos um RA sintético único baseado no índice/nome se necessário
                        ra_sintetico = f"2026_2C_{idx_linha:02d}"

                        Aluno.objects.update_or_create(
                            nome=nome_aluno,
                            defaults={
                                "ra": ra_sintetico,
                                "turma": "2ª SÉRIE C",
                            },
                        )
                        count_alunos += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {count_alunos} alunos cadastrados com sucesso do Mapão!"
                )
            )

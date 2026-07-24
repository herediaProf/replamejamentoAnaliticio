import os
import pandas as pd
from django.core.management.base import BaseCommand
from django.db import transaction
from dashboard.models import Aluno, ComponenteCurricular, DesempenhoDescritor


class Command(BaseCommand):
    help = "Popula o desempenho de descritores gerais a partir do arquivo CSV de exportação"

    def add_arguments(self, parser):
        parser.add_argument(
            "--arquivo",
            type=str,
            default="dados/RESULTADOS POR QUESTÃO - Export.csv",
            help="Caminho do CSV de exportação",
        )
        parser.add_argument(
            "--escola",
            type=str,
            default="E.E. Walkir Vergani",
            help="Nome da escola associada aos dados gerais",
        )
        parser.add_argument(
            "--turma",
            type=str,
            default="2º Ano C",
            help="Nome da turma associada aos dados gerais",
        )

    def handle(self, *args, **options):
        csv_file = options["arquivo"]
        escola_nome = options["escola"]
        turma_nome = options["turma"]

        if not os.path.exists(csv_file):
            self.stdout.write(
                self.style.ERROR(f"❌ Erro: O arquivo '{csv_file}' não foi encontrado.")
            )
            return

        self.stdout.write(self.style.WARNING(f"📖 Lendo o arquivo '{csv_file}'..."))

        try:
            df = pd.read_csv(csv_file, encoding="utf-8-sig")
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Erro ao ler o CSV: {e}"))
            return

        registros_processados = 0

        # Envolve toda a operação em uma transação atômica (tudo ou nada)
        with transaction.atomic():
            # 1. Obtém ou cria um aluno sintético 'Consolidado/Turma' para evitar NULL no banco
            aluno_geral, _ = Aluno.objects.get_or_create(
                ra="GERAL_TURMA",
                defaults={
                    "nome": "Rendimento Geral da Turma",
                    "escola": escola_nome,
                    "turma": turma_nome,
                },
            )

            for index, row in df.iterrows():
                # Tratamento da porcentagem de acertos
                acertos_str = (
                    str(row.get("(%) Acertos", "0"))
                    .replace("%", "")
                    .replace(",", ".")
                    .strip()
                )
                try:
                    porcentagem = float(acertos_str)
                except ValueError:
                    porcentagem = 0.0

                # Descritor/Habilidade
                descritor_texto = str(row.get("Descritor", "")).strip()
                if not descritor_texto or descritor_texto.lower() == "nan":
                    descritor_texto = "Sem descrição"

                # Disciplina e Código do Componente
                disciplina_raw = str(row.get("Disciplina", "")).strip()
                if "-" in disciplina_raw:
                    partes = disciplina_raw.rsplit("-", 1)
                    nome_comp = partes[0].strip()
                    cod_comp = partes[1].strip()
                else:
                    nome_comp = disciplina_raw
                    cod_comp = disciplina_raw[:10].upper()

                # Busca ou cria o Componente Curricular
                componente, _ = ComponenteCurricular.objects.get_or_create(
                    codigo=cod_comp,
                    defaults={"nome": nome_comp, "aulas_semanais": 4},
                )

                descritor_codigo = f"D{index + 1:02d}"
                questao_label = f"Q{index + 1}"

                # Atualiza ou cria para evitar duplicidade ao reexecutar o script
                DesempenhoDescritor.objects.update_or_create(
                    aluno=aluno_geral,
                    componente=componente,
                    descritor_codigo=descritor_codigo,
                    bimestre=1,
                    defaults={
                        "disciplina": nome_comp,
                        "descritor_texto": descritor_texto,
                        "porcentagem_acertos": porcentagem,
                        # Descomente se o campo 'questao' existir no model:
                        # "questao": questao_label,
                    },
                )
                registros_processados += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Importação concluída com sucesso! {registros_processados} descritores salvos/atualizados."
            )
        )

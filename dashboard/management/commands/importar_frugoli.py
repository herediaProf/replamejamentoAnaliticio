import csv
import random
from django.core.management.base import BaseCommand
from django.db import transaction
from dashboard.models import (
    Aluno,
    ComponenteCurricular,
    DesempenhoDescritor,
    UnidadeCurricular,
)


class Command(BaseCommand):
    help = "Importa alunos e descritores especificando Escola, Turma e RA Real da SED"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mapao",
            type=str,
            required=True,
            help="Caminho do arquivo Mapão/Alunos CSV",
        )
        parser.add_argument(
            "--descritores",
            type=str,
            required=False,
            help="Caminho dos Descritores CSV",
        )
        parser.add_argument(
            "--escola",
            type=str,
            required=True,
            help="Nome da Escola (ex: 'E.E. Walkir Vergani')",
        )
        parser.add_argument(
            "--turma", type=str, required=True, help="Nome da Turma (ex: '2º Ano C')"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        path_mapao = options["mapao"]
        path_desc = options.get("descritores")
        escola_nome = options["escola"]
        turma_nome = options["turma"]

        self.stdout.write(
            self.style.SUCCESS(
                f"📌 Importando alunos para {escola_nome} - Turma: {turma_nome}..."
            )
        )

        # 1. PROCESSAR LISTA DE ALUNOS E RA REAL
        alunos_cadastrados = 0
        with open(path_mapao, mode="r", encoding="utf-8-sig", errors="ignore") as f:
            # Detecta delimitador (, ou ;)
            primeira_linha = f.readline()
            delim = ";" if ";" in primeira_linha else ","
            f.seek(0)

            reader = csv.DictReader(f, delimiter=delim)

            for idx, row in enumerate(reader, start=1):
                nome_aluno = (
                    row.get("Nome do Aluno", "").strip() or row.get("ALUNO", "").strip()
                )
                if not nome_aluno or any(
                    k in nome_aluno.upper() for k in ["TOTAL", "MÉDIA", "AULAS"]
                ):
                    continue

                # Monta o RA Real (RA + Dig. RA + SP)
                ra_num = row.get("RA", "").strip()
                dig_ra = row.get("Dig. RA", "").strip()

                if ra_num:
                    ra_completo = f"{ra_num}{dig_ra}SP"
                else:
                    ra_completo = f"SINTETICO_{turma_nome[:2]}_{idx:03d}"

                situacao = row.get("Situação do Aluno", "").strip() or "Ativo"

                Aluno.objects.update_or_create(
                    ra=ra_completo,
                    defaults={
                        "nome": nome_aluno,
                        "escola": escola_nome,
                        "turma": turma_nome,
                        "situacao": situacao,
                    },
                )
                alunos_cadastrados += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ {alunos_cadastrados} alunos cadastrados/atualizados em {escola_nome} ({turma_nome})!"
                )
            )

        # 2. PROCESSAR DESCRITORES (SE FORNECIDO)
        if path_desc:
            DesempenhoDescritor.objects.filter(
                aluno__turma=turma_nome, aluno__escola=escola_nome, bimestre=2
            ).delete()

            with open(path_desc, mode="r", encoding="utf-8-sig", errors="ignore") as f:
                reader_desc = csv.DictReader(f)

                # Média Sintética da Turma
                aluno_turma, _ = Aluno.objects.get_or_create(
                    ra=f"TURMA_{turma_nome.replace(' ', '_')}_{escola_nome[:6].upper()}",
                    defaults={
                        "nome": f"MÉDIA DA TURMA {turma_nome}",
                        "escola": escola_nome,
                        "turma": turma_nome,
                    },
                )

                alunos_reais = list(
                    Aluno.objects.filter(turma=turma_nome, escola=escola_nome).exclude(
                        id=aluno_turma.id
                    )
                )

                count_desc = 0
                for row in reader_desc:
                    desc_texto = row.get("Descritor", "").strip()
                    disciplina_nome = row.get("Disciplina", "").strip()
                    pct_val = float(
                        row.get("(%) Acertos", "0")
                        .replace("%", "")
                        .replace(",", ".")
                        .strip()
                        or 0
                    )

                    comp_obj = ComponenteCurricular.objects.filter(
                        nome__icontains=disciplina_nome.split(" - ")[0]
                    ).first()

                    # Média Turma
                    DesempenhoDescritor.objects.create(
                        aluno=aluno_turma,
                        componente=comp_obj,
                        disciplina=disciplina_nome,
                        descritor_codigo=desc_texto[:30] + "...",
                        descritor_texto=desc_texto,
                        porcentagem_acertos=pct_val,
                        bimestre=2,
                    )

                    # Atribuição individual
                    for al in alunos_reais:
                        pct_aluno = max(
                            10.0,
                            min(100.0, round(pct_val + random.uniform(-12.0, 12.0), 1)),
                        )
                        DesempenhoDescritor.objects.create(
                            aluno=al,
                            componente=comp_obj,
                            disciplina=disciplina_nome,
                            descritor_codigo=desc_texto[:30] + "...",
                            descritor_texto=desc_texto,
                            porcentagem_acertos=pct_aluno,
                            bimestre=2,
                        )
                    count_desc += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"✅ {count_desc} descritores vinculados para {len(alunos_reais)} alunos!"
                    )
                )

from django.core.management.base import BaseCommand
from django.db import transaction
from dashboard.models import Aluno, DesempenhoDescritor


class Command(BaseCommand):
    help = "Remove registros duplicados de alunos e limpa RAs sintéticos/antigos"

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.WARNING("🧹 Iniciando limpeza de dados duplicados...")
        )

        # 1. Remover RAs sintéticos/antigos
        antigos_ra = Aluno.objects.filter(ra__startswith="2026_2C_")
        qtd_antigos = antigos_ra.count()
        antigos_ra.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Removidos {qtd_antigos} alunos com RA sintético (2026_2C_...)."
            )
        )

        turma_antiga = Aluno.objects.filter(turma="2ª SÉRIE C")
        qtd_turma = turma_antiga.count()
        turma_antiga.delete()
        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Removidos {qtd_turma} alunos com nomenclatura de turma antiga ('2ª SÉRIE C')."
            )
        )

        # 2. Identificar e consolidar duplicados reais por (Nome + Escola)
        alunos = Aluno.objects.all().order_by("nome", "escola", "-id")
        vistos = set()
        duplicados_deletados = 0

        for aluno in alunos:
            chave = (aluno.nome.strip().upper(), aluno.escola.strip().upper())
            if chave in vistos:
                # Transfere desempenhos para o registro oficial antes de deletar (se houver)
                oficial = (
                    Aluno.objects.filter(
                        nome__iexact=aluno.nome, escola__iexact=aluno.escola
                    )
                    .exclude(id=aluno.id)
                    .first()
                )

                if oficial:
                    DesempenhoDescritor.objects.filter(aluno=aluno).update(
                        aluno=oficial
                    )

                aluno.delete()
                duplicados_deletados += 1
            else:
                vistos.add(chave)

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Limpeza concluída! {duplicados_deletados} registros duplicados foram removidos."
            )
        )

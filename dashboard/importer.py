import pandas as pd
from django.db import transaction
from .models import Aluno, ComponenteCurricular, DesempenhoDescritor


class ImportadorPlanilhaPedagógica:
    """
    Classe responsável por processar planilhas CSV/XLSX,
    normalizar dados e atualizar o banco de forma transacional.
    """

    @staticmethod
    def processar_arquivo(file_obj, filename_str):
        # 1. Identifica a extensão do arquivo
        if filename_str.endswith(".csv"):
            df = pd.read_csv(file_obj)
        elif filename_str.endswith((".xls", ".xlsx")):
            df = pd.read_excel(file_obj)
        else:
            raise ValueError("Formato não suportado. Envie um arquivo CSV ou XLSX.")

        # Limpeza e padronização dos nomes das colunas
        df.columns = [str(col).strip().upper() for col in df.columns]

        registros_processados = 0

        # 2. Executa toda a importação dentro de uma transação atômica
        with transaction.atomic():
            for index, row in df.iterrows():
                ra = str(row.get("RA", "")).strip()
                nome_aluno = str(row.get("ALUNO", "")).strip()
                turma = str(row.get("TURMA", "2ª SÉRIE C")).strip()
                cod_componente = str(row.get("COMPONENTE", "COMP01")).strip()
                nome_componente = str(row.get("DISCIPLINA", "Geral")).strip()
                descritor_codigo = str(row.get("DESCRITOR", "D01")).strip()
                descritor_texto = str(row.get("HABILIDADE", "")).strip()
                porcentagem = float(row.get("PORCENTAGEM", 0.0))
                bimestre = int(row.get("BIMESTRE", 1))

                if not ra or not nome_aluno:
                    continue

                # Busca ou cria o Aluno
                aluno, _ = Aluno.objects.get_or_create(
                    ra=ra, defaults={"nome": nome_aluno, "turma": turma}
                )

                # Busca ou cria o Componente Curricular
                componente, _ = ComponenteCurricular.objects.get_or_create(
                    codigo=cod_componente,
                    defaults={"nome": nome_componente, "aulas_semanais": 4},
                )

                # Cria ou atualiza o Desempenho do Descritor
                DesempenhoDescritor.objects.update_or_create(
                    aluno=aluno,
                    componente=componente,
                    descritor_codigo=descritor_codigo,
                    bimestre=bimestre,
                    defaults={
                        "descritor_texto": descritor_texto,
                        "porcentagem_acertos": porcentagem,
                        "disciplina": nome_componente,
                    },
                )
                registros_processados += 1

        return registros_processados

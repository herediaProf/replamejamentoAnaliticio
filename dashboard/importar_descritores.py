import os
import django
import pandas as pd

# Configura as variáveis do Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "eduanalytica.settings")
django.setup()

from dashboard.models import ComponenteCurricular, DesempenhoDescritor


def popular_desempenho_descritores():
    csv_file = "RESULTADOS POR QUESTÃO - Export.csv"

    if not os.path.exists(csv_file):
        print(f"Erro: O arquivo '{csv_file}' não foi encontrado na raiz do projeto.")
        return

    df = pd.read_csv(csv_file)
    registros_criados = 0

    print(f"Lendo {len(df)} linhas do arquivo...")

    for index, row in df.iterrows():
        # 1. Tratamento do valor percentual ("82,1%" -> 82.1)
        acertos_str = (
            str(row.get("(%) Acertos", "0")).replace("%", "").replace(",", ".").strip()
        )
        try:
            porcentagem = float(acertos_str)
        except ValueError:
            porcentagem = 0.0

        descritor_texto = str(row.get("Descritor", "")).strip()
        if descritor_texto == "nan":
            descritor_texto = "Sem descrição"

        disciplina_raw = str(row.get("Disciplina", "")).strip()
        questao_link = str(row.get("Questão", "")).strip()
        aula_link = str(row.get("Aula", "")).strip()

        # Separar código e nome da disciplina se houver o traço '-'
        if "-" in disciplina_raw:
            partes = disciplina_raw.rsplit("-", 1)
            nome_comp = partes[0].strip()
            cod_comp = partes[1].strip()
        else:
            nome_comp = disciplina_raw
            cod_comp = disciplina_raw[:10].upper()

        # 2. Busca ou cria o Componente Curricular correspondente
        componente, _ = ComponenteCurricular.objects.get_or_create(
            codigo=cod_comp, defaults={"nome": nome_comp, "aulas_semanais": 4}
        )

        # 3. Cria o registro de Desempenho por Descritor (Geral da Turma/Série)
        descritor_codigo = f"D{index + 1:02d}"

        DesempenhoDescritor.objects.create(
            aluno=None,  # Registro consolidado por questão/turma
            componente=componente,
            disciplina=nome_comp,
            descritor_codigo=descritor_codigo,
            descritor_texto=descritor_texto,
            porcentagem_acertos=porcentagem,
            bimestre=1,
            questao=f"Q{index + 1}",
        )
        registros_criados += 1

    print(
        f"✅ Importação concluída com sucesso! {registros_criados} registros salvos no banco."
    )


if __name__ == "__main__":
    popular_desempenho_descritores()

# dashboard/migrations/0005_auto_20260721_1307.py

from django.db import migrations

FORWARD_SQL = """
-- 1. FUNCTION: Média da turma em determinado Descritor
CREATE OR REPLACE FUNCTION fn_media_turma_descritor(p_turma_id INT, p_descritor_id INT)
RETURNS NUMERIC AS $$
DECLARE
    v_media NUMERIC;
BEGIN
    SELECT AVG(d.porcentagem_acertos)
    INTO v_media
    FROM dashboard_desempenhodescritor d
    JOIN dashboard_aluno al ON al.id = d.aluno_id
    WHERE al.turma_id = p_turma_id AND d.id = p_descritor_id;
    
    RETURN COALESCE(ROUND(v_media, 1), 0.0);
END;
$$ LANGUAGE plpgsql;


-- 2. TABELA DE LOG: Logs de Intervenções Críticas
CREATE TABLE IF NOT EXISTS dashboard_intervencaolog (
    id SERIAL PRIMARY KEY,
    aluno_id INT REFERENCES dashboard_aluno(id) ON DELETE CASCADE,
    descritor_id INT REFERENCES dashboard_desempenhodescritor(id) ON DELETE CASCADE,
    porcentagem_acertos FLOAT,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 3. TRIGGER: Dispara quando a porcentagem de acertos for menor que 50%
CREATE OR REPLACE FUNCTION fn_check_intervencao_critica()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.porcentagem_acertos < 50.0 THEN
        INSERT INTO dashboard_intervencaolog (aluno_id, descritor_id, porcentagem_acertos)
        VALUES (NEW.aluno_id, NEW.id, NEW.porcentagem_acertos);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_alerta_intervencao ON dashboard_desempenhodescritor;
CREATE TRIGGER trg_alerta_intervencao
AFTER INSERT OR UPDATE ON dashboard_desempenhodescritor
FOR EACH ROW
EXECUTE FUNCTION fn_check_intervencao_critica();
"""

REVERSE_SQL = """
DROP TRIGGER IF EXISTS trg_alerta_intervencao ON dashboard_desempenhodescritor;
DROP FUNCTION IF EXISTS fn_check_intervencao_critica();
DROP TABLE IF EXISTS dashboard_intervencaolog CASCADE;
DROP FUNCTION IF EXISTS fn_media_turma_descritor(INT, INT);
"""


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0004_turma_alter_aluno_nome_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql=FORWARD_SQL,
            reverse_sql=REVERSE_SQL,
        ),
    ]

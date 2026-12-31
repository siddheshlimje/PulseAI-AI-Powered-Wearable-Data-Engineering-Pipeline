"""Export synthetic demo rows to a SQL worksheet. No network or credentials."""
from contextlib import closing
from datetime import date
import pipeline as p


def literal(value):
    if value is None:
        return 'NULL'
    if isinstance(value,str):
        return "'"+value.replace("'","''")+"'"
    return str(value)


if __name__=='__main__':
    if p.REAL:
        raise SystemExit('Only synthetic demo export is supported.')
    with closing(p.connect()) as db:
        p.ingest(db,date.today())
        rows = db.execute('SELECT * FROM daily ORDER BY day_key DESC,user_id LIMIT 270').fetchall()
    values = ',\n'.join('('+','.join(map(literal,row))+')' for row in rows)
    names = ', '.join(rows[0].keys())
    sql = f"""-- Synthetic data only. Use an empty practice schema.
-- Running this in Snowflake can consume credits. The local app never runs this file.
CREATE TABLE IF NOT EXISTS daily (
 user_id VARCHAR, day_key VARCHAR, device VARCHAR, hours FLOAT, sleep INTEGER,
 rhr INTEGER, steps INTEGER, minutes_active INTEGER, activity VARCHAR,
 recovery INTEGER, stress INTEGER, day_num INTEGER, week_start VARCHAR, batch_id INTEGER
);
MERGE INTO daily AS t USING (
 SELECT * FROM VALUES
{values}
 AS v({names})
) AS s ON t.user_id = s.user_id AND t.day_key = s.day_key
WHEN MATCHED THEN UPDATE ALL BY NAME
WHEN NOT MATCHED THEN INSERT ALL BY NAME;

"""
    sql += (p.ROOT/'sql/views.sql').read_text()
    sql += '\nSELECT * FROM overview ORDER BY day_key DESC, user_id LIMIT 21;\n'
    target = p.HOME/'snowflake_demo.sql'
    target.write_text(sql,encoding='utf8')
    print(target)

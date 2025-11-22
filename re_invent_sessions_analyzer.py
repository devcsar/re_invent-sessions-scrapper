# ===============================================================
# 🦆 AWS re:Invent 2025 Sessions Explorer (versión DuckDB)
# ===============================================================
# Este notebook usa DuckDB para analizar el JSON completo de
# sesiones, horarios, speakers y atributos del catálogo oficial.
# ===============================================================

import duckdb
import pandas as pd
from pathlib import Path

# --- CARGA DEL JSON EN DUCKDB ---
json_path = Path("aws_reinvent_2025_all_sessions.json")

if not json_path.exists():
    raise FileNotFoundError("⚠️ No se encontró aws_reinvent_2025_all_sessions.json")

# Conexión en memoria
con = duckdb.connect(database=":memory:")
print("✅ Conexión establecida con DuckDB")

# Cargamos como vista cruda
con.execute(f"""
CREATE OR REPLACE VIEW raw_json AS
SELECT * FROM read_json_objects('{json_path.as_posix()}');
""")

print("📄 Vista 'raw_json' creada (JSON cargado correctamente)")

# ===============================================================
# 🧱 SESIONES PRINCIPALES
# ===============================================================
con.execute("""
CREATE OR REPLACE TABLE sessions AS
SELECT
    json_extract_string(json, '$.sessionID') AS sessionID,
    json_extract_string(json, '$.code') AS code,
    json_extract_string(json, '$.title') AS title,
    json_extract_string(json, '$.type') AS type,
    json_extract_string(json, '$.language') AS language,
    try_cast(json_extract(json, '$.length') AS DOUBLE) AS length,
    json_extract_string(json, '$.status') AS status,
    json_extract_string(json, '$.eventName') AS eventName,
    try_cast(json_extract(json, '$.published') AS DOUBLE) AS published,
    json_extract_string(json, '$.modified') AS modified,
    json_extract_string(json, '$.useWaitingList') AS useWaitingList,
    json_extract_string(json, '$.waitlistLimit') AS waitlistLimit,
    json_extract_string(json, '$.codeParts.alpha0') AS alpha0,
    json_extract_string(json, '$.codeParts.numeric1') AS numeric1,
    json_extract_string(json, '$.codeParts.alpha2') AS alpha2,
    json_extract_string(json, '$.codeParts.combined0') AS combined0
FROM raw_json;
""")

print(f"✅ Tabla 'sessions' creada con {con.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]} filas")
display(con.execute("SELECT * FROM sessions LIMIT 3").df())

# ===============================================================
# 🕒 HORARIOS (times[])
# ===============================================================
con.execute(f"""
CREATE OR REPLACE TABLE times AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(r.json, '$.code') AS code,
    json_extract_string(r.json, '$.title') AS title,
    json_extract_string(t.value, '$.date')::DATE AS date,
    json_extract_string(t.value, '$.startTimeFormatted') AS startTime,
    json_extract_string(t.value, '$.endTimeFormatted') AS endTime,
    json_extract_string(t.value, '$.room') AS room,
    try_cast(json_extract_string(t.value, '$.capacity') AS INTEGER) AS capacity,
    try_cast(json_extract_string(t.value, '$.seatsRemaining') AS INTEGER) AS seatsRemaining,
    try_cast(json_extract_string(t.value, '$.waitlistRemaining') AS INTEGER) AS waitlistRemaining,
    try_cast(json_extract_string(t.value, '$.webinarRequiresEnrollment') AS BOOLEAN) AS webinarRequiresEnrollment,
    try_cast(json_extract_string(t.value, '$.replayable') AS BOOLEAN) AS replayable
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.times')) AS t;
""")

print(f"✅ Tabla 'times' creada con {con.execute('SELECT COUNT(*) FROM times').fetchone()[0]} filas")
display(con.execute("SELECT * FROM times LIMIT 5").df())

# ===============================================================
# 👥 PARTICIPANTES (participants[])
# ===============================================================
con.execute(f"""
CREATE OR REPLACE TABLE participants AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(r.json, '$.code') AS code,
    json_extract_string(r.json, '$.title') AS title,
    json_extract_string(p.value, '$.fullName') AS fullName,
    json_extract_string(p.value, '$.companyName') AS companyName,
    json_extract_string(p.value, '$.jobTitle') AS jobTitle,
    json_extract_string(p.value, '$.roles') AS roles
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.participants')) AS p;
""")

print(f"✅ Tabla 'participants' creada con {con.execute('SELECT COUNT(*) FROM participants').fetchone()[0]} filas")
display(con.execute("SELECT * FROM participants LIMIT 5").df())

# ===============================================================
# 🔖 ATRIBUTOS (attributevalues[])
# ===============================================================
con.execute(f"""
CREATE OR REPLACE TABLE attributes AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(r.json, '$.code') AS code,
    json_extract_string(r.json, '$.title') AS title,
    json_extract_string(a.value, '$.attribute') AS attribute,
    json_extract_string(a.value, '$.value') AS value
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.attributevalues')) AS a;
""")

print(f"✅ Tabla 'attributes' creada con {con.execute('SELECT COUNT(*) FROM attributes').fetchone()[0]} filas")
display(con.execute("SELECT * FROM attributes LIMIT 5").df())

# ===============================================================
# 🎯 CONSULTAS DE INTERÉS
# ===============================================================

# 🔹 Buscar una sesión por código
def buscar_sesion(code):
    query = f"""
    SELECT s.code, s.title, s.type, s.language, s.status,
           t.date, t.startTime, t.room,
           COALESCE(t.seatsRemaining, 0) AS seats,
           t.capacity,
           (COALESCE(t.seatsRemaining,0) > 0) AS disponible
    FROM sessions s
    LEFT JOIN times t USING (sessionID)
    WHERE LOWER(s.code) = LOWER('{code}')
    LIMIT 5;
    """
    df = con.execute(query).df()
    if df.empty:
        print(f"⚠️ No se encontró la sesión {code}")
    else:
        display(df)
        if df.iloc[0]["disponible"]:
            print("✅ Hay asientos disponibles para esta sesión.")
        else:
            print("🚫 No hay asientos disponibles o requiere lista de espera.")

# Ejemplo: buscar_sesion("DVT222-S")

# 🔹 Top 10 temas
display(con.execute("""
SELECT value AS Topic, COUNT(*) AS Total
FROM attributes
WHERE attribute = 'Topic'
GROUP BY value
ORDER BY Total DESC
LIMIT 10;
""").df())

# 🔹 Distribución por tipo
display(con.execute("""
SELECT type, COUNT(*) AS sesiones
FROM sessions
GROUP BY type
ORDER BY sesiones DESC;
""").df())

# 🔹 Idiomas disponibles
display(con.execute("""
SELECT language, COUNT(*) AS sesiones
FROM sessions
GROUP BY language
ORDER BY sesiones DESC;
""").df())

# 🔹 Niveles técnicos
display(con.execute("""
SELECT value AS Level, COUNT(*) AS Total
FROM attributes
WHERE attribute = 'Level'
GROUP BY value
ORDER BY Total DESC;
""").df())

# ===============================================================
# 💾 EXPORTAR TABLAS A CSV
# ===============================================================
con.execute("COPY sessions TO 'sessions.csv' (HEADER, DELIMITER ',');")
con.execute("COPY times TO 'times.csv' (HEADER, DELIMITER ',');")
con.execute("COPY attributes TO 'attributes.csv' (HEADER, DELIMITER ',');")
con.execute("COPY participants TO 'participants.csv' (HEADER, DELIMITER ',');")

print("💾 CSVs exportados: sessions.csv, times.csv, attributes.csv, participants.csv")

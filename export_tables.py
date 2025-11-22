# ===============================================================
# 🦆 AWS re:Invent 2025 Sessions Explorer → DuckDB → Supabase
# ===============================================================

import duckdb
import pandas as pd
from pathlib import Path
import subprocess
import os

# Ruta del JSON
json_path = Path("request_sessions/aws_reinvent_2025_all_sessions_20251110_2028.json")
if not json_path.exists():
    raise FileNotFoundError("⚠️ No se encontró " + str(json_path))

# Conexión DuckDB en memoria
con = duckdb.connect(database=":memory:")
print("✅ Conectado a DuckDB")

# Cargar JSON
con.execute(f"""
CREATE OR REPLACE VIEW raw_json AS
SELECT * FROM read_json_objects('{json_path.as_posix()}');
""")

# Crear tabla sessions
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

# Crear tabla times
con.execute(f"""
CREATE OR REPLACE TABLE times AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(t.value, '$.date') AS date,
    CAST(strptime(json_extract_string(t.value, '$.startTimeFormatted'), '%I:%M %p') AS TIME) AS start_time,
    CAST(strptime(json_extract_string(t.value, '$.endTimeFormatted'), '%I:%M %p') AS TIME) AS end_time,
    json_extract_string(t.value, '$.room') AS room,
    try_cast(json_extract_string(t.value, '$.capacity') AS INTEGER) AS capacity,
    try_cast(json_extract_string(t.value, '$.seatsRemaining') AS INTEGER) AS seatsRemaining,
    try_cast(json_extract_string(t.value, '$.waitlistRemaining') AS INTEGER) AS waitlistRemaining
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.times')) AS t;
""")

# Crear tabla participants
con.execute(f"""
CREATE OR REPLACE TABLE participants AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(p.value, '$.fullName') AS speaker,
    json_extract_string(p.value, '$.companyName') AS companyName,
    json_extract_string(p.value, '$.jobTitle') AS jobTitle
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.participants')) AS p;
""")

# Crear tabla attributes
con.execute(f"""
CREATE OR REPLACE TABLE attributes AS
SELECT
    json_extract_string(r.json, '$.sessionID') AS sessionID,
    json_extract_string(a.value, '$.attribute') AS attribute,
    json_extract_string(a.value, '$.value') AS value
FROM read_json_objects('{json_path.as_posix()}') AS r,
     json_each(json_extract(r.json, '$.attributevalues')) AS a;
""")

# Vista sesión final con estado
con.execute(f"""
CREATE OR REPLACE VIEW session_status AS
SELECT
    s.sessionID,
    s.code,
    s.title,
    s.type,
    s.language,
    s.eventName,
    s.status,
    s.length AS duration_min,
    t.date,
    t.room,
    t.capacity,
    t.seatsRemaining,
    t.waitlistRemaining,
    p.speaker,
    p.companyName,
    p.jobTitle,
    json_extract_string(r.json, '$.abstract') AS abstract,
    CASE
        WHEN EXISTS (
            SELECT 1 FROM attributes a2
            WHERE a2.sessionID = s.sessionID
              AND a2.value ILIKE '%Walk up only%'
        ) THEN 'WALK-UP ONLY'
        WHEN try_cast(t.seatsRemaining AS INTEGER) = 0 THEN 'FULL'
        WHEN try_cast(t.seatsRemaining AS INTEGER) > 0 THEN 'AVAILABLE'
        ELSE 'UNKNOWN'
    END AS status_flag,
    (extract(epoch from end_time) - extract(epoch from start_time)) / 60.0 AS duration_calc_min
FROM read_json_objects('{json_path.as_posix()}') AS r
LEFT JOIN sessions s ON json_extract_string(r.json, '$.sessionID') = s.sessionID
LEFT JOIN times t ON s.sessionID = t.sessionID
LEFT JOIN participants p ON s.sessionID = p.sessionID
WHERE s.sessionID IS NOT NULL;
""")

# Exportar CSVs
con.execute("COPY sessions TO 'tables/sessions.csv' (HEADER, DELIMITER ',');")
con.execute("COPY times TO 'tables/times.csv' (HEADER, DELIMITER ',');")
con.execute("COPY participants TO 'tables/participants.csv' (HEADER, DELIMITER ',');")
con.execute("COPY attributes TO 'tables/attributes.csv' (HEADER, DELIMITER ',');")
con.execute("COPY (SELECT * FROM session_status) TO 'tables/session_status.csv' (HEADER, DELIMITER ',');")
print("📁 CSVs generados: sessions.csv, times.csv, participants.csv, attributes.csv, session_status.csv")


import requests
import json
import pandas as pd
import math
import time
from pathlib import Path
from datetime import datetime

# === CONFIGURACIÓN BASE ===
URL = "https://catalog.awsevents.com/api/search"
PAGE_SIZE = 50
TOTAL_ITEMS = 2511
TOTAL_PAGES = math.ceil(TOTAL_ITEMS / PAGE_SIZE)

# === HEADERS ACTUALIZADOS ===
HEADERS = {
    "accept": "*/*",
    "accept-language": "es-419,es;q=0.9,es-ES;q=0.8,en;q=0.7,en-GB;q=0.6,en-US;q=0.5,ja;q=0.4,es-MX;q=0.3",
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "origin": "https://registration.awsevents.com",
    "referer": "https://registration.awsevents.com/",
    "rfapiprofileid": "3RLnuUk7l89cKK2yD9L4v4RTlGwEyJLx",
    "rfauthtoken": "98eb55099b904846aec7f26122cd52a0",
    "rfwidgetid": "QNo5ySw8IarY51RBuM1VMy8dhCq2uudd",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0"
}

# === COOKIES ACTUALIZADAS ===
COOKIES = {
    "at_check": "true",
    "AMCVS_7742037254C95E840A4C98A6%40AdobeOrg": "1",
    "s_cc": "true",
    "_mkto_trk": "id:112-TZM-766&token:_mch-awsevents.com-1761070661399-69089",
    "rfjwt": "98eb55099b904846aec7f26122cd52a0",
    "awsccc": "eyJlIjoxLCJwIjoxLCJmIjoxLCJhIjoxLCJpIjoiZWI5NTk2NWUtZDlmMC00NDRhLTg4ZjUtODdkYzQwMDUwOWI3IiwidiI6IjEifQ==",
    "mbox": "PC#176a430433134634a3e18554f7c1b6a2.34_0#1826045949|session#df34d63fc4374e0fb654520c8ebe5eae#1762803009",
    "s_eVar60": "direct",
    "AMCV_7742037254C95E840A4C98A6%40AdobeOrg": "1585540135|MCIDTS|20403|MCMID|37692384015350978393059867180304106822|MCAAMLH-1763432030|7|MCAAMB-1763432030|6G1ynYcLPuiQxYZrsz_pkqfLG9yMXBpb2zX5dvJdYQJzPXImdj0y|MCOPTOUT-1762834430s|NONE|MCAID|NONE|MCSYNCSOP|411-20407|vVersion|4.4.0",
    "awsd2c-token-c": "eyJraWQiOiJhYmRlNzRlNi03ZWEzLTQ2N2EtOTg1Ny0yNGI0YWNjM2IzN2QiLCJhbGciOiJFUzI1NiJ9.eyJ2aWQiOiIzMGNjYjFjMC1kOWRiLWE0MmUtNjE2Mi03NjIyOTQ5Nzc2ZjYiLCJpc3MiOiJzX3AiLCJleHAiOjE3NjI4Mjc4MzB9.MEQCICGgAQkRktjq20c7H3aKqQOGiQeVpA1RpLQRtthhMytSAiB07orKNhzhgY_7ey1slkdU4_ddP1IE4hE5AfCm6L_1KA",
    "aws-token-a-c": "eyJraWQiOiJjMzIxODA0Ny0xNjJmLTQwMDEtOTVkYy1mZDk5NmJkYjQ1Y2IiLCJhbGciOiJFUzI1NiJ9.eyJpc3MiOiJzX3AiLCJleHAiOjE3NjI4Mjc4MzAsImFpZCI6IjA0Y2NiMWMwLWQ5ZGItZTQyYy1iZmNjLTg3ZWQzZmMyZWVhMSJ9.MEYCIQCPq9-_V-UlwqQhqbykmlWHiVR8i8PFLgR7eR9AtVyPJAIhAKamrFUSPOh4hKHlzhC_psfQm8iovGDMs5ic5y4nt_kg",
    "1586783053443001TvYm": "1761070908248001nJgm-1762827254376001HQRQ",
    "s_sq": "[[B]]",
    "JSESSIONID": "C0A7CD77E25D52D17B023334ED3B54E7"
}

# === SESIÓN REQUESTS ===
session = requests.Session()
session.headers.update(HEADERS)
session.cookies.update(COOKIES)

# === DESCARGA TODAS LAS SESIONES ===
all_items = []

for page in range(TOTAL_PAGES):
    offset = page * PAGE_SIZE
    data = {
        "search": "",
        "type": "session",
        "browserTimezone": "America/Mexico_City",
        "catalogDisplay": "list",
        "from": offset
    }

    print(f"🔄 Descargando bloque {page + 1}/{TOTAL_PAGES} (from={offset})...")
    resp = session.post(URL, data=data)

    if resp.status_code != 200:
        print(f"❌ Error {resp.status_code} en bloque {page + 1}")
        break

    try:
        j = resp.json()
        if "sectionList" in j and j.get("sectionList"):
            items = j["sectionList"][0].get("items", [])
        else:
            items = j.get("items", [])
        if not items:
            print(f"⚠️ Bloque vacío (from={offset})")
            break
        all_items.extend(items)
        print(f"📦 {len(items)} registros añadidos (total acumulado: {len(all_items)})")
    except Exception as e:
        print(f"⚠️ Error al parsear JSON (bloque {page + 1}): {e}")
        break

    time.sleep(0.3)

print(f"\n✅ Total final descargado: {len(all_items)} sesiones")

# === TIMESTAMP PARA NOMBRES ===
timestamp = datetime.now().strftime("%Y%m%d_%H%M")

# === GUARDAR JSON ===
json_path = Path(f"request_sessions/aws_reinvent_2025_all_sessions_{timestamp}.json")
json_path.write_text(json.dumps(all_items, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"💾 Guardado {json_path.name}")

# # === GUARDAR CSV ===
# df = pd.json_normalize(all_items, max_level=2)
# csv_path = Path(f"request_sessions/aws_reinvent_2025_all_sessions_{timestamp}.csv")
# df.to_csv(csv_path, index=False, encoding="utf-8-sig")
# print(f"📊 CSV guardado con {df.shape[0]} filas y {df.shape[1]} columnas → {csv_path.name}")

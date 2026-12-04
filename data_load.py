import requests
import pandas as pd
import time
import os
from dotenv import load_dotenv

load_dotenv()  # Carga las variables del archivo .env local
API_KEY = os.getenv("EIA_API_KEY")

if not API_KEY:
    raise ValueError("Falta EIA_API_KEY. Créala en un archivo .env local.")

BASE_URL = "https://api.eia.gov/v2/electricity/rto/region-data/data/?frequency=hourly&data[0]=value&facets[respondent][]=IPCO&start=2022-01-01T00&end=2026-10-31T00&sort[0][column]=period&sort[0][direction]=desc&offset=0&length=5000"

all_rows = []
offset = 0
length = 5000

while True:
    params = {
        "api_key": API_KEY,
        "frequency": "hourly",
        "data[0]": "value",
        "facets[respondent][]": "IPCO",
        "start": "2022-01-01T00",
        "end": "2026-10-31T23",
        "sort[0][column]": "period",
        "sort[0][direction]": "asc",
        "offset": offset,
        "length": length
    }
    
    resp = requests.get(BASE_URL, params=params).json()
    rows = resp.get("response", {}).get("data", [])
    
    if not rows:
        break
        
    all_rows.extend(rows)
    print(f"Descargadas {len(all_rows)} filas...")
    
    if len(rows) < length:
        break
        
    offset += length
    time.sleep(0.2)  # Pausa breve para no saturar la API

# Convertir a DataFrame y pivotar (1 fila por hora)
df_raw = pd.DataFrame(all_rows)
df_raw["value"] = pd.to_numeric(df_raw["value"], errors="coerce")

df_hourly = df_raw.pivot_table(
    index="period",
    columns="type-name",  # o "type" (D, DF, NG, TI)
    values="value",
    aggfunc="first"
).reset_index()

df_hourly["period"] = pd.to_datetime(df_hourly["period"])
df_hourly = df_hourly.sort_values("period").reset_index(drop=True)

# Guardar en CSV local para trabajar rápido sin volver a llamar a la API
df_hourly.to_csv("ipco_hourly_2022_2026.csv", index=False)
print("Listo. Shape final:", df_hourly.shape)
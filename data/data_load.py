import requests
import pandas as pd
import time
import os
import numpy as np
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

# Feature engineering
df_hourly["hour"] = df_hourly["period"].dt.hour
df_hourly["dayofweek"] = df_hourly["period"].dt.dayofweek          # 0=Monday, 6=Sunday
df_hourly["is_weekend"] = (df_hourly["dayofweek"] >= 5).astype(int)
df_hourly["month"] = df_hourly["period"].dt.month
df_hourly["dayofyear"] = df_hourly["period"].dt.dayofyear

df_hourly["hour_sin"] = np.sin(2 * np.pi * df_hourly["hour"] / 24.0)
df_hourly["hour_cos"] = np.cos(2 * np.pi * df_hourly["hour"] / 24.0)
df_hourly["doy_sin"] = np.sin(2 * np.pi * df_hourly["dayofyear"] / 365.25)
df_hourly["doy_cos"] = np.cos(2 * np.pi * df_hourly["dayofyear"] / 365.25)

for lag in [48, 72, 96, 120, 144, 168, 336]:
    df_hourly[f"demand_lag_{lag}h"] = df_hourly["Demand"].shift(lag)
        
for lag in [48, 168]:
    df_hourly[f"netgen_lag_{lag}h"] = df_hourly["Net generation"].shift(lag)
    df_hourly[f"interchange_lag_{lag}h"] = df_hourly["Total interchange"].shift(lag)
        
shifted_demand = df_hourly["Demand"].shift(48)
df_hourly["demand_roll24_mean"] = shifted_demand.rolling(24).mean()
df_hourly["demand_roll24_max"]  = shifted_demand.rolling(24).max()
df_hourly["demand_roll24_min"]  = shifted_demand.rolling(24).min()
df_hourly["demand_roll168_mean"] = shifted_demand.rolling(168).mean()
df_hourly["demand_roll168_std"]  = shifted_demand.rolling(168).std()
    
df_hourly["demand_diff_48h_vs_168h"] = df_hourly["demand_lag_48h"] - df_hourly["demand_lag_168h"]


# Guardar en CSV local para trabajar rápido sin volver a llamar a la API
df_hourly.to_csv("data/ipco_hourly_2022_2026.csv", index=False)
print("Listo. Shape final:", df_hourly.shape)
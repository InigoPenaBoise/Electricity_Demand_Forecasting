# Electricity Demand Forecasting

We forecast the hourly electricity demand of Idaho Power (IPCO) one day ahead and compare our forecast with IPCO's own day-ahead forecast. The data is hourly, in MW, from the EIA (U.S. Energy Information Administration), from January 2022 to October 2026.

## Project structure

```
data/
  data_load.py                 downloads the data from the EIA API and builds the features
  ipco_hourly_2022_2026.csv    the dataset (already included, so you don't need to download it)
  eda.ipynb                    exploratory data analysis
src/
  model_comparison.ipynb       models, comparison with IPCO's forecast, slices and conclusion
requirements.txt               Python packages (we used Python 3.14)
```

## How to reproduce the results

### 1. Install the packages

From the project folder:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Get the data (optional)

The CSV is already in `data/`, so you can skip this step. To download it again you need a free EIA API key (https://www.eia.gov/opendata/). Put it in a `.env` file in the project folder:

```
EIA_API_KEY=your_key_here
```

Then run the script **from the project folder** (it saves the CSV with a path relative to it):

```bash
python data/data_load.py
```

The EIA sometimes revises old values, so a new download can give slightly different numbers from ours.

### 3. Run the notebooks

You can open them in Jupyter or VS Code and use "Run all", or run them from the terminal:

```bash
jupyter nbconvert --to notebook --execute --inplace data/eda.ipynb
jupyter nbconvert --to notebook --execute --inplace src/model_comparison.ipynb
```

Each notebook reads the CSV with a path relative to its own folder, so do not move them. `model_comparison.ipynb` takes about a minute, most of it for the linear quantile regression. The models use a fixed `random_state`, so you should get the same numbers.

## Main results

All results are on the **holdout (July 2025 to October 2026)**, which was not used for training or for choosing the model. The models predict the 0.65 quantile because falling short is the more expensive error. The main metric is the pinball loss (lower is better).

| | IPCO forecast | Our model (Gradient Boosting) |
|---|---|---|
| Pinball loss (0.65) | 60.2 | 59.0 |
| Hours where the forecast is too low | 54 % | 45 % |
| Missing energy per month | 50,716 MWh | 36,495 MWh |
| Extra energy per month | 31,416 MWh | 55,187 MWh |
| Pinball in summer (Jun-Sep) | 52.6 | 72.6 |
| Pinball in top 5 % load hours | 57.6 | 108.5 |

Our model is slightly better overall, but it wins in only 8 of 16 months and the bootstrap interval for the improvement (-8.8 to +12.2) includes 0. It is also much worse in the summer peaks. So we do not recommend replacing IPCO's forecast. The full explanation is in sections 10 to 15 of `src/model_comparison.ipynb`.

Where to find each result:

- EDA numbers (average load, peak, scarcity spikes, under-forecast share): "Key insights" at the end of `data/eda.ipynb`.
- Validation table of the three models: section 9 of `src/model_comparison.ipynb`.
- Holdout comparison, energy, slices, months and bootstrap: sections 10 to 13.

"""Generates the Egypt retail sales dataset used by app.py.
Run once:  python generate_data.py   ->  data/egypt_retail_sales.csv
(Synthetic data, seeded so results are reproducible.)"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
branches = {"Cairo": 1.35, "Alexandria": 1.05, "Giza": 1.00, "Mansoura": 0.70, "Tanta": 0.60}
categories = {  # base price EGP, cost ratio
    "Electronics": (9000, 0.78), "Home Appliances": (6500, 0.74),
    "Fashion": (1800, 0.58), "Beauty": (900, 0.52)}
channels = {"In-Store": 0.50, "Online": 0.32, "Mobile App": 0.18}

dates = pd.date_range("2024-01-01", "2026-03-31", freq="D")
rows = []
for d in dates:
    season = 1 + 0.25 * np.sin((d.month - 3) / 12 * 2 * np.pi)           # seasonality
    if d.month in (11, 12): season += 0.25                                # Black Friday / holidays
    if d.month == 3 and d.year >= 2025: season += 0.10                    # Ramadan-season lift
    growth = 1 + 0.0004 * (d - dates[0]).days                             # steady growth
    for b, bw in branches.items():
        for c, (price, cost) in categories.items():
            for ch, cw in channels.items():
                if rng.random() < 0.35:
                    continue
                orders = rng.poisson(1.6 * bw * cw * 3 * season * growth)
                if orders == 0:
                    continue
                w = 1.0
                if b == "Giza" and c == "Electronics" and d >= pd.Timestamp("2026-01-01"):
                    w = 0.62                                              # planted problem for the insight engine
                if ch == "Online":
                    w *= 1.0 + 0.0003 * (d - dates[0]).days               # online keeps growing
                units = max(1, int(orders * w))
                unit_price = price * rng.normal(1.0, 0.06)
                revenue = units * unit_price
                profit = revenue * (1 - cost * rng.normal(1.0, 0.03))
                mkt = revenue * rng.uniform(0.02, 0.09) * (1.3 if ch != "In-Store" else 0.7)
                sat = np.clip(rng.normal(4.25 - (0.45 if (b == "Giza" and d >= pd.Timestamp("2026-01-01")) else 0), 0.45), 1, 5)
                rows.append((d.date(), b, c, ch, units, round(revenue, 2), round(profit, 2), round(mkt, 2), round(sat, 2)))

df = pd.DataFrame(rows, columns=["Date", "Branch", "Category", "Channel", "Units",
                                 "Revenue_EGP", "Profit_EGP", "Marketing_Spend_EGP", "Satisfaction"])
out = Path(__file__).parent / "data" / "egypt_retail_sales.csv"
out.parent.mkdir(exist_ok=True)
df.to_csv(out, index=False)
print(f"{len(df):,} rows -> {out}  ({out.stat().st_size/1e6:.2f} MB)")

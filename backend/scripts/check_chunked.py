# scripts/check_chunked.py

import pandas as pd

df = pd.read_parquet(
    "./data/processed/chunked_judgments.parquet"
)

print("ROWS:", len(df))

print("YEAR RANGE:")
print(df["year"].min())
print(df["year"].max())

print("\nLATEST YEARS:")
print(df["year"].value_counts().sort_index().tail(20))
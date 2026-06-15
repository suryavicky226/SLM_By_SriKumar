import pandas as pd

df = pd.read_parquet("./data/raw/raw_judgments.parquet")

print("ROWS:", len(df))

print("\nCOLUMNS:")
print(df.columns.tolist())

print("\nYEAR RANGE:")
print(df["year"].min())
print(df["year"].max())

print("\nLATEST YEARS:")
print(df["year"].value_counts().sort_index().tail(20))
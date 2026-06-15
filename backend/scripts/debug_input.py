import pandas as pd

PATH = "./data/processed/processed_judgments.parquet"

df = pd.read_parquet(PATH)

print("\n✅ SHAPE:")
print(df.shape)

print("\n✅ COLUMNS:")
print(df.columns.tolist())

print("\n✅ SAMPLE:")
print(df.head())
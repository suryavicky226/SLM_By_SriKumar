# scripts/check_years.py

import pickle
from collections import Counter

with open(
    "./data/processed/legal_metadata.pkl",
    "rb"
) as f:
    data = pickle.load(f)

years = Counter()

for doc in data:
    years[doc["year"]] += 1

print("MIN YEAR:", min(years))
print("MAX YEAR:", max(years))

print("\nLATEST YEARS:")

for year in sorted(years.keys(), reverse=True)[:20]:
    print(year, years[year])
query = "Basic Structure Doctrine"

emb = model.encode(
    [query],
    normalize_embeddings=True
)

D, I = index.search(
    emb.astype("float32"),
    5
)

for idx in I[0]:
    doc = metadata[idx]

    print("\n" + "="*80)
    print("TITLE:", doc["title"])
    print("YEAR:", doc["year"])
    print("SUMMARY:", doc["summary"][:500])
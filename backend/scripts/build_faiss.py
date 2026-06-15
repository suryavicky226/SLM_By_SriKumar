import pickle
import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# -----------------------------
# PATHS
# -----------------------------
INPUT_PARQUET = "./data/curated/summarized_judgments.parquet"
OUTPUT_INDEX = "./data/curated/legal_cases_faiss.index"
OUTPUT_METADATA = "./data/curated/legal_cases_metadata.pkl"

# -----------------------------
# MODEL (IMPORTANT: LOCK THIS)
# -----------------------------
EMBED_MODEL = "BAAI/bge-base-en-v1.5"   # 🔥 FIXED (important)
BATCH_SIZE = 32


def main():

    print("📚 Loading chunked judgments...")
    df = pd.read_parquet(INPUT_PARQUET)

    print(f"✅ Loaded {len(df)} chunks")

    texts = df["summary"].fillna("").astype(str).tolist()

    print("🧠 Loading embedding model...")
    model = SentenceTransformer(EMBED_MODEL, device="cpu")

    # 🔥 FIX: get dimension directly from model
    dimension = model.get_sentence_embedding_dimension()

    print(f"📐 Embedding dimension: {dimension}")

    index = faiss.IndexFlatIP(dimension)

    print("🏗️ Generating embeddings...")

    for i in tqdm(range(0, len(texts), BATCH_SIZE)):

        batch = texts[i:i + BATCH_SIZE]

        embeddings = model.encode(
            batch,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        embeddings = np.array(embeddings, dtype=np.float32)

        index.add(embeddings)

    print(f"✅ Added {index.ntotal} vectors")

    print("💾 Saving FAISS index...")
    faiss.write_index(index, OUTPUT_INDEX)

    print("💾 Saving metadata...")

    metadata = df.to_dict(orient="records")

    with open(OUTPUT_METADATA, "wb") as f:
        pickle.dump(metadata, f)

    print("🎉 DONE — Production FAISS ready!")

    print(f"📁 Index: {OUTPUT_INDEX}")
    print(f"📁 Metadata: {OUTPUT_METADATA}")


if __name__ == "__main__":
    main()
import os
import uuid
import pandas as pd
from tqdm import tqdm


# -----------------------------
# PATHS
# -----------------------------
INPUT_FILE = "./data/processed/processed_judgments.parquet"

OUTPUT_FILE = "./data/processed/chunked_judgments.parquet"


# -----------------------------
# CHUNK SETTINGS
# -----------------------------
CHUNK_SIZE = 700
OVERLAP = 80


def chunk_text(text, chunk_size=700, overlap=80):

    words = text.split()

    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk_words = words[start:end]

        chunk = " ".join(chunk_words)

        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


def main():

    print("📚 Loading processed judgments...")

    df = pd.read_parquet(INPUT_FILE)

    print(f"✅ Loaded {len(df)} judgments")

    all_chunks = []

    print("✂️ Creating chunks...")

    for _, row in tqdm(df.iterrows(), total=len(df)):

        text = str(row.get("clean_text", "")).strip()

        if not text:
            continue

        chunks = chunk_text(
            text,
            CHUNK_SIZE,
            OVERLAP
        )

        for idx, chunk in enumerate(chunks):

            all_chunks.append({

                "chunk_id": str(uuid.uuid4()),

                "case_id": row.get("case_id"),

                "title": row.get("title"),

                "year": row.get("year"),

                "chunk_index": idx,

                "chunk_text": chunk

            })

    chunked_df = pd.DataFrame(all_chunks)

    print(
        f"✅ Total chunks created: "
        f"{len(chunked_df)}"
    )

    print("💾 Saving parquet...")

    os.makedirs(
        os.path.dirname(OUTPUT_FILE),
        exist_ok=True
    )

    chunked_df.to_parquet(
        OUTPUT_FILE,
        index=False
    )

    print("🎉 DONE!")

    print(f"📁 Saved: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
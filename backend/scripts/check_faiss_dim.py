from app.retrieval.faiss_retriever import FAISSRetriever

retriever = FAISSRetriever(
    index_path="./data/curated/legal_cases_faiss.index",
    metadata_path="./data/curated/legal_cases_metadata.pkl"
)

print("FAISS DIMENSION:", retriever.index.d)
print("MODEL DIMENSION:", len(retriever.model.encode("test")))
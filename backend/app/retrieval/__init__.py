def __init__(self):

    self.faiss = FAISSRetriever(
        index_path="./data/curated/legal_cases_faiss.index",
        metadata_path="./data/curated/legal_cases_metadata.pkl"
    )

    self.bns = BNSRetriever()

    self.bm25 = BM25Retriever()

    self.bm25.build(self.faiss.metadata)
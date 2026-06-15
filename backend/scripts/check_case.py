import pickle

with open(
    "./data/processed/legal_metadata.pkl",
    "rb"
) as f:
    data = pickle.load(f)

keywords = [
    "Puttaswamy",
    "Navtej",
    "Olga Tellis",
    "T.M.A. Pai",
    "A.K. Gopalan"
]

for keyword in keywords:

    found = False

    for doc in data:

        title = str(
            doc.get("title", "")
        ).lower()

        if keyword.lower() in title:

            print(
                f"\nFOUND: {keyword}"
            )

            print(
                doc["year"],
                doc["title"]
            )

            found = True
            break

    if not found:
        print(
            f"\nNOT FOUND: {keyword}"
        )
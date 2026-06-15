import pickle

path = "./data/processed/legal_metadata.pkl"

with open(path, "rb") as f:
    data = pickle.load(f)

print("TYPE:", type(data))
print("LEN:", len(data))

print("\nFIRST RECORD:\n")
print(data[0])

print("\nFIELDS:\n")
print(data[0].keys())
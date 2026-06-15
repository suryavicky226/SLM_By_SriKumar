import os

pdf_count = 0

for root, dirs, files in os.walk("./data"):
    for file in files:
        if file.lower().endswith(".pdf"):
            pdf_count += 1

print("TOTAL PDFs:", pdf_count)
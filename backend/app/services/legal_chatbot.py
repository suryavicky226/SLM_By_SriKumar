import requests

from app.retrieval.hybrid_retriever import HybridRetriever


class LegalChatbot:

    def __init__(self):
        self.retriever = HybridRetriever()
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model = "llama3.2"
def ask(self, question):

```
print("\nSearching legal database...\n")

docs = self.retriever.retrieve(question)

if not docs:
    return "I could not find sufficient legal information."

context = "\n\n".join(
    [
        f"Case: {doc.get('title', 'Unknown Case')} ({doc.get('year', 'Unknown')})\n"
        f"{doc.get('text', '')[:1200]}"
        for doc in docs[:5]
    ]
)

print("\n" + "=" * 100)
print("QUESTION:", question)
print("=" * 100)

for i, doc in enumerate(docs[:5], start=1):
    print(f"\nRESULT {i}")
    print("TITLE:", doc.get("title"))
    print("YEAR:", doc.get("year"))
    print("SCORE:", doc.get("score"))
    print("TEXT:")
    print(doc.get("text", "")[:500])

print("\n" + "=" * 100)
print("FULL CONTEXT SENT TO LLM")
print("=" * 100)
print(context[:5000])
print("=" * 100)

prompt = f"""
```

You are a Legal Research Assistant.

STRICT RULES:

1. Use ONLY information present in the legal context.

2. Use ONLY the provided legal context.

3. If statute information is not present,
   but multiple case laws consistently show a legal principle,
   you may infer the legal rule from those cases.

4. If no relevant context exists, say:
   "I could not find sufficient legal information."

5. Never invent laws, sections, punishments, or facts.

6. If the legal context does not explicitly contain the answer,
   respond exactly:

   I could not find sufficient legal information.

7. Do not infer legal provisions from case outcomes.

8. Do not assume IPC sections.

9. Do not use external knowledge.

10. Cite the case names used.

11. Keep answers concise and professional.

LEGAL CONTEXT:
{context}

QUESTION:
{question}

Provide:

Answer:
Supporting Cases:
Reasoning:
"""

```
try:
    response = requests.post(
        self.ollama_url,
        json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9
            }
        },
        timeout=120
    )

    response.raise_for_status()
    result = response.json()

    return result.get(
        "response",
        "No response generated."
    )

except Exception as e:
    return (
        f"Error while generating answer:\n{str(e)}"
    )
```

from app.knowledge import (
    retrieve_legal_knowledge,
    format_legal_source
)

question = input("Enter legal question: ")

results = retrieve_legal_knowledge(
    question,
    top_k=5
)

if not results:
    print("No relevant legal evidence found.")

for i, result in enumerate(results, start=1):

    print(f"\nResult {i}")

    print(format_legal_source(result))

    print(
        "Hybrid Score:",
        round(result["hybrid_score"], 4)
    )

    print(
        "Retrieval Method:",
        result["retrieval_method"]
    )

    print("\nContent:")

    print(result["text"][:1000])

    print("-" * 60)
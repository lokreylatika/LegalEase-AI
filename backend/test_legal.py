from app.knowledge import (
    retrieve_legal_knowledge,
    format_legal_source
)

question = input("Enter a legal question: ")

results = retrieve_legal_knowledge(question)

if not results:

    print("No relevant legal evidence found.")

else:

    for i, result in enumerate(results, start=1):

        print(f"\nResult {i}")

        print(format_legal_source(result))

        print("\nContent:")
        print(result["text"])

        print("-" * 60)
from app.knowledge import (
    ingest_all_legal_documents,
    legal_knowledge_stats
)


def main():

    try:

        print("Starting legal knowledge ingestion...")

        ingest_all_legal_documents()

        stats = legal_knowledge_stats()

        print("\nKnowledge Base Statistics")

        for key, value in stats.items():
            print(f"{key}: {value}")

    except Exception as e:

        print("Ingestion failed:", e)


if __name__ == "__main__":

    main()
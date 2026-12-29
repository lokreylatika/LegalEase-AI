
import json
import hashlib
import chromadb
import pymupdf

from pathlib import Path
from functools import lru_cache
from datetime import date
from urllib.parse import urlparse

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from .config import DATA_DIR, env
from .retrieval import embeddings

from .hybrid_retrieval import (
    keyword_search,
    reciprocal_rank_fusion
)

# ==========================================
# 1. CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

LEGAL_SOURCE_DIR = BASE_DIR / "legal_sources"

SOURCE_METADATA = LEGAL_SOURCE_DIR / "sources.json"

LEGAL_DB_PATH = DATA_DIR / "legal_knowledge"

REGISTRY_PATH = DATA_DIR / "legal_registry.json"

COLLECTION_NAME = "indian_legal_sources"

EMBEDDING_MODEL = env(
    "EMBEDDING_MODEL",
    "sentence-transformers/all-MiniLM-L6-v2"
)

CHUNK_SIZE = 1000

CHUNK_OVERLAP = 150

TOP_K = 5

MAX_DISTANCE = 0.65


# ==========================================
# 2. INITIALIZE CHROMADB
# ==========================================

@lru_cache(maxsize=1)
def legal_collection():

    LEGAL_DB_PATH.mkdir(
        parents=True,
        exist_ok=True
    )

    client = chromadb.PersistentClient(
        path=str(LEGAL_DB_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "hnsw:space": "cosine"
        }
    )

    return collection


# ==========================================
# 3. LOAD SOURCE METADATA
# ==========================================

def load_sources():

    if not SOURCE_METADATA.exists():
        raise FileNotFoundError(
            "sources.json not found in legal_sources."
        )

    with open(
        SOURCE_METADATA,
        "r",
        encoding="utf-8"
    ) as file:

        sources = json.load(file)

    if not isinstance(sources, list):
        raise ValueError(
            "sources.json must contain a list."
        )

    return sources


# ==========================================
# 4. VALIDATE SOURCE INFORMATION
# ==========================================

def validate_source(source):

    required_fields = [
        "filename",
        "title",
        "jurisdiction",
        "source_url",
        "retrieved_date"
    ]

    for field in required_fields:

        if not source.get(field):
            raise ValueError(
                f"Missing source field: {field}"
            )

    parsed = urlparse(source["source_url"])

    host = parsed.hostname or ""

    if (
        parsed.scheme != "https"
        or not (
            host.endswith(".gov.in")
            or host.endswith(".nic.in")
        )
        or parsed.path in ("", "/")
        or parsed.username
        or parsed.password
    ):
        raise ValueError(
            "Use the actual official government "
            "document URL."
        )

    retrieved = date.fromisoformat(
        source["retrieved_date"]
    )

    if retrieved > date.today():
        raise ValueError(
            "Retrieval date cannot be in the future."
        )


# ==========================================
# 5. SOURCE REGISTRY
# ==========================================

def load_registry():

    if not REGISTRY_PATH.exists():

        return {
            "embedding_model": EMBEDDING_MODEL,
            "sources": {}
        }

    with open(
        REGISTRY_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        registry = json.load(file)

    if registry["embedding_model"] != EMBEDDING_MODEL:

        raise ValueError(
            "Embedding model changed. "
            "Rebuild the legal knowledge index."
        )

    return registry


def save_registry(registry):

    REGISTRY_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporary_path = REGISTRY_PATH.with_suffix(
        ".tmp"
    )

    with open(
        temporary_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(registry, file, indent=4)

    temporary_path.replace(REGISTRY_PATH)


# ==========================================
# 6. EXTRACT PDF TEXT WITH PAGE NUMBERS
# ==========================================

def extract_legal_pdf(pdf_path,start_page=1):

    pages = []

    skipped_pages = []

    with pymupdf.open(pdf_path) as document:

        if document.is_encrypted:

            raise ValueError(
                "Encrypted legal PDFs are unsupported."
            )

        for index, page in enumerate(document):
            if index + 1 < start_page:
                continue
            text = page.get_text(
                sort=True
            ).strip()

            if len(text) >= 30:

                pages.append({
                    "page": index + 1,
                    "text": text
                })

            else:
                skipped_pages.append(index + 1)

    if not pages:

        raise ValueError(
            "No readable text was found in the PDF."
        )

    if skipped_pages:

        print(
            "Pages skipped due to insufficient text:",
            skipped_pages
        )

    return pages, skipped_pages


# ==========================================
# 7. TEXT CHUNKING
# ==========================================

def create_legal_chunks(pages):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = []

    for page in pages:

        page_chunks = splitter.split_text(
            page["text"]
        )

        for chunk in page_chunks:

            if chunk.strip():

                chunks.append({
                    "text": chunk,
                    "page": page["page"]
                })

    return chunks


# ==========================================
# 8. INDEX AN INDIVIDUAL LEGAL DOCUMENT
# ==========================================

def ingest_legal_document(source):

    validate_source(source)

    pdf_path = (
        LEGAL_SOURCE_DIR / source["filename"]
    ).resolve()

    if not pdf_path.is_relative_to(
        LEGAL_SOURCE_DIR.resolve()
    ):

        raise ValueError(
            "PDF must be inside legal_sources."
        )

    if not pdf_path.is_file():

        raise FileNotFoundError(
            f"PDF not found: {pdf_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":

        raise ValueError(
            "Only PDF legal sources are supported."
        )

    print("\nProcessing:", source["title"])

    # Create a unique ID for this source

    source_id = hashlib.sha256(
        source["source_url"].encode()
    ).hexdigest()[:24]

    # Identify the exact PDF revision

    file_hash = hashlib.sha256(
        pdf_path.read_bytes()
    ).hexdigest()

    metadata_hash = hashlib.sha256(
        json.dumps(
            source,
            sort_keys=True
        ).encode()
    ).hexdigest()

    revision = hashlib.sha256(
        (file_hash + metadata_hash).encode()
    ).hexdigest()[:24]

    revision_id = f"{source_id}-{revision}"

    registry = load_registry()

    existing = registry["sources"].get(
        source_id
    )

    if (
        existing
        and existing["revision_id"] == revision_id
    ):

        print("Already indexed. Skipping.")

        return existing["chunks"]

    # Extract and chunk the PDF

    pages, skipped_pages = extract_legal_pdf(
    pdf_path,
    start_page=source.get("start_page", 1)
)

    chunks = create_legal_chunks(pages)

    if not chunks:

        raise ValueError(
            "No text chunks generated."
        )

    collection = legal_collection()

    batch_size = 32

    try:

        for start in range(
            0,
            len(chunks),
            batch_size
        ):

            batch = chunks[
                start:start + batch_size
            ]

            texts = [
                item["text"]
                for item in batch
            ]

            vectors = embeddings().encode(
                texts,
                normalize_embeddings=True
            ).tolist()

            ids = []

            metadata = []

            for i, item in enumerate(batch):

                ids.append(
                    f"{revision_id}-{start + i}"
                )

                metadata.append({

                    "source_id": source_id,

                    "revision_id": revision_id,

                    "filename": source["title"],

                    "document_name": source["filename"],

                    "title": source["title"],

                    "page": item["page"],

                    "location": (
                        f"PDF page {item['page']}"
                    ),

                    "jurisdiction": source[
                        "jurisdiction"
                    ],

                    "source_url": source[
                        "source_url"
                    ],

                    "retrieved_date": source[
                        "retrieved_date"
                    ],

                    "source_type": "indian_law",

                    "edition": source.get(
                        "edition",
                        "Not specified"
                    )
                })

            collection.upsert(
                ids=ids,
                embeddings=vectors,
                documents=texts,
                metadatas=metadata
            )

            print(
                f"Indexed "
                f"{min(start + len(batch), len(chunks))}"
                f"/{len(chunks)} chunks"
            )

        # Activate only the completed revision

        registry["sources"][source_id] = {

            "title": source["title"],

            "source_url": source["source_url"],

            "revision_id": revision_id,

            "chunks": len(chunks),

            "skipped_pages": skipped_pages
        }

        save_registry(registry)

    except Exception:

        # Remove an incomplete indexing attempt

        collection.delete(
            where={
                "revision_id": revision_id
            }
        )

        raise

    # Remove the old version after successful indexing

    if existing:

        try:

            collection.delete(
                where={
                    "revision_id":
                    existing["revision_id"]
                }
            )

        except Exception:

            print(
                "Old revision is inactive "
                "but could not be removed."
            )

    print("Indexed successfully:", source["title"])

    return len(chunks)


# ==========================================
# 9. INDEX ALL LEGAL DOCUMENTS
# ==========================================

def ingest_all_legal_documents():

    sources = load_sources()

    total_chunks = 0

    print("\nBuilding Indian Legal Knowledge Base")

    print("Legal sources:", len(sources))

    for source in sources:

        count = ingest_legal_document(source)

        total_chunks += count

    print("\nKnowledge base ready!")

    print("Total indexed chunks:", total_chunks)

    return total_chunks

def expand_legal_query(question):

    queries = [question]

    q = question.lower()

    if (
        "valid contract" in q
        or "requirements of a contract" in q
    ):

        queries.extend([
            "Section 10 what agreements are contracts",
            "Section 11 competency to contract",
            "Section 14 free consent",
            "Section 23 lawful consideration and object"
        ])

    return queries
# ==========================================
# 10. RETRIEVE RELEVANT LEGAL KNOWLEDGE
# ==========================================


def retrieve_legal_knowledge(question, top_k=5):

    if not question.strip() or top_k <= 0:
        return []

    registry = load_registry()
    sources = registry["sources"]

    if not sources:
        return []

    active_revisions = [
        item["revision_id"]
        for item in sources.values()
    ]

    # 1. Detect explicitly mentioned Acts

    question_lower = question.lower()

    matching_acts = [
        item["title"]
        for item in sources.values()
        if item["title"].lower().split(",")[0].strip()
        in question_lower
    ]

    where_filter = {
        "revision_id": {
            "$in": active_revisions
        }
    }

    if matching_acts:
        where_filter = {
            "$and": [
                where_filter,
                {
                    "title": {
                        "$in": matching_acts
                    }
                }
            ]
        }

    collection = legal_collection()

    # 2. Load active legal chunks for BM25

    corpus = collection.get(
        where=where_filter,
        include=[
            "documents",
            "metadatas"
        ]
    )

    documents = []

    for chunk_id, text, metadata in zip(
        corpus["ids"],
        corpus["documents"],
        corpus["metadatas"]
    ):
        documents.append({
            **metadata,
            "id": chunk_id,
            "text": text,
            "distance": None
        })

    if not documents:
        return []

    # 3. Expand the legal question

    queries = list(dict.fromkeys(
        expand_legal_query(question)
    ))

    selected = {}
    ranked_candidates = {}
    combined_scores = {}

    candidate_limit = min(
        max(10, top_k * 2),
        len(documents)
    )

    # 4. Retrieve evidence for each query

    for query in queries:

        # Semantic search using ChromaDB

        vector = embeddings().encode(
            [query],
            normalize_embeddings=True
        ).tolist()

        results = collection.query(
            query_embeddings=vector,
            n_results=candidate_limit,
            where=where_filter,
            include=[
                "documents",
                "metadatas",
                "distances"
            ]
        )

        semantic_results = []

        for chunk_id, text, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):

            distance = float(distance)

            if distance > MAX_DISTANCE:
                continue

            semantic_results.append({
                **metadata,
                "id": chunk_id,
                "text": text,
                "distance": distance
            })

        # 5. BM25 keyword search

        keyword_results = keyword_search(
            query,
            documents,
            top_k=candidate_limit
        )

        # Preserve semantic distance when available

        semantic_map = {
            doc["id"]: doc
            for doc in semantic_results
        }

        for doc in keyword_results:
            if doc["id"] in semantic_map:
                doc["distance"] = semantic_map[
                    doc["id"]
                ]["distance"]

        # 6. Combine semantic and keyword results

        hybrid_results = reciprocal_rank_fusion(
            semantic_results,
            keyword_results,
            top_k=candidate_limit
        )

        # 7. Rank evidence across expanded queries

        best_new_result = None

        for rank, result in enumerate(
            hybrid_results,
            start=1
        ):
            chunk_id = result["id"]

            combined_scores[chunk_id] = (
                combined_scores.get(chunk_id, 0)
                + 1 / (60 + rank)
            )

            previous = ranked_candidates.get(chunk_id)

            if previous is None:
                ranked_candidates[chunk_id] = result

            elif (
                previous.get("distance") is None
                and result.get("distance") is not None
            ):
                ranked_candidates[chunk_id] = result

            if (
                best_new_result is None
                and chunk_id not in selected
            ):
                best_new_result = chunk_id

        # Preserve evidence from different queries

        if best_new_result is not None:
            selected[best_new_result] = True

    # 8. Fill remaining result slots

    ranked_ids = sorted(
        combined_scores,
        key=combined_scores.get,
        reverse=True
    )

    for chunk_id in ranked_ids:

        if len(selected) >= top_k:
            break

        selected.setdefault(chunk_id, True)

    # 9. Return final legal evidence

    final_results = []

    for chunk_id in list(selected)[:top_k]:

        result = ranked_candidates[chunk_id].copy()

        result["hybrid_score"] = combined_scores[chunk_id]

        result["retrieval_method"] = "hybrid_rag"

        final_results.append(result)

    return final_results

# ==========================================
# 11. FORMAT LEGAL SOURCE CITATIONS
# ==========================================

def format_legal_source(result):

    return (
        f"{result['title']} | "
        f"PDF page {result['page']} | "
        f"Jurisdiction: {result['jurisdiction']} | "
        f"Retrieved: {result['retrieved_date']} | "
        f"Edition: {result['edition']} | "
        f"Source: {result['source_url']}"
    )


# ==========================================
# 12. KNOWLEDGE BASE STATISTICS
# ==========================================

def legal_knowledge_stats():

    registry = load_registry()

    sources = registry["sources"]

    return {

        "total_documents": len(sources),

        "total_chunks": sum(
            item["chunks"]
            for item in sources.values()
        ),

        "embedding_model": EMBEDDING_MODEL,

        "documents": [
            item["title"]
            for item in sources.values()
        ]
    }

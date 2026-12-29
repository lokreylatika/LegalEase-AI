import re
from collections import defaultdict
from rank_bm25 import BM25Okapi


def tokenize(text):
    return re.findall(r"\w+", text.lower())


def keyword_search(query, documents, top_k=10):
    if not documents:
        return []

    corpus = [
        tokenize(doc["text"])
        for doc in documents
    ]

    if not any(corpus):
        return []

    bm25 = BM25Okapi(corpus)
    scores = bm25.get_scores(tokenize(query))

    ranked_indices = sorted(
        range(len(documents)),
        key=lambda i: scores[i],
        reverse=True
    )

    results = []

    for i in ranked_indices[:top_k]:
        if scores[i] > 0:
            result = documents[i].copy()
            result["bm25_score"] = float(scores[i])
            results.append(result)

    return results


def reciprocal_rank_fusion(
    semantic_results,
    keyword_results,
    top_k=5,
    k=60
):
    scores = defaultdict(float)
    documents = {}

    for results in [semantic_results, keyword_results]:
        seen = set()

        for rank, doc in enumerate(results, start=1):
            doc_id = doc["id"]

            if doc_id in seen:
                continue

            seen.add(doc_id)

            scores[doc_id] += 1 / (k + rank)
            documents[doc_id] = doc

    ranked_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    final_results = []

    for doc_id in ranked_ids[:top_k]:
        result = documents[doc_id].copy()
        result["hybrid_score"] = scores[doc_id]
        final_results.append(result)

    return final_results


def hybrid_search(
    query,
    documents,
    semantic_results,
    top_k=5
):
    keyword_results = keyword_search(
        query,
        documents,
        top_k=10
    )

    return reciprocal_rank_fusion(
        semantic_results,
        keyword_results,
        top_k=top_k
    )
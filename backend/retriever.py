import os
import sys
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

ROOT = Path(__file__).resolve().parent.parent

VECTOR_PATH = ROOT / "backend" / "vector_store"
COLLECTION = os.getenv("QDRANT_COLLECTION", "ancient_knowledge_v3")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CANDIDATE_LIMIT = 50
DEFAULT_THRESHOLD = 0.20

VALID_CATEGORIES = {
    "architecture": "architecture",
    "astronomy": "astronomy",
    "ayurveda": "ayurveda",
    "governance": "governance",
    "metallurgy": "metallurgy",
    "vedic_math": "vedic_math",
    "vedic mathematics": "vedic_math",
    "vedic-math": "vedic_math",
}


HISTORICAL_QUERY_EXPANSIONS = {
    "drain": ["mohenjo-daro", "harappa", "harappan", "indus valley", "sanitation", "wastewater", "urban planning", "covered drains"],
    "drainage": ["mohenjo-daro", "harappa", "harappan", "indus valley", "sanitation", "wastewater", "covered drains"],
    "sewer": ["mohenjo-daro", "harappa", "indus valley", "ancient drainage", "sanitation"],
    "water management": ["indus valley", "harappa", "mohenjo-daro", "stepwells", "ancient reservoirs"],
    "astronomy": ["aryabhata", "varahamihira", "ancient indian astronomy"],
    "mathematics": ["aryabhata", "brahmagupta", "bhaskara", "ancient indian mathematics"],
}

HISTORICAL_CONTEXT_TERMS = {
    "mohenjo-daro", "mohenjodaro", "harappa", "harappan", "indus valley",
    "vedic", "ancient india", "ancient indian", "aryabhata", "brahmagupta",
    "varahamihira", "bhaskara", "chanakya", "kautilya", "sushruta", "charaka",
    "stepwell", "stepwells", "ancient", "civilisation", "civilization",
}

# Load embedding model once
model = SentenceTransformer(
    MODEL_NAME,
    local_files_only=True,
)


def normalize_category(category: str | None) -> str | None:
    if not category:
        return None
    cleaned = category.strip().lower().replace("-", "_")
    return VALID_CATEGORIES.get(cleaned, cleaned)


def tokenize(text: str) -> set[str]:
    # Support English and Unicode/Sanskrit Latin-extended terms
    return set(re.findall(r"[\w'-]{2,}", text.lower(), re.UNICODE))


def retrieve_knowledge(
    query: str,
    limit: int = 5,
    category: str | None = None,
    score_threshold: float = DEFAULT_THRESHOLD,
    max_per_document: int = 1,
) -> list[dict]:
    if not query or not query.strip():
        return []

    target_limit = max(1, min(limit, 20))
    normalized_cat = normalize_category(category)

    # If a category was explicitly requested but is completely unrecognized, return empty safely
    if category and normalized_cat not in VALID_CATEGORIES.values():
        return []

    client = QdrantClient(path=str(VECTOR_PATH))

    try:
        active_collection = COLLECTION
        if not client.collection_exists(active_collection):
            raise RuntimeError(
                f"Configured Qdrant collection '{active_collection}' does not exist. "
                "Automatic fallback to older collections is disabled."
            )

        query_lower = query.strip().lower()
        expansion_terms = []
        for trigger, terms in HISTORICAL_QUERY_EXPANSIONS.items():
            if trigger in query_lower:
                expansion_terms.extend(terms)
        expanded_query = query.strip()
        if expansion_terms:
            expanded_query += " " + " ".join(dict.fromkeys(expansion_terms))

        query_vector = model.encode(
            expanded_query,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()

        query_filter = None
        if normalized_cat:
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="category",
                        match=models.MatchValue(value=normalized_cat),
                    )
                ]
            )

        results = client.query_points(
            collection_name=active_collection,
            query=query_vector,
            query_filter=query_filter,
            limit=CANDIDATE_LIMIT,
            with_payload=True,
            with_vectors=False,
        ).points

        query_terms = tokenize(query)
        expanded_terms = tokenize(" ".join(expansion_terms))
        historical_query = bool(expansion_terms) or any(
            term in query_lower for term in HISTORICAL_CONTEXT_TERMS
        )
        ranked = []
        seen_chunks = set()

        for point in results:
            payload = point.payload or {}
            content = str(payload.get("content", "")).strip()

            if not content:
                continue

            chunk_id = payload.get("chunk_id") or str(point.id)
            if chunk_id in seen_chunks:
                continue
            seen_chunks.add(chunk_id)

            title = str(payload.get("title") or "")
            content_terms = tokenize(title + " " + content)

            overlap = query_terms.intersection(content_terms)
            coverage = len(overlap) / max(len(query_terms), 1)
            expansion_coverage = (
                len(expanded_terms.intersection(content_terms)) / max(len(expanded_terms), 1)
                if expanded_terms else 0.0
            )

            vector_score = float(point.score)
            combined_score = (0.55 * vector_score) + (0.25 * coverage) + (0.20 * expansion_coverage)

            historical_hits = sum(
                1 for term in HISTORICAL_CONTEXT_TERMS
                if term in (title + " " + content).lower()
            )
            if historical_query and historical_hits:
                combined_score += min(0.12, historical_hits * 0.025)

            metadata_status = str(payload.get("metadata_status") or "unverified").lower()
            review_status = str(payload.get("review_status") or "review_required").lower()
            source_verified = (
                metadata_status in {"verified", "source_verified", "metadata_verified"}
                and review_status in {"approved", "verified", "reviewed"}
            )
            if not source_verified:
                combined_score *= 0.88

            combined_score = min(combined_score, 1.0)
            minimum_score = max(score_threshold, 0.28 if historical_query else score_threshold)
            if combined_score < minimum_score:
                continue

            ranked.append({
                "chunk_id": chunk_id,
                "document_id": payload.get("document_id") or "",
                "title": title or payload.get("document_id") or "Ancient Knowledge Source",
                "category": payload.get("category") or "",
                "categories": payload.get("categories") or [payload.get("category", "")],
                "content": content,
                "source_url": payload.get("source_url") or "",
                "source_file": payload.get("source_file") or "",
                "source_type": payload.get("source_type") or "web_article",
                "authors": payload.get("authors"),
                "publication": payload.get("publication"),
                "metadata_status": metadata_status,
                "review_status": review_status,
                "source_verified": source_verified,
                "historical_relevance_hits": historical_hits,
                "chunk_index": payload.get("chunk_index", -1),
                "score": round(combined_score, 4),
                "vector_score": round(vector_score, 4),
                "keyword_coverage": round(coverage, 4),
            })

        # Sort strictly by combined relevance score
        ranked.sort(key=lambda item: item["score"], reverse=True)

        # Document Diversity Selection:
        # Guarantee distinct documents up to the requested limit.
        selected = []
        seen_docs = set()
        remaining_by_doc = defaultdict(list)

        # Pass 1: Select top chunk for each unique document
        for item in ranked:
            doc_id = item["document_id"] or item["source_url"] or item["chunk_id"]
            if doc_id not in seen_docs:
                seen_docs.add(doc_id)
                selected.append(item)
            else:
                remaining_by_doc[doc_id].append(item)

        # If distinct documents satisfy target_limit, return exactly top distinct documents
        if len(selected) >= target_limit:
            return selected[:target_limit]

        # Pass 2: If fewer distinct documents exist than requested limit,
        # supplement with secondary chunks from the highest-scoring documents
        for item in selected:
            if len(selected) >= target_limit:
                break
            doc_id = item["document_id"] or item["source_url"] or item["chunk_id"]
            additional = remaining_by_doc.get(doc_id, [])
            for extra in additional[:max_per_document]:
                selected.append(extra)
                if len(selected) >= target_limit:
                    break

        return selected[:target_limit]

    finally:
        client.close()


if __name__ == "__main__":
    test_results = retrieve_knowledge(
        "Aryabhata's contributions to astronomy and mathematics",
        limit=5,
        category="astronomy",
    )
    print(f"Retrieved {len(test_results)} results:")
    for r in test_results:
        print(f"- Doc: {r['document_id']} | Score: {r['score']} | Title: {r['title']}")

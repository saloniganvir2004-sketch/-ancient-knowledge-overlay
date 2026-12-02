import sys
import re
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.retriever import retrieve_knowledge, model, tokenize

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "is", "are",
    "was", "were", "what", "which", "who", "how", "why",
    "when", "where", "in", "on", "at", "of", "to", "for",
    "from", "with", "by", "about", "their", "its", "this",
    "that", "these", "those", "it", "as", "be", "been",
    "being", "can", "could", "would", "should", "do",
    "does", "did", "explain", "describe", "tell", "me",
    "give", "has", "have", "had",
}

BOILERPLATE = (
    "privacy policy", "terms and conditions", "all rights reserved",
    "contact us", "read more", "subscribe now", "copyright",
    "bibliography", "references", "works cited", "table of contents",
    "abstract:", "keywords:", "download pdf", "sign in",
    "received ", "accepted ", "published ",
)

# Minimum threshold for a sentence to be considered genuine answering evidence
MIN_SENTENCE_RELEVANCE = 0.42
# Calibrated threshold for the overall response to be marked grounded
GROUNDED_CONFIDENCE_THRESHOLD = 0.50

MAX_SENTENCES = 5
MAX_PER_DOCUMENT = 2

INSUFFICIENT_EVIDENCE_MESSAGE = (
    "The available knowledge sources do not provide sufficient evidence to answer this question."
)


def extract_keywords(text: str) -> set[str]:
    words = re.findall(r"[\w'-]{3,}", str(text).lower(), re.UNICODE)
    return set(w for w in words if w not in STOPWORDS)


def normalize_sentence(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def search_knowledge(query: str, limit: int = 5, category: str | None = None) -> list[dict]:
    return retrieve_knowledge(
        query=query,
        limit=limit,
        category=category,
    )


def build_grounded_context(entries: list[dict]) -> str:
    blocks = []
    for index, entry in enumerate(entries or [], 1):
        entry = entry or {}
        blocks.append(
            f"EVIDENCE {index}\n"
            f"Title: {entry.get('title', 'Unknown')}\n"
            f"Category: {entry.get('category', 'Unknown')}\n"
            f"Source: {entry.get('source_url', '')}\n"
            f"Content: {entry.get('content', '')}"
        )
    return "\n\n".join(blocks)

def clean_evidence_sentence(text: str) -> str:
    text = re.sub(
        r"\b(?:SOURCE_URL|SOURCE_FILE|DOCUMENT_ID|EVIDENCE)\s*[:=]\s*",
        "",
        str(text),
        flags=re.IGNORECASE,
    )
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" \t\r\n|;,:-")
def extract_relevant_sentences(
    entries: list[dict],
    question: str,
    max_sentences: int = MAX_SENTENCES,
    min_score: float = MIN_SENTENCE_RELEVANCE,
) -> list[dict]:
    if not entries or not question or not question.strip():
        return []

    query_terms = extract_keywords(question)
    if not query_terms:
        # Fallback to general tokens if stopwords removed everything
        query_terms = tokenize(question)
        if not query_terms:
            return []

    # Step 1: Encode the user question ONCE
    question_embedding = model.encode(
        question.strip(),
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    candidate_records = []
    seen_sentences = set()

    # Step 2: Collect sentence candidates from entries
    for entry in entries or []:
        entry = entry or {}
        content = str(entry.get("content", ""))
        if not content.strip():
            continue

        raw_sentences = re.split(r"(?<=[.!?])\s+|\n+", content)
        for raw_s in raw_sentences:
            sentence = clean_evidence_sentence(raw_s)
            norm = normalize_sentence(sentence)

            # Filter trivial or excessively long fragments
            if len(sentence.split()) < 6 or len(sentence) > 500:
                continue

            if any(term in sentence.lower() for term in BOILERPLATE):
                continue

            if norm in seen_sentences:
                continue
            seen_sentences.add(norm)

            sentence_terms = extract_keywords(sentence)
            overlap = query_terms.intersection(sentence_terms)
            keyword_score = len(overlap) / len(query_terms)

            candidate_records.append({
                "sentence": sentence,
                "keyword_score": keyword_score,
                "entry": entry,
            })

    if not candidate_records:
        return []

    # Step 3: Batch-encode all candidate sentences at once
    candidate_texts = [c["sentence"] for c in candidate_records]
    sentence_embeddings = model.encode(
        candidate_texts,
        batch_size=64,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    # Step 4: Compute hybrid scores using dot product
    scored_candidates = []
    for i, c in enumerate(candidate_records):
        s_emb = sentence_embeddings[i]
        semantic_score = float(question_embedding @ s_emb)
        keyword_score = c["keyword_score"]

        # 75% semantic similarity, 25% lexical overlap
        score = (0.75 * semantic_score) + (0.25 * keyword_score)

        if score < min_score:
            continue

        entry = c["entry"]
        scored_candidates.append({
            "sentence": c["sentence"],
            "score": round(score, 4),
            "semantic_score": round(semantic_score, 4),
            "keyword_score": round(keyword_score, 4),
            "document_id": entry.get("document_id", ""),
            "title": entry.get("title", ""),
            "category": entry.get("category", ""),
            "source_url": entry.get("source_url", ""),
            "source_file": entry.get("source_file", ""),
            "source_type": entry.get("source_type", ""),
            "authors": entry.get("authors"),
            "publication": entry.get("publication"),
        })

    # Step 5: Rank by score and enforce document diversity
    scored_candidates.sort(key=lambda item: item["score"], reverse=True)

    selected = []
    document_counts = defaultdict(int)

    for cand in scored_candidates:
        doc_key = cand["document_id"] or cand["source_url"] or cand["title"]
        if document_counts[doc_key] >= MAX_PER_DOCUMENT:
            continue

        selected.append(cand)
        document_counts[doc_key] += 1

        if len(selected) >= max_sentences:
            break

    return selected


def answer_grounded_question(entries: list[dict], question: str) -> dict:
    if not question or not question.strip():
        return {
            "answer": "Please provide a valid question.",
            "sources": [],
            "grounded": False,
            "mode": "local_semantic",
            "confidence": 0.0,
            "relevance_score": 0.0,
            "evidence_count": 0,
        }

    relevant = extract_relevant_sentences(entries, question)

    if not relevant:
        return {
            "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
            "sources": [],
            "grounded": False,
            "mode": "local_semantic",
            "confidence": 0.0,
            "relevance_score": 0.0,
            "evidence_count": 0,
        }

    # Calibrate average relevance
    avg_score = sum(item["score"] for item in relevant) / len(relevant)
    top_score = relevant[0]["score"]

    # Calibrate confidence: requires both solid top evidence and supportive average
    calibrated_confidence = round(min(1.0, (0.6 * top_score) + (0.4 * avg_score)), 4)
    is_grounded = calibrated_confidence >= GROUNDED_CONFIDENCE_THRESHOLD

    if not is_grounded:
        return {
            "answer": INSUFFICIENT_EVIDENCE_MESSAGE,
            "sources": [],
            "grounded": False,
            "mode": "local_semantic",
            "confidence": calibrated_confidence,
            "relevance_score": round(avg_score, 4),
            "evidence_count": len(relevant),
        }

    # Deduplicate sources and link citations
    sources = []
    seen_sources = set()
    source_index_map = {}

    for item in relevant:
        s_key = item["document_id"] or item["source_url"]
        if s_key not in seen_sources:
            seen_sources.add(s_key)
            idx = len(sources) + 1
            source_index_map[s_key] = idx
            sources.append({
                "citation_id": idx,
                "title": item["title"],
                "category": item["category"],
                "source_url": item["source_url"],
                "source_file": item["source_file"],
                "document_id": item["document_id"],
                "authors": item.get("authors"),
                "publication": item.get("publication"),
            })

    # Format grounded answer with sentence-level deduplication
    answer_lines = []
    seen_sentences = set()

    for item in relevant:
        sentence = clean_evidence_sentence(item["sentence"])

        if len(sentence.split()) < 6:
            continue

        normalized = re.sub(r"[^a-z0-9]+", " ", sentence.lower()).strip()

        if not normalized or normalized in seen_sentences:
            continue

        seen_sentences.add(normalized)

        s_key = item["document_id"] or item["source_url"]
        cite_id = source_index_map.get(s_key, 1)
        answer_lines.append(f"{sentence} [{cite_id}]")

    formatted_answer = " ".join(answer_lines)

    return {
        "answer": formatted_answer,
        "sources": sources,
        "grounded": True,
        "mode": "local_semantic",
        "confidence": calibrated_confidence,
        "relevance_score": round(avg_score, 4),
        "evidence_count": len(relevant),
    }


if __name__ == "__main__":
    q = "What were Aryabhata's contributions to astronomy?"
    ev = search_knowledge(q, limit=5, category="astronomy")
    ans = answer_grounded_question(ev, q)
    print("\nQUESTION:", q)
    print("GROUNDED:", ans["grounded"])
    print("CONFIDENCE:", ans["confidence"])
    print("SOURCES:", len(ans["sources"]))
    print("ANSWER:", ans["answer"])

    # Test out-of-scope query
    q_out = "What was the capital of the Roman Empire during Julius Caesar?"
    ev_out = search_knowledge(q_out, limit=5)
    ans_out = answer_grounded_question(ev_out, q_out)
    print("\nOUT-OF-SCOPE QUESTION:", q_out)
    print("GROUNDED:", ans_out["grounded"])
    print("CONFIDENCE:", ans_out["confidence"])
    print("ANSWER:", ans_out["answer"])

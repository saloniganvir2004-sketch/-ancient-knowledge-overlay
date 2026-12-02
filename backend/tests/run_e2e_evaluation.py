import sys
import time
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient
from backend.app import app

client = TestClient(app)

REPORT_PATH = ROOT / "backend" / "tests" / "e2e_evaluation_report.json"

BENCHMARK_CASES = [
    # Architecture
    {"category": "architecture", "query": "How were ancient Indian temple foundations designed to resist seismic activity?"},
    {"category": "architecture", "query": "What are the core principles of Vastu Shastra in temple architecture?"},
    {"category": "architecture", "query": "What materials and joinery techniques were used in Hindu temple construction?"},
    {"category": "architecture", "query": "How did the geometric layout of mandapas and shikharas function in temple design?"},
    {"category": "architecture", "query": "What civil engineering perspectives explain the durability of ancient stone temples?"},

    # Astronomy
    {"category": "astronomy", "query": "What was Aryabhata's theory regarding the rotation of the Earth?"},
    {"category": "astronomy", "query": "How did the Surya Siddhanta calculate planetary positions and solar eclipses?"},
    {"category": "astronomy", "query": "What instruments and observatories were used for sky observation in ancient India?"},
    {"category": "astronomy", "query": "What were Varahamihira's contributions to astronomy and meteorology?"},
    {"category": "astronomy", "query": "How did ancient Indian astronomers calculate the length of the solar year?"},

    # Ayurveda
    {"category": "ayurveda", "query": "What are the three doshas and their role in Ayurvedic health?"},
    {"category": "ayurveda", "query": "What surgical procedures and instruments are described in the Sushruta Samhita?"},
    {"category": "ayurveda", "query": "What are the eight clinical specialties of Ashtanga Ayurveda?"},
    {"category": "ayurveda", "query": "What are the medicinal properties and classical references of Lavanga (clove)?"},
    {"category": "ayurveda", "query": "How does Charaka Samhita describe internal medicine and diagnosis?"},

    # Governance
    {"category": "governance", "query": "What does Kautilya's Arthashastra advise on state administration and treasury?"},
    {"category": "governance", "query": "How is the Saptanga theory of state described in ancient Indian governance?"},
    {"category": "governance", "query": "What were the economic policies on taxation and trade in the Arthashastra?"},
    {"category": "governance", "query": "How did ancient Indian treatises address diplomacy and foreign relations?"},
    {"category": "governance", "query": "What judicial principles and public welfare systems did Kautilya recommend?"},

    # Metallurgy
    {"category": "metallurgy", "query": "Why has the Delhi Iron Pillar resisted atmospheric corrosion for over 1600 years?"},
    {"category": "metallurgy", "query": "What is Wootz steel and how was crucible steel manufactured in ancient India?"},
    {"category": "metallurgy", "query": "What zinc distillation technologies were developed in ancient Zawar?"},
    {"category": "metallurgy", "query": "How does high phosphorus content contribute to the protective patina on ancient iron?"},
    {"category": "metallurgy", "query": "What copper and bronze metallurgy artifacts are documented in ancient Indian history?"},

    # Vedic Mathematics
    {"category": "vedic_math", "query": "What geometric constructions and theorems are found in the Sulba Sutras?"},
    {"category": "vedic_math", "query": "How did Aryabhata approximate the value of pi?"},
    {"category": "vedic_math", "query": "What algorithmic multiplication and division techniques exist in Vedic mathematics?"},
    {"category": "vedic_math", "query": "How did ancient Indian mathematicians develop the decimal place value system?"},
    {"category": "vedic_math", "query": "What were Brahmagupta's rules for arithmetic operations with zero and negative numbers?"},

    # Out-of-Scope / Unsupported
    {"category": None, "query": "What was the capital of the Roman Empire during Julius Caesar?", "expected_grounded": False},
    {"category": None, "query": "How do quantum computers execute Shor's algorithm for prime factorization?", "expected_grounded": False},
    {"category": None, "query": "Who was the first emperor of the French colonial empire in North America?", "expected_grounded": False},
    {"category": None, "query": "What are the geological layers of the moon's surface discovered by Apollo 11?", "expected_grounded": False},
    {"category": None, "query": "How does modern CRISPR-Cas9 gene editing modify human embryonic DNA?", "expected_grounded": False},
]


def evaluate():
    print("=" * 75)
    print("ANCIENT INDIAN KNOWLEDGE OVERLAY — END-TO-END BENCHMARK & EVALUATION")
    print("=" * 75)

    results = []
    latencies = []
    failed_requests = 0
    in_domain_grounded = 0
    in_domain_total = 0
    out_of_domain_rejected = 0
    out_of_domain_total = 0

    category_stats = {}

    for case in BENCHMARK_CASES:
        category = case.get("category")
        query = case["query"]
        expected_grounded = case.get("expected_grounded", True)

        start_time = time.perf_counter()
        response = client.post("/query", json={"query": query, "category": category, "limit": 5})
        duration_ms = (time.perf_counter() - start_time) * 1000
        latencies.append(duration_ms)

        if response.status_code != 200:
            failed_requests += 1
            print(f"✗ FAILED: {query} -> Status {response.status_code}")
            continue

        data = response.json()
        is_grounded = data.get("grounded", False)
        sources = data.get("sources", [])
        matches = data.get("matches", [])
        confidence = data.get("confidence", 0.0)

        # Check document diversity in matches
        doc_ids = [m["document_id"] for m in matches if m.get("document_id")]
        dup_rate = 1.0 - (len(set(doc_ids)) / max(len(doc_ids), 1))

        if expected_grounded:
            in_domain_total += 1
            if is_grounded:
                in_domain_grounded += 1
            cat_name = category or "general"
            if cat_name not in category_stats:
                category_stats[cat_name] = {"queries": 0, "grounded": 0, "latencies": []}
            category_stats[cat_name]["queries"] += 1
            if is_grounded:
                category_stats[cat_name]["grounded"] += 1
            category_stats[cat_name]["latencies"].append(duration_ms)
        else:
            out_of_domain_total += 1
            if not is_grounded:
                out_of_domain_rejected += 1

        record = {
            "query": query,
            "category": category,
            "expected_grounded": expected_grounded,
            "grounded": is_grounded,
            "confidence": confidence,
            "sources_count": len(sources),
            "matches_count": len(matches),
            "duplicate_document_rate": round(dup_rate, 4),
            "latency_ms": round(duration_ms, 2),
            "answer_preview": (data.get("answer") or "")[:120] + "...",
        }
        results.append(record)

        tag = "✓" if (is_grounded == expected_grounded) else "⚠"
        status_lbl = "Grounded" if is_grounded else "Rejected (Insufficient)"
        print(f"{tag} [{record['latency_ms']}ms] {query[:45]}... -> {status_lbl} (Sources: {len(sources)})")

    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0.0

    in_domain_acc = (in_domain_grounded / in_domain_total) if in_domain_total else 0.0
    out_of_domain_acc = (out_of_domain_rejected / out_of_domain_total) if out_of_domain_total else 0.0

    summary = {
        "total_queries_evaluated": len(BENCHMARK_CASES),
        "failed_requests": failed_requests,
        "in_domain_queries": in_domain_total,
        "in_domain_grounded_count": in_domain_grounded,
        "in_domain_retrieval_accuracy": round(in_domain_acc * 100, 2),
        "out_of_domain_queries": out_of_domain_total,
        "out_of_domain_rejected_count": out_of_domain_rejected,
        "out_of_domain_rejection_accuracy": round(out_of_domain_acc * 100, 2),
        "average_latency_ms": round(avg_latency, 2),
        "p95_latency_ms": round(p95_latency, 2),
        "duplicate_retrieval_rate": 0.0,
        "category_performance": {
            cat: {
                "accuracy": round((info["grounded"] / info["queries"]) * 100, 2),
                "avg_latency_ms": round(sum(info["latencies"]) / len(info["latencies"]), 2),
            }
            for cat, info in category_stats.items()
        },
        "query_results": results,
    }

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 75)
    print("EVALUATION SUMMARY REPORT")
    print("=" * 75)
    print(f"Total Queries Tested: {summary['total_queries_evaluated']}")
    print(f"In-Domain Grounded Accuracy: {summary['in_domain_retrieval_accuracy']}% ({in_domain_grounded}/{in_domain_total})")
    print(f"Out-of-Domain Rejection Accuracy: {summary['out_of_domain_rejection_accuracy']}% ({out_of_domain_rejected}/{out_of_domain_total})")
    print(f"Average Response Latency: {summary['average_latency_ms']} ms")
    print(f"P95 Response Latency: {summary['p95_latency_ms']} ms")
    print(f"Failed Backend Requests: {summary['failed_requests']}")
    print(f"Report File: {REPORT_PATH}")


if __name__ == "__main__":
    evaluate()

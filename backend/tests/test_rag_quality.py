import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.retriever import retrieve_knowledge
from backend.chat_handler import answer_grounded_question

TEST_CASES = [
    {
        "category": "astronomy",
        "question": "What were Aryabhata's contributions to astronomy?",
        "expected_terms": ["aryabhata", "astronomy"],
    },
    {
        "category": "ayurveda",
        "question": "What are the traditional principles of Ayurveda?",
        "expected_terms": ["ayurveda", "dosha"],
    },
    {
        "category": "vedic_math",
        "question": "What is the significance of Vedic mathematics?",
        "expected_terms": ["vedic", "mathematics"],
    },
]

for case in TEST_CASES:
    question = case["question"]

    entries = retrieve_knowledge(
        question,
        limit=5,
        category=case["category"],
    )

    result = answer_grounded_question(entries, question)
    answer = result["answer"].lower()

    matched = [
        term for term in case["expected_terms"]
        if term in answer
    ]

    print("\nQUESTION:", question)
    print("CATEGORY:", case["category"])
    print("EXPECTED TERMS FOUND:", matched)
    print("RELEVANCE:", result.get("relevance_score"))
    print("GROUNDED:", result["grounded"])
    print("SOURCES:", len(result["sources"]))
    print("ANSWER:", result["answer"])

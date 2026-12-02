import sys
import inspect
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import backend.tests.test_dataset_quality as t_dataset
import backend.tests.test_retrieval_engine as t_retrieval
import backend.tests.test_api_endpoints as t_api
import backend.tests.test_extension_bundle as t_ext

TEST_MODULES = [
    ("Dataset Quality", t_dataset),
    ("Retrieval & Grounding", t_retrieval),
    ("FastAPI Endpoints", t_api),
    ("Extension Bundle", t_ext),
]


def run():
    total = 0
    passed = 0
    failed = 0
    failures = []

    print("=" * 70)
    print("ANCIENT INDIAN KNOWLEDGE OVERLAY — AUTOMATED TEST SUITE")
    print("=" * 70)

    for suite_name, mod in TEST_MODULES:
        print(f"\n[Suite: {suite_name}]")
        funcs = [
            (name, obj)
            for name, obj in inspect.getmembers(mod, inspect.isfunction)
            if name.startswith("test_")
        ]
        for name, func in funcs:
            total += 1
            try:
                func()
                passed += 1
                print(f"  ✓ {name}")
            except Exception as e:
                failed += 1
                err_msg = traceback.format_exc()
                failures.append((suite_name, name, err_msg))
                print(f"  ✗ {name}: {e}")

    print("\n" + "=" * 70)
    print(f"RESULTS: Total={total} | Passed={passed} | Failed={failed}")
    print("=" * 70)

    if failures:
        print("\nFAILURES:")
        for suite, name, tb in failures:
            print(f"\n--- {suite} :: {name} ---")
            print(tb)
        sys.exit(1)
    else:
        print("\nALL AUTOMATED TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)


if __name__ == "__main__":
    run()

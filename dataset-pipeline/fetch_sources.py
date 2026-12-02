import re
import time
from pathlib import Path

import pymupdf
import requests
import trafilatura

from config import RAW_SOURCES_DIR, CACHE_DIR, LOGS_DIR
from sources import SOURCES
from utils import save_json, load_json, setup_logger

MIN_CONTENT_LENGTH = 500
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
}

logger = setup_logger(LOGS_DIR / "fetch.log")

VISITED_PATH = CACHE_DIR / "visited_urls.json"
FAILED_PATH = CACHE_DIR / "failed_urls.json"

visited_urls = load_json(VISITED_PATH) if VISITED_PATH.exists() else {}
failed_urls = load_json(FAILED_PATH) if FAILED_PATH.exists() else {}


def clean_text(text):
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def extract_content(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=30,
    )
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "").lower()

    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        with pymupdf.open(stream=response.content, filetype="pdf") as document:
            text = "\n\n".join(page.get_text() for page in document)
    else:
        text = trafilatura.extract(
            response.text,
            include_comments=False,
            include_tables=True,
            include_links=False,
            favor_precision=True,
            output_format="txt",
        )

    if not text:
        raise ValueError("No article content extracted")

    text = clean_text(text)

    if len(text) < MIN_CONTENT_LENGTH:
        raise ValueError(
            f"Insufficient article content: {len(text)} characters"
        )

    return text


def main():
    report = []

    for category, urls in SOURCES.items():
        category_dir = RAW_SOURCES_DIR / category
        category_dir.mkdir(parents=True, exist_ok=True)

        for index, url in enumerate(urls, start=1):
            filename = f"source_{index:03d}.txt"
            output_path = category_dir / filename

            try:
                # Never trust the old cache without checking article extraction.
                text = extract_content(url)

                output_path.write_text(
                    f"SOURCE_URL: {url}\n\n{text}",
                    encoding="utf-8",
                )

                visited_urls[url] = filename
                failed_urls.pop(url, None)

                report.append({
                    "category": category,
                    "filename": filename,
                    "url": url,
                    "characters": len(text),
                    "status": "success",
                })

                print(f"SUCCESS: {category}/{filename} ({len(text)} chars)")
                time.sleep(0.5)

            except Exception as error:
                failed_urls[url] = str(error)

                report.append({
                    "category": category,
                    "filename": filename,
                    "url": url,
                    "status": "failed",
                    "error": str(error),
                })

                logger.error(f"{url}: {error}")
                print(f"FAILED: {url} | {error}")

    save_json(visited_urls, VISITED_PATH)
    save_json(failed_urls, FAILED_PATH)
    save_json(report, ROOT_OUTPUT := Path("dataset-pipeline/output/fetch_report.json"))

    successful = sum(item["status"] == "success" for item in report)
    failed = sum(item["status"] == "failed" for item in report)

    print("\nEXTRACTION COMPLETE")
    print("Total sources:", len(report))
    print("Successful:", successful)
    print("Failed:", failed)
    print("Report:", ROOT_OUTPUT)


if __name__ == "__main__":
    main()

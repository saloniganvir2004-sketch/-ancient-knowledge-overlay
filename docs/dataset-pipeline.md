# Dataset Processing & Chunking Pipeline

## Pipeline Architecture

The dataset pipeline transforms raw historical and academic sources into structured, validated, semantically chunked records ready for vector retrieval.

```
Raw Sources (PDFs & Web Articles)
       │
       ▼
[Extraction: Trafilatura & PyMuPDF]
       │
       ▼
[Staging: dataset_staging.json]
       │
       ▼
[Cleaning: clean_entries_v2.py] ──> cleaned_dataset_v2.json
       │
       ▼
[Structuring: structure_documents_v5.py] ──> structured_dataset_v5.json (Baseline)
       │
       ▼
[Semantic Chunking: chunk_dataset_v3.py]
  - Backmatter truncation (Bibliography, References, Notes)
  - Abbreviation-aware sentence splitting
  - Target: 180 words, Max: 220 words, Overlap: 30 words
       │
       ▼
[Output: dataset_chunks_v4.json (640 chunks)]
       │
       ▼
[Validation: validate_v4_dataset.py] ──> validation_report_v4.json
```

## Knowledge Domains & Coverage

The repository manages curated sources across six domains:

| Category | Description | Primary Classical Sources & Topics Covered |
| :--- | :--- | :--- |
| **Architecture** | Vastu Shastra & civil engineering | Temple geometry, interlocking stone joinery, seismic foundations, Vastu Purusha Mandala |
| **Astronomy** | Jyotisha & celestial observation | Aryabhata's planetary models, axial rotation of Earth, Surya Siddhanta eclipse calculations, Varahamihira's treatises |
| **Ayurveda** | Classical medicine & surgery | Tridosha physiology, Sushruta Samhita surgical instruments, Charaka Samhita internal medicine, Dravyaguna (Lavanga) |
| **Governance** | Political philosophy & economics | Kautilya's Arthashastra, Saptanga theory of state, taxation structures, foreign diplomacy (Mandala theory) |
| **Metallurgy** | Ferrous & non-ferrous materials | Delhi Iron Pillar (corrosion-resistant phosphorus-rich iron), Wootz crucible steel, Zawar zinc distillation |
| **Vedic Mathematics**| Mathematics & geometry | Sulba Sutras geometric altar constructions, Aryabhata's decimal arithmetic and pi approximation, algebraic algorithms |

## Cleaning and Boundary Rules

1. **Backmatter Boundary Truncation**:
   Standalone sections titled `References`, `Bibliography`, `Works Cited`, `Literature Cited`, `See also`, or `External links` are truncated to prevent non-content citations from polluting the vector space.
2. **Prose Preservation**:
   Mentions of words like "reference", "references", "acknowledgements", or "funding" within legitimate running academic text (e.g., *"Brahmagupta's references to earlier astronomers"*) are strictly preserved.
3. **Abbreviation-Aware Sentence Boundary Splitting**:
   Sentences are split on standard termination punctuation (`.`, `!`, `?`) followed by whitespace and uppercase characters, with negative lookbehind guards protecting:
   - Academic titles: `Dr.`, `Prof.`, `Mr.`, `Mrs.`
   - Publications: `Vol.`, `Vols.`, `pp.`, `p.`, `ed.`, `eds.`, `no.`
   - Figures & references: `Fig.`, `Figs.`, `c.`, `ca.`, `vs.`, `approx.`, `viz.`
   - Author initials: `[A-Z]\.` (e.g., `S. Ranganathan`, `P. V. Kane`)

## Document Audit & Incomplete Sources

In Phase Three, an exhaustive audit was performed across all 32 documents in `structured_dataset_v5.json`. Key findings include:

* **`metallurgy_source_001`**:
  * Original Word Count: 5,538
  * Cleaned Word Count: 513 (Retention: 9.26%)
  * *Audit Finding*: The raw extraction from Springer Nature (`10.1007/s12520-026-02446-0`) only fetched the public HTML landing page containing the abstract, abbreviations, and extensive bibliography. The full paper body was behind a publisher paywall. The document is retained for its valid abstract and abbreviations, but is explicitly flagged as `review_required` (incomplete source). Missing academic content is never fabricated.
* **`ayurveda_source_007`**:
  * Original Word Count: 4
  * Cleaned Word Count: 4
  * *Audit Finding*: Below the minimum threshold of 50 words ("SDL India"). It was excluded from chunking and flagged as `review_required`.
* **`astronomy_source_001`**:
  * Cleaned Word Count: 3,048 (Retention: 63.86%)
  * Truncated trailing `See also`, `References`, and `External links` sections cleanly.
* **`metallurgy_source_005`**:
  * Cleaned Word Count: 3,240 (Retention: 61.71%)
  * Truncated chapter bibliography and appended general book table of contents.
* **Remaining 27 Documents**:
  * Retention ratios between 90% and 100%, retaining core academic content.

## Chunking Parameters & Statistics

* Target words: 180
* Maximum words: 220
* Overlap words: 30
* Total Chunks Generated: 640
* Minimum Chunk Words: 30
* Maximum Chunk Words: 220
* Average Chunk Words: 162.39
* Oversized Chunks (> 220 words): 0
* Unique Chunk IDs: 640 (100% unique deterministic SHA-256 hashes)

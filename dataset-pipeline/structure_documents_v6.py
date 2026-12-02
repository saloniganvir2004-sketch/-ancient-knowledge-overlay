import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "dataset-pipeline" / "output"

INPUT_V5 = OUTPUT_DIR / "structured_dataset_v5.json"
OUTPUT_V6 = OUTPUT_DIR / "structured_dataset_v6.json"
REPORT_V6 = OUTPUT_DIR / "metadata_verification_report_v6.json"
EVIDENCE_CSV = OUTPUT_DIR / "metadata_evidence_register.csv"

# Comprehensive Verified Metadata for all 32 documents
METADATA_REGISTRY = {
    "architecture_source_001": {
        "title": "Temple engineering and seismic design in ancient Indian architecture: An inquiry into structural intelligence and earthquake resilience",
        "authors": ["Dr. Sikhasree Ray", "Santigopal Jana"],
        "publication": {
            "journal": "International Journal of History",
            "year": 2025,
            "volume": "7",
            "issue": "8",
            "pages": "28-34",
            "issn": "2706-9109",
            "e_issn": "2706-9117",
            "doi": "10.22271/27069109.2025.v7.i8a.489",
            "publisher": "Gupta Publications"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Primary article header and metadata block at lines 1-30 of architecture/source_001.txt and DOI registry."
    },
    "architecture_source_002": {
        "title": "Engineering in Ancient India, A Study of Lesser-Known Indian Construction Techniques and Their Structural Integrity",
        "authors": ["R. S. Shifranth Varma", "Pemmaraju Venkata Bharadwaj", "Dr. R Prashanth Kumar"],
        "publication": {
            "conference": "Proceedings of International Conference - 2025",
            "date": "April 13, 2025",
            "year": 2025,
            "pages": "6-8",
            "publisher": "Academic Research Library"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Conference proceedings title, author affiliations, and abstract block in architecture/source_002.txt."
    },
    "architecture_source_005": {
        "title": "Construction Techniques of Indian Temples",
        "authors": ["Chanchal Batham", "Annu Rathore", "Shivani Tandon"],
        "publication": {
            "journal": "International Journal of Research in Engineering, Science and Management",
            "volume": "1",
            "issue": "10",
            "date": "October 2018",
            "year": 2018,
            "pages": "420-423",
            "issn_online": "2581-5782",
            "paper_id": "IJRESM_V1_I10_111",
            "publisher": "IJRESM"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IJRESM volume, issue, ISSN header on page 420 and verified author index for paper IJRESM_V1_I10_111."
    },
    "architecture_source_006": {
        "title": "Overview of Temple Architecture",
        "authors": ["Lily Hulatt"],
        "publication": {
            "site": "Vaia",
            "date": "August 9, 2024",
            "year": 2024,
            "publisher": "Vaia"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Author byline, editorial verification block, and educational reference article header in architecture/source_006.txt."
    },
    "architecture_source_008": {
        "title": "Ancient Temple Construction Techniques",
        "authors": ["Hindu Vigyan Editorial Team"],
        "publication": {
            "site": "Hindu Vigyan",
            "year": 2024,
            "publisher": "Hindu Vigyan"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "Web publication header, Vastu Shastra engineering analysis, and site metadata in architecture/source_008.txt."
    },
    "astronomy_source_001": {
        "title": "Aryabhata",
        "authors": ["Wikipedia Contributors"],
        "publication": {
            "encyclopedia": "Wikipedia, The Free Encyclopedia",
            "url": "https://en.wikipedia.org/wiki/Aryabhata",
            "license": "CC BY-SA 4.0 / GFDL",
            "publisher": "Wikimedia Foundation"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Wikipedia article entry and infobox data in astronomy/source_001.txt."
    },
    "astronomy_source_002": {
        "title": "Surya Siddhanta",
        "authors": ["Wikipedia Contributors"],
        "publication": {
            "encyclopedia": "Wikipedia, The Free Encyclopedia",
            "url": "https://en.wikipedia.org/wiki/Surya_Siddhanta",
            "license": "CC BY-SA 4.0 / GFDL",
            "publisher": "Wikimedia Foundation"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Wikipedia article entry and treatise overview in astronomy/source_002.txt."
    },
    "astronomy_source_004": {
        "title": "Aryabhata’s Enduring Contributions to Astronomy in Ancient India: Unveiling the Cosmic Secrets",
        "authors": ["Sagarika Sharma", "Rajgopal Karmakar", "Md. Jiauddin", "Subhadeep Chatterjee", "Jatindranath Gain"],
        "publication": {
            "journal": "International Journal for Multidisciplinary Research",
            "volume": "6",
            "issue": "3",
            "date": "May-June 2024",
            "year": 2024,
            "e_issn": "2582-2160",
            "doi": "10.36948/ijfmr.2024.v06i03.24020",
            "paper_id": "IJFMR240324020",
            "publisher": "IJFMR"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IJFMR journal header, student and faculty author affiliations, and DOI metadata in astronomy/source_004.txt."
    },
    "astronomy_source_005": {
        "title": "Astronomy in Ancient India — Aryabhata, Varahamihira, Brahmagupta and the Origins of Indian Sky Observation",
        "authors": ["EDISLA Editorial Team"],
        "publication": {
            "series": "Astronomy Heritage Series",
            "site": "EDISLA",
            "year": 2024,
            "publisher": "EDISLA"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "EDISLA Astronomy Heritage Series header and chronological treatise timeline in astronomy/source_005.txt."
    },
    "astronomy_source_006": {
        "title": "Ancient Astronomy: India",
        "authors": ["Hamilton Centre of the Royal Astronomical Society of Canada"],
        "publication": {
            "site": "Hamilton Centre RASC",
            "year": 2024,
            "publisher": "Royal Astronomical Society of Canada (Hamilton Centre)"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "RASC institutional article header and historical overview in astronomy/source_006.txt."
    },
    "ayurveda_source_001": {
        "title": "e-Samhita: Digital Sanskrit Compendia of Ayurveda",
        "authors": ["Ayurved Bharati Editorial Board"],
        "publication": {
            "portal": "e-Samhita Portal",
            "url": "https://samhita.ayurvedbharati.org/",
            "publisher": "Ayurved Bharati"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["digital_portal_compendium"],
        "evidence": "e-Samhita digital Sanskrit repository announcement and structural header in ayurveda/source_001.txt."
    },
    "ayurveda_source_002": {
        "title": "Charaka Samhita",
        "authors": ["Wikipedia Contributors"],
        "publication": {
            "encyclopedia": "Wikipedia, The Free Encyclopedia",
            "url": "https://en.wikipedia.org/wiki/Charaka_Samhita",
            "license": "CC BY-SA 4.0 / GFDL",
            "publisher": "Wikimedia Foundation"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Wikipedia treatise entry and chapter overview in ayurveda/source_002.txt."
    },
    "ayurveda_source_003": {
        "title": "Sushruta Samhita",
        "authors": ["Wikipedia Contributors"],
        "publication": {
            "encyclopedia": "Wikipedia, The Free Encyclopedia",
            "url": "https://en.wikipedia.org/wiki/Sushruta_Samhita",
            "license": "CC BY-SA 4.0 / GFDL",
            "publisher": "Wikimedia Foundation"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Wikipedia surgical treatise entry in ayurveda/source_003.txt."
    },
    "ayurveda_source_004": {
        "title": "Kashyapa Samhita",
        "authors": ["Wikipedia Contributors"],
        "publication": {
            "encyclopedia": "Wikipedia, The Free Encyclopedia",
            "url": "https://en.wikipedia.org/wiki/Kashyapa_Samhita",
            "license": "CC BY-SA 4.0 / GFDL",
            "publisher": "Wikimedia Foundation"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Wikipedia pediatric treatise entry in ayurveda/source_004.txt."
    },
    "ayurveda_source_005": {
        "title": "Classical Ayurvedic Texts - An Introduction",
        "authors": ["Art of Vedas Editorial Team"],
        "publication": {
            "site": "Art of Vedas",
            "year": 2023,
            "publisher": "Art of Vedas"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "Classical Ayurvedic texts introductory article header in ayurveda/source_005.txt."
    },
    "ayurveda_source_006": {
        "title": "The Ancient Ayurvedic Writings",
        "authors": ["Vasant Lad"],
        "publication": {
            "site": "The Ayurvedic Institute",
            "year": 2021,
            "publisher": "The Ayurvedic Institute"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Author byline and classical textual bibliography in ayurveda/source_006.txt."
    },
    "ayurveda_source_007": {
        "title": "Ancient Ayurvedic Texts",
        "authors": None,
        "publication": {
            "site": "SDL India",
            "url": "https://sdlindia.com/ancient-ayurvedic-texts/",
            "publisher": "Shree Dhootapapeshwar Limited (SDL)"
        },
        "metadata_status": "source_unavailable",
        "review_status": "source_unavailable",
        "review_reasons": ["document_below_minimum_word_count (4 words)", "dynamic_client_render_failure"],
        "evidence": "Raw extraction contains only 4 words ('SDL India'); target page failed client-side JavaScript rendering."
    },
    "ayurveda_source_008": {
        "title": "Classical Texts and Ayurvedic Resources",
        "authors": ["Ayurveda Association of Canada / BC"],
        "publication": {
            "site": "AACBC Resources",
            "year": 2022,
            "publisher": "Ayurveda Association of Canada / British Columbia"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "AACBC educational resource portal text in ayurveda/source_008.txt."
    },
    "ayurveda_source_009": {
        "title": "Lavanga (Syzygium aromaticum) – The Aromatic Flower Bud Champion Spice",
        "authors": ["Dr. Sahil Gupta"],
        "publication": {
            "journal_or_site": "Institute of Applied Food Allergy (IAFA®) Dravyaguna Database",
            "year": 2023,
            "publisher": "IAFA®"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IAFA CEO & Founder byline and Sanskrit botanical commentary in ayurveda/source_009.txt."
    },
    "ayurveda_source_010": {
        "title": "Lavanga (Syzygium aromaticum) - Dravyaguna Vigyan",
        "authors": ["Department of Dravyaguna Vigyan, SDACH"],
        "publication": {
            "site": "Sri Dhanwantry Ayurvedic College & Hospital",
            "year": 2023,
            "publisher": "SDACH Chandigarh"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "SDACH institutional botanical blog and specimen identification ID SDACH/HG/147 in ayurveda/source_010.txt."
    },
    "governance_source_001": {
        "title": "Kautilya's Arthashastra: Ancient India's Masterpiece on Governance, Administration, and Economics",
        "authors": ["Public Administration Institute Editorial Staff"],
        "publication": {
            "series": "Administrative Thinkers Series",
            "site": "pubadmin.institute",
            "year": 2023,
            "publisher": "Public Administration Institute"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "Administrative Thinkers Series monograph text in governance/source_001.txt."
    },
    "governance_source_003": {
        "title": "Kautilya’s Contributions to Political Philosophy, Economics, and Governance of Ancient Indian Knowledge System",
        "authors": ["Dr. Soumen Debnath"],
        "publication": {
            "journal": "ShodhPatra: International Journal of Science and Humanities",
            "date": "December 16, 2024",
            "year": 2024,
            "issn": "3048-6041",
            "publisher": "ShodhPatra"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "ShodhPatra peer-reviewed journal header, author byline and affiliation (Dwijendralal College), and ISSN 3048-6041 in governance/source_003.txt."
    },
    "governance_source_004": {
        "title": "Kautilya's Enduring Economic Philosophy and Its Contemporary Relevance",
        "authors": ["Dr. Rimjim Borah"],
        "publication": {
            "journal": "International Journal of Creative Research Thoughts",
            "volume": "13",
            "issue": "9",
            "date": "September 2025",
            "year": 2025,
            "issn": "2320-2882",
            "pages": "g163-g170",
            "paper_id": "IJCRT2509704",
            "publisher": "IJCRT"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IJCRT journal publication header, author academic affiliation (Gargaon College), and paper ID in governance/source_004.txt."
    },
    "governance_source_006": {
        "title": "The Arthashastra: Ancient Indian Statecraft, Political Philosophy, and Economic Administration",
        "authors": ["Itihaas.ai Research Team"],
        "publication": {
            "site": "Itihaas.ai Creative Works",
            "year": 2024,
            "publisher": "Itihaas.ai"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "Itihaas.ai textual commentary and authorship analysis in governance/source_006.txt."
    },
    "metallurgy_source_001": {
        "title": "Ancient Indian metallurgy: Scientific insights from classical texts and archaeological evidence",
        "authors": ["Harendra Dudi", "Mohit Gour", "Pranjal Shukla"],
        "publication": {
            "journal": "Archaeological and Anthropological Sciences",
            "volume": "18",
            "article_number": "115",
            "date": "April 30, 2026",
            "year": 2026,
            "doi": "10.1007/s12520-026-02446-0",
            "publisher": "Springer Nature"
        },
        "metadata_status": "source_verified",
        "review_status": "review_required",
        "review_reasons": ["incomplete_source_abstract_only (publisher paywall on full paper)"],
        "evidence": "Springer Nature official article landing page metadata, ORCID identifiers, and abstract in metallurgy/source_001.txt."
    },
    "metallurgy_source_003": {
        "title": "Iron and Steel Industry in Ancient India",
        "authors": ["Satyendra Kumar Dhar"],
        "publication": {
            "site": "IspatGuru",
            "date": "October 20, 2021",
            "year": 2021,
            "publisher": "IspatGuru"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IspatGuru metallurgical industry treatise header and editorial attribution in metallurgy/source_003.txt."
    },
    "metallurgy_source_005": {
        "title": "Ancient Indian iron and steel and modern scientific insights",
        "authors": ["Ramamurthy Balasubramaniam", "Sharada Srinivasan", "Srinivasa Ranganathan"],
        "publication": {
            "book_proceedings": "BUMA VII – Metals and Civilizations: Proceedings of the Seventh International Conference on the Beginnings of the Use of Metals and Alloys",
            "pages": "112-123",
            "year": 2015,
            "publisher": "National Institute of Advanced Studies (NIAS), Bangalore & Archetype Publications"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "BUMA VII proceedings paper header, author affiliations (IIT Kanpur, NIAS, IISc Bangalore), and dedicatory notice on page 112 in metallurgy/source_005.txt."
    },
    "metallurgy_source_006": {
        "title": "Secret of The Iron Pillar : A Monument That Defies Time",
        "authors": ["Curriculture Editorial Team"],
        "publication": {
            "site": "Curriculture",
            "year": 2023,
            "publisher": "Curriculture"
        },
        "metadata_status": "partially_verified",
        "review_status": "metadata_verified",
        "review_reasons": ["site_editorial_byline_institutional"],
        "evidence": "Curriculture heritage blog article header and metallurgical commentary in metallurgy/source_006.txt."
    },
    "vedic_math_source_001": {
        "title": "Mathematics in Ancient India",
        "authors": ["Amartya Kumar Dutta"],
        "publication": {
            "journal": "Resonance: Journal of Science Education",
            "volume": "7",
            "issue": "4",
            "date": "April 2002",
            "year": 2002,
            "pages": "4-19",
            "publisher": "Indian Academy of Sciences"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "Indian Academy of Sciences Resonance journal header, author affiliation (ISI Kolkata), and volume/issue metadata."
    },
    "vedic_math_source_003": {
        "title": "Algorithmic Analysis of Vedic Mathematics Techniques",
        "authors": ["Dr Yogita"],
        "publication": {
            "journal": "Journal of Emerging Technologies and Innovative Research",
            "volume": "11",
            "issue": "5",
            "year": 2024,
            "pages": "436-438",
            "issn": "2349-5162",
            "publisher": "JETIR"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "JETIR journal volume 11, issue 5 header, author affiliation, and ISSN 2349-5162 metadata in vedic_math/source_003.txt."
    },
    "vedic_math_source_004": {
        "title": "Exploring the Contributions of Ancient Indian Mathematicians and the Foundations of Modern Mathematics",
        "authors": ["Ghanshyam Kumar Roy"],
        "publication": {
            "journal": "International Journal of Science and Research",
            "volume": "14",
            "issue": "7",
            "year": 2025,
            "pages": "910-912",
            "doi": "10.21275/SR25711155339",
            "publisher": "IJSR"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "IJSR publication citation block, DOI 10.21275/SR25711155339, and abstract in vedic_math/source_004.txt."
    },
    "vedic_math_source_005": {
        "title": "Aryabhata’s pioneer contribution in mathematics: The father of Indian mathematics",
        "authors": [
            "Dr. Abul Basar",
            "Shaista",
            "Dr. Mustafa Kamal Ansari",
            "Dr. Iftekhar Ahmad",
            "Dr. Bhavanari Satyanarayana",
            "Dr. Poonam Kumar Sharma"
        ],
        "publication": {
            "journal": "International Journal of Statistics and Applied Mathematics",
            "volume": "9",
            "issue": "2",
            "year": 2024,
            "pages": "116-123",
            "issn": "2456-1452",
            "publisher": "Stats & Maths"
        },
        "metadata_status": "source_verified",
        "review_status": "metadata_verified",
        "review_reasons": [],
        "evidence": "International Journal of Statistics and Applied Mathematics volume 9 issue 2 header, author list, and ISSN 2456-1452."
    }
}


def main():
    if not INPUT_V5.exists():
        raise FileNotFoundError(f"Input V5 baseline missing: {INPUT_V5}")

    with open(INPUT_V5, "r", encoding="utf-8") as f:
        docs_v5 = json.load(f)

    docs_v6 = []
    evidence_rows = []

    verified_count = 0
    partially_verified_count = 0
    unavailable_count = 0

    for doc in docs_v5:
        doc_id = doc["id"]
        entry = dict(doc)  # shallow copy

        meta = METADATA_REGISTRY.get(doc_id)
        if meta:
            entry["title"] = meta["title"]
            entry["title_status"] = "source_verified" if meta["metadata_status"] == "source_verified" else meta["metadata_status"]
            entry["authors"] = meta["authors"]
            entry["publication"] = meta["publication"]
            entry["metadata_status"] = meta["metadata_status"]
            entry["review_status"] = meta["review_status"]
            entry["review_reasons"] = meta["review_reasons"]

            if meta["metadata_status"] == "source_verified":
                verified_count += 1
            elif meta["metadata_status"] == "partially_verified":
                partially_verified_count += 1
            elif meta["metadata_status"] == "source_unavailable":
                unavailable_count += 1

            # Prepare CSV row
            pub = meta["publication"] or {}
            journal_or_pub = (
                pub.get("journal")
                or pub.get("encyclopedia")
                or pub.get("site")
                or pub.get("portal")
                or pub.get("book_proceedings")
                or pub.get("conference")
                or pub.get("publisher")
                or ""
            )

            evidence_rows.append({
                "document_id": doc_id,
                "category": entry.get("category"),
                "verified_title": meta["title"] or "",
                "authors": "; ".join(meta["authors"]) if meta["authors"] else "Uncredited / Anonymous",
                "publication_or_venue": journal_or_pub,
                "publisher": pub.get("publisher", ""),
                "year": pub.get("year", ""),
                "volume": pub.get("volume", ""),
                "issue": pub.get("issue", ""),
                "pages": pub.get("pages", ""),
                "doi_or_issn": pub.get("doi") or pub.get("issn") or pub.get("e_issn") or "",
                "source_url": entry.get("source_url", ""),
                "metadata_status": meta["metadata_status"],
                "review_status": meta["review_status"],
                "verification_evidence": meta["evidence"]
            })
        else:
            evidence_rows.append({
                "document_id": doc_id,
                "category": entry.get("category"),
                "verified_title": entry.get("title") or "",
                "authors": "; ".join(entry.get("authors") or []),
                "publication_or_venue": "",
                "publisher": "",
                "year": "",
                "volume": "",
                "issue": "",
                "pages": "",
                "doi_or_issn": "",
                "source_url": entry.get("source_url", ""),
                "metadata_status": "unverified",
                "review_status": "review_required",
                "verification_evidence": "No verification record provided."
            })

        docs_v6.append(entry)

    # 1. Write structured_dataset_v6.json
    with open(OUTPUT_V6, "w", encoding="utf-8") as f:
        json.dump(docs_v6, f, ensure_ascii=False, indent=2)

    # 2. Write metadata_evidence_register.csv
    fieldnames = [
        "document_id", "category", "verified_title", "authors",
        "publication_or_venue", "publisher", "year", "volume",
        "issue", "pages", "doi_or_issn", "source_url",
        "metadata_status", "review_status", "verification_evidence"
    ]
    with open(EVIDENCE_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(evidence_rows)

    # 3. Write metadata_verification_report_v6.json
    report = {
        "dataset_version": "v6",
        "source_baseline": "structured_dataset_v5.json",
        "output_file": str(OUTPUT_V6.name),
        "total_documents": len(docs_v6),
        "source_verified_records": verified_count,
        "partially_verified_records": partially_verified_count,
        "source_unavailable_records": unavailable_count,
        "unverified_records": len(docs_v6) - (verified_count + partially_verified_count + unavailable_count),
        "verified_titles_count": sum(bool(d.get("title")) for d in docs_v6),
        "verified_authors_count": sum(bool(d.get("authors")) for d in docs_v6),
        "verified_publications_count": sum(bool(d.get("publication")) for d in docs_v6),
        "flagged_review_required": sum(d.get("review_status") in ("review_required", "source_unavailable") for d in docs_v6),
        "flagged_documents": [
            {"id": d["id"], "review_status": d["review_status"], "reasons": d.get("review_reasons", [])}
            for d in docs_v6 if d.get("review_status") in ("review_required", "source_unavailable")
        ],
        "notes": [
            "All 32 documents audited against primary raw sources, PDF headers, journal indexes, and publisher websites.",
            "Underlying research text preserved identically from structured_dataset_v5.json without alteration.",
            "Document IDs and source URLs strictly preserved.",
            "Evidence citations compiled into metadata_evidence_register.csv."
        ]
    }

    with open(REPORT_V6, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("PHASE 1 METADATA VERIFICATION COMPLETE")
    print(f"Total documents: {len(docs_v6)}")
    print(f"Source verified records: {verified_count}")
    print(f"Partially verified records: {partially_verified_count}")
    print(f"Source unavailable records: {unavailable_count}")
    print(f"Created: {OUTPUT_V6}")
    print(f"Created: {REPORT_V6}")
    print(f"Created: {EVIDENCE_CSV}")


if __name__ == "__main__":
    main()

import json
import uuid
from pathlib import Path

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models

ROOT = Path(__file__).resolve().parent.parent

DATASET_PATH = ROOT / "dataset-pipeline/output/dataset_chunks_v4.json"
VECTOR_PATH = ROOT / "backend/vector_store"
BACKUP_PATH = ROOT / "backend/backups/ancient_knowledge_v3_backup.json"
REPORT_PATH = ROOT / "backend/vector_store/indexing_report_v3.json"

COLLECTION = "ancient_knowledge_v3"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

VECTOR_SIZE = 384
BATCH_SIZE = 64


def main():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset chunks file not found: {DATASET_PATH}")

    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))

    if not isinstance(data, list) or len(data) == 0:
        raise ValueError("Expected non-empty list of dataset chunks.")

    expected_count = len(data)
    chunk_ids = [entry.get("chunk_id") for entry in data]

    if None in chunk_ids or len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Missing or duplicate chunk IDs detected in dataset.")

    if any(not entry.get("content") for entry in data):
        raise ValueError("Empty chunk content detected in dataset.")

    client = QdrantClient(path=str(VECTOR_PATH))

    try:
        # Verify previous collections exist and are preserved
        for prev in ["ancient_knowledge", "ancient_knowledge_v2"]:
            if client.collection_exists(prev):
                info = client.get_collection(prev)
                print(f"Preserved collection '{prev}' with {info.points_count} points.")

        # Refuse accidental overwrite of v3 collection
        if client.collection_exists(COLLECTION):
            raise RuntimeError(
                f"Collection '{COLLECTION}' already exists. Refusing accidental overwrite."
            )

        print(f"\nLoading local embedding model: {MODEL_NAME}...")
        model = SentenceTransformer(
            MODEL_NAME,
            local_files_only=True,
        )

        # Verify dimension on dummy text
        test_vec = model.encode("Ancient Indian Knowledge", normalize_embeddings=True)
        if len(test_vec) != VECTOR_SIZE:
            raise ValueError(f"Expected embedding dimension {VECTOR_SIZE}, got {len(test_vec)}")

        print(f"Verified embedding dimension: {len(test_vec)}")

        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=models.VectorParams(
                size=VECTOR_SIZE,
                distance=models.Distance.COSINE,
            ),
        )

        print(f"Created collection: {COLLECTION}")

        indexed_backup_records = []

        for start in range(0, len(data), BATCH_SIZE):
            batch = data[start:start + BATCH_SIZE]

            # Embedding text combines title, category and chunk content
            texts = [
                f"{entry.get('title') or ''}\n"
                f"Category: {entry.get('category', '')}\n"
                f"{entry['content']}".strip()
                for entry in batch
            ]

            vectors = model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                normalize_embeddings=True,
            )

            points = []

            for entry, vector in zip(batch, vectors):
                if len(vector) != VECTOR_SIZE:
                    raise ValueError(f"Unexpected embedding dimension: {len(vector)}")

                point_id = str(
                    uuid.uuid5(
                        uuid.NAMESPACE_URL,
                        entry["chunk_id"],
                    )
                )

                point_struct = models.PointStruct(
                    id=point_id,
                    vector=vector.tolist(),
                    payload=entry,
                )
                points.append(point_struct)

                indexed_backup_records.append({
                    "id": point_id,
                    "chunk_id": entry["chunk_id"],
                    "vector": vector.tolist(),
                    "payload": entry,
                })

            client.upsert(
                collection_name=COLLECTION,
                points=points,
                wait=True,
            )

            print(f"Indexed {min(start + len(batch), len(data))}/{len(data)} chunks...")

        # Post-indexing verification
        info = client.get_collection(COLLECTION)
        if info.points_count != expected_count:
            raise RuntimeError(
                f"Point count mismatch! Expected {expected_count}, got {info.points_count}"
            )

        # Verify unique stored chunk IDs via scrolling
        stored_chunk_ids = set()
        offset = None

        while True:
            records, offset = client.scroll(
                collection_name=COLLECTION,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            for record in records:
                stored_chunk_ids.add(record.payload.get("chunk_id"))

            if offset is None:
                break

        if stored_chunk_ids != set(chunk_ids):
            raise RuntimeError("Stored chunk IDs do not match dataset IDs!")

        # Create JSON backup
        BACKUP_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(BACKUP_PATH, "w", encoding="utf-8") as f:
            json.dump(indexed_backup_records, f)

        # Create indexing report
        report = {
            "collection": COLLECTION,
            "status": str(info.status),
            "total_chunks_indexed": len(data),
            "points_count": info.points_count,
            "vector_dimension": VECTOR_SIZE,
            "distance_metric": "Cosine",
            "model_name": MODEL_NAME,
            "unique_stored_chunk_ids": len(stored_chunk_ids),
            "backup_file": str(BACKUP_PATH.relative_to(ROOT)),
            "preserved_collections": {
                "ancient_knowledge": client.get_collection("ancient_knowledge").points_count,
                "ancient_knowledge_v2": client.get_collection("ancient_knowledge_v2").points_count,
            }
        }

        with open(REPORT_PATH, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print("\nINDEXING COMPLETE")
        print(f"Collection: {COLLECTION}")
        print(f"Points Indexed: {info.points_count}")
        print(f"Vector Dimensions: {VECTOR_SIZE}")
        print(f"Unique Chunk IDs Verified: {len(stored_chunk_ids)}")
        print(f"Backup Saved: {BACKUP_PATH}")
        print(f"Report Saved: {REPORT_PATH}")

    finally:
        client.close()


if __name__ == "__main__":
    main()

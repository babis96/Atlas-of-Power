"""Read-only search of the Atlas institutional milestones by institution name."""
import argparse
import json
from pathlib import Path
from name_normalization import normalize_name

COLLECTION = Path(__file__).resolve().parents[1] / "docs" / "institutional-milestones.json"

def search(collection, query):
    key = normalize_name(query)
    if not key:
        raise ValueError("An institution name is required")
    return [
        {**row, "sources": [collection["sources"][ref] for ref in row["source_refs"]]}
        for row in collection["records"] if normalize_name(row["institution"]) == key
    ]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--collection", type=Path, default=COLLECTION)
    args = parser.parse_args()
    print(json.dumps(search(json.loads(args.collection.read_text(encoding="utf-8")), args.name),
                     ensure_ascii=False, indent=2))

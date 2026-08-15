"""
ingest.py

Pulls dataset metadata and resource files from Peru's Plataforma Nacional de
Datos Abiertos (a CKAN instance) for the SIS newborn medication dataset.

CKAN exposes a public JSON API at /api/3/action/, no auth needed for public
datasets. package_show returns the dataset's full resource list (URLs,
formats, sizes, last-modified timestamps), which is what a scheduled job
would poll to detect new releases.

Usage:
    python src/ingest.py
"""

from pathlib import Path

import requests

CKAN_BASE = "https://www.datosabiertos.gob.pe/api/3/action"

# "Consumo de medicamentos en recien nacidos asegurados al SIS" -
# small (~27 MB), documented quarterly refresh, ships with a data dictionary.
DATASET_ID = "8ba31b84-a35e-4f9f-abf1-1bac0f08ffc6"

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# Only pull actual data + schema files, skip the .docx metadata writeup.
DOWNLOADABLE_FORMATS = {"zip", "xlsx", "csv"}


def get_package_metadata(dataset_id: str) -> dict:
    """Fetch full dataset metadata and resource list from the CKAN API."""
    resp = requests.get(f"{CKAN_BASE}/package_show", params={"id": dataset_id}, timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success"):
        raise RuntimeError(f"CKAN API returned an error: {payload}")
    return payload["result"]


def download_resource(url: str, dest: Path) -> Path:
    """Stream a resource file to disk without loading it fully into memory."""
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                f.write(chunk)
    return dest


def main() -> None:
    metadata = get_package_metadata(DATASET_ID)
    print(f"Dataset: {metadata['title']}")
    print(f"Last modified: {metadata['metadata_modified']}")
    print(f"Resources: {len(metadata['resources'])}")

    for resource in metadata["resources"]:
        fmt = resource["format"].lower().lstrip(".")
        name = resource["name"]
        url = resource["url"]
        size = resource.get("size", "unknown size")
        print(f"\n  [{fmt}] {name} ({size})")

        if fmt not in DOWNLOADABLE_FORMATS:
            print("    skipping (not a data or schema file)")
            continue

        filename = url.split("/")[-1]
        dest = RAW_DIR / filename
        if dest.exists():
            print(f"    already downloaded -> {dest}")
            continue

        print(f"    downloading -> {dest}")
        download_resource(url, dest)
        print(f"    done ({dest.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()

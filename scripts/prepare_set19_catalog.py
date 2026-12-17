"""Verify and index an explicitly pinned English Set 19 Data Dragon catalog.

This optional preparation script is the only new network operation. It does not
ship images, train a profile or establish a mobile screenshot's release.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from urllib.request import urlopen

from rollpilot.files import read_file, unique_object, write_new

VERSION = "16.24.1"
SOURCE = f"https://ddragon.leagueoflegends.com/cdn/{VERSION}/data/en_US/tft-champion.json"
SHA256 = "66c547d619290d5306d767fdf8c266873d1359fea9ec6c01c337aa313f29bf4f"
LIMIT = 2 * 1024 * 1024


def index(raw: bytes) -> dict:
    """Reject changed archives and retain champion variant IDs, not just names."""
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError("The archive differs from the reviewed Set 19 snapshot; review before updating.")
    doc = json.loads(raw, object_pairs_hook=unique_object)
    if doc["type"] != "tft-champion" or doc["version"] != VERSION or len(doc["data"]) != 94:
        raise ValueError("The Data Dragon export does not match the pinned version.")
    by_name: dict[str, list[str]] = {}
    champions = {}
    for key, entry in doc["data"].items():
        if key != entry["id"] or not key.startswith("DA_") or "19" not in key:
            raise ValueError("Unexpected champion ID.")
        for field in ("full", "icon"):
            value = entry["image"][field]
            if PurePosixPath(value).name != value or not value.endswith(".png") or "\\" in value:
                raise ValueError("Invalid image metadata.")
        by_name.setdefault(entry["name"], []).append(key)
        champions[key] = {field: entry[field] for field in ("name", "cost", "image")}
    return {
        "source": SOURCE, "sha256": SHA256, "archive_version": VERSION,
        "data_version": doc["version"], "set": 19, "locale": "en_US",
        "mobile_release": None, "by_name": by_name, "champions": champions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", action="store_true", help="Fetch the pinned Riot document once.")
    mode.add_argument("--source", type=Path, help="Use a local copy of the same JSON.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.download:
            with urlopen(SOURCE, timeout=15) as response:
                raw = response.read(LIMIT + 1)
        else:
            raw = read_file(args.source, limit=LIMIT)
        catalog = index(raw)
        write_new(args.output, (json.dumps(catalog, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(f"Verified {len(catalog['champions'])} IDs and {len(catalog['by_name'])} names. No mobile calibration implied.")


if __name__ == "__main__":
    main()

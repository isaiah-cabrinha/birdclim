"""One-time fix: shrink already-downloaded iNaturalist cache files.

Rewrites each file in data/raw/inat/ keeping only the fields the project uses,
and deletes any file that is corrupt (for example, half-written when the disk
filled up) so it re-downloads on the next run.

Run from the repo root:
    uv run python scripts/shrink_cache.py
"""

import json
from pathlib import Path

from birdclim.acquire import _write_json_atomic, slim_record

cache_dir = Path("data/raw/inat")
before = after = 0
shrunk = removed = 0

for tmp in cache_dir.glob("*.tmp"):
    tmp.unlink()

for f in sorted(cache_dir.glob("*.json")):
    size = f.stat().st_size
    before += size
    try:
        records = json.loads(f.read_text())
    except (json.JSONDecodeError, UnicodeDecodeError):
        f.unlink()
        removed += 1
        print(f"Removed corrupt file {f.name} (it will re-download)")
        continue
    _write_json_atomic(f, [slim_record(r) for r in records])
    after += f.stat().st_size
    shrunk += 1

print(f"Shrunk {shrunk} files, removed {removed} corrupt files")
print(f"Cache size: {before / 1e6:,.0f} MB -> {after / 1e6:,.0f} MB")
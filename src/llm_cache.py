# Quản lý Cache JSONL
import json
from pathlib import Path
from typing import Dict

def load_cache(cache_file_path: Path) -> Dict[str, dict]:
    cache = {}
    if not cache_file_path.exists():
        return cache
    with open(cache_file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    data = json.loads(line)
                    cache[str(data.get("review_id"))] = data
                except json.JSONDecodeError:
                    continue
    return cache

def append_to_cache(cache_file_path: Path, data: dict) -> None:
    cache_file_path.parent.mkdir(parents=True, exist_ok=True)
    with open(cache_file_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False) + "\n")
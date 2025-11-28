import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Optional


BASE_DIR = Path(__file__).resolve().parents[3]
BEHAVIOURS_PATH = BASE_DIR / "config" / "domain_behaviours.json"


@lru_cache(maxsize=1)
def _load_behaviours() -> Dict[str, Dict[str, str]]:
    if not BEHAVIOURS_PATH.exists():
        return {}
    with open(BEHAVIOURS_PATH, "r", encoding="utf-8") as f:
        rows = json.load(f)
    return {row["domain_id"]: row for row in rows}


class DomainBehavioursService:
    @classmethod
    def get_for_domain(cls, domain_id: str) -> Optional[Dict[str, Any]]:
        data = _load_behaviours()
        row = data.get(domain_id)
        if not row:
            return None
        return {
            "tactical_default": row.get("tactical_default"),
            "expert_pattern": row.get("expert_pattern"),
        }

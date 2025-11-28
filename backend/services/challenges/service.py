# backend/services/challenges/service.py
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional



PROJECT_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = PROJECT_ROOT / "config" / "challenge_keywords.json"


print("Challenge config path:", CONFIG_PATH)
@lru_cache(maxsize=1)
def _load_keywords() -> Dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    # Ensure structure is: id -> {label, keywords[]}
    return data or {}


class ChallengeClassifierService:
    """
    Classifies free-text 'current challenges' into a few buckets using
    simple keyword matching.

    Supports BOTH:
      - profile_data["challenges"] = [
            {"id": "ch_1", "text": "..."},
            {"id": "ch_2", "text": "..."},
        ]
      - profile_data["biggest_challenges"] = [
            "free text 1",
            "free text 2",
        ]

    Output:
      {
        "items": [
          {"id": "ch_1", "text": "...", "tags": ["strategic_leadership"]},
          ...
        ],
        "buckets": {
          "strategic_leadership": 2,
          "influence_and_presence": 1,
          "execution_mastery": 0
        },
        "primary_buckets": ["strategic_leadership", "influence_and_presence"]
      }
    """

    @classmethod
    def classify(cls, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        cfg = _load_keywords()

        # --- 1) Normalise input into a list of {"id", "text"} objects ---

        challenges_norm: List[Dict[str, Any]] = []

        # Case A: new structured field profile_data["challenges"]
        raw_ch = profile_data.get("challenges")
        if isinstance(raw_ch, list) and raw_ch:
            for idx, item in enumerate(raw_ch):
                # allow both dicts and raw strings
                if isinstance(item, dict):
                    text = (item.get("text") or "").strip()
                    if not text:
                        continue
                    ch_id = item.get("id") or f"ch_{idx+1}"
                    challenges_norm.append({"id": ch_id, "text": text})
                else:
                    # treat non-dict as raw text
                    text = str(item).strip()
                    if not text:
                        continue
                    challenges_norm.append(
                        {"id": f"ch_{idx+1}", "text": text}
                    )

        # Case B: legacy field profile_data["biggest_challenges"] = [str, ...]
        if not challenges_norm:
            legacy = profile_data.get("biggest_challenges") or []
            if isinstance(legacy, str):
                legacy = [legacy]
            if isinstance(legacy, list):
                for idx, line in enumerate(legacy):
                    text = str(line).strip()
                    if not text:
                        continue
                    challenges_norm.append(
                        {"id": f"legacy_{idx+1}", "text": text}
                    )

        # If still nothing, short-circuit with empty structure
        if not challenges_norm:
            return {
                "items": [],
                "buckets": {k: 0 for k in cfg.keys()},
                "primary_buckets": [],
            }

        # --- 2) Tag challenges & count buckets ---

        items: List[Dict[str, Any]] = []
        bucket_counts: Dict[str, int] = {k: 0 for k in cfg.keys()}

        for ch in challenges_norm:
            ch_id = ch["id"]
            text = ch["text"]
            lower = text.lower()
            tags: List[str] = []

            for bucket_id, bucket_cfg in cfg.items():
                keywords = bucket_cfg.get("keywords") or []
                for kw in keywords:
                    if kw.lower() in lower:
                        tags.append(bucket_id)
                        break  # only one hit per bucket

            for t in tags:
                bucket_counts[t] = bucket_counts.get(t, 0) + 1

            items.append(
                {
                    "id": ch_id,
                    "text": text,
                    "tags": tags,
                }
            )

        # --- 3) Derive primary buckets (top 1–2 non-zero) ---

        non_zero = [(bid, cnt) for bid, cnt in bucket_counts.items() if cnt > 0]
        non_zero.sort(key=lambda x: x[1], reverse=True)
        primary_buckets: List[str] = [bid for bid, _ in non_zero[:2]]

        return {
            "items": items,
            "buckets": bucket_counts,
            "primary_buckets": primary_buckets,
        }
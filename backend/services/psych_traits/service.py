from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict


BASE_DIR = Path(__file__).resolve().parents[3]  # up to project root
CONFIG_PATH = BASE_DIR / "config" / "psych_traits_descriptions.json"


class PsychTraitCopyService:
    @staticmethod
    @lru_cache(maxsize=1)
    def _load_config() -> Dict[str, Dict[str, str]]:
        if not CONFIG_PATH.exists():
            return {}
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            data = json.load(f)
        # normalise keys
        norm: Dict[str, Dict[str, str]] = {}
        for k, v in data.items():
            if not isinstance(v, dict):
                continue
            norm[k] = {kk.lower(): str(vv) for kk, vv in v.items()}
        return norm

    @classmethod
    def describe(cls, trait_id: str, level: str) -> str:
        """
        trait_id: e.g. 'learning_agility'
        level: 'high' | 'balanced' | 'caution'
        """
        cfg = cls._load_config()
        trait_key = (trait_id or "").strip()
        level_key = (level or "balanced").lower()

        # try specific trait + level
        if trait_key in cfg and level_key in cfg[trait_key]:
            return cfg[trait_key][level_key]

        # fall back to defaults
        defaults = cfg.get("_defaults", {})
        if level_key in defaults:
            return defaults[level_key]

        # absolute fallback
        if level_key == "high":
            return "This tendency shows up strongly in how you lead day to day."
        if level_key == "caution":
            return "This is an area where your default style can sometimes create friction."
        return "This tendency looks broadly balanced in your profile."

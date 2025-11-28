from dataclasses import dataclass
from typing import Any, Dict

import json
from pathlib import Path


CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "scoring_rules.json"


@dataclass
class DomainThresholds:
    strength: float
    develop: float


@dataclass
class TraitThresholds:
    high: float
    caution: float


@dataclass
class DomainWeights:
    likert_weight: float
    sjt_weight: float


@dataclass
class ScoringRules:
    domain_thresholds: DomainThresholds
    trait_thresholds: TraitThresholds
    domain_weights: DomainWeights
    raw_config: Dict[str, Any]


class ScoringRulesService:
    _cache: ScoringRules | None = None

    @classmethod
    def load(cls) -> ScoringRules:
        if cls._cache is not None:
            return cls._cache

        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        dt = data.get("domain_thresholds", {})
        tt = data.get("trait_thresholds", {})
        dw = data.get("domain_weights", {})

        rules = ScoringRules(
            domain_thresholds=DomainThresholds(
                strength=float(dt.get("strength", 4.0)),
                develop=float(dt.get("develop", 3.0)),
            ),
            trait_thresholds=TraitThresholds(
                high=float(tt.get("high", 4.0)),
                caution=float(tt.get("caution", 3.0)),
            ),
            domain_weights=DomainWeights(
                likert_weight=float(dw.get("likert_weight", 0.7)),
                sjt_weight=float(dw.get("sjt_weight", 0.3)),
            ),
            raw_config=data,
        )
        cls._cache = rules
        return rules

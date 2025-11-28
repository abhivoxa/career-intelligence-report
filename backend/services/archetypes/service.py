import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.services.scoring.rules_loader import ScoringRulesService


BASE_DIR = Path(__file__).resolve().parents[3]
ARCHETYPES_PATH = BASE_DIR / "config" / "archetypes.json"
LEADER_TWINS_PATH = BASE_DIR / "config" / "leader_twins.json"


@lru_cache(maxsize=1)
def _load_archetypes() -> List[Dict[str, Any]]:
    with open(ARCHETYPES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def _load_leader_twins() -> Dict[str, Dict[str, Any]]:
    with open(LEADER_TWINS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


class ArchetypeService:
    """
    Score-based, deterministic archetype matcher.
    - No LLM involvement.
    - No randomness.
    - Breaks ties by rule complexity.
    """

    @classmethod
    def determine_archetype(
        cls,
        domain_scores: Dict[str, float],
        trait_scores: Dict[str, float],
    ) -> Dict[str, Any]:

        archetypes = _load_archetypes()
        twins = _load_leader_twins()
        rules_cfg = ScoringRulesService.load()

        # Trait bands from scoring_rules.json
        high_thr = rules_cfg.trait_thresholds.high
        low_thr = rules_cfg.trait_thresholds.caution

        # Convert traits → levels
        trait_levels: Dict[str, str] = {}
        for t_id, score in trait_scores.items():
            if score is None:
                continue
            if score >= high_thr:
                trait_levels[t_id] = "high"
            elif score < low_thr:
                trait_levels[t_id] = "caution"
            else:
                trait_levels[t_id] = "balanced"

        best: Optional[Dict[str, Any]] = None
        best_score = float("-inf")

        for arch in archetypes:
            ruleset = arch.get("rules") or {}

            score, valid = cls._score_archetype_match(
                ruleset=ruleset,
                domain_scores=domain_scores,
                trait_levels=trait_levels,
                high_thr=high_thr,
                low_thr=low_thr,
            )

            if not valid:
                continue

            #optional priority from JSON(default 0)
            priority=float(arch.get("priority") or 0.0)
            total_score = score + .01 * priority


            if score > best_score:
                best_score = score
                best = arch

        # If nothing matches, fall back to a clean 'unclassified'
        if best is None:
            return {
                "id": "unclassified",
                "name": "Profile not classified yet",
                "description": (
                    "Your current pattern does not clearly match any configured archetype. "
                    "We’ll calibrate the rules as more data comes in."
                ),
                "leader_twin": None,
                "visual": {
                    "icon": "✨",
                    "bg_class": "bg-slate-600/30",
                    "accent_class": "text-slate-200",
                },
                "debug": {
                    "trait_levels": trait_levels,
                    "domain_scores": domain_scores,
                    "match_score": None,
                },
            }

        arch_id = best["id"]
        visual_cfg = best.get("visual") or {}

        raw_twin = twins.get(arch_id)
        if raw_twin:
            leader_twin = {
                "id": raw_twin.get("id"),
                "name": raw_twin.get("name"),
                "role": raw_twin.get("role") or raw_twin.get("title"),
                "description": raw_twin.get("description"),
                "bullets": raw_twin.get("bullets") or raw_twin.get("notes") or [],
            }
        else:
            leader_twin = {
                "id": "lt_unconfigured",
                "name": "Leader twin not configured",
                "role": None,
                "description": "No leader twin configured yet for this archetype.",
                "bullets": [],
            }

        return {
            "id": arch_id,
            "name": best.get("name"),
            "description": best.get("description"),
            "leader_twin": leader_twin,
            "visual": visual_cfg,
            "debug": {
                "trait_levels": trait_levels,
                "domain_scores": domain_scores,
                "match_score": best_score,
            },
        }


    @staticmethod
    def _score_archetype_match(
        ruleset: Dict[str, Any],
        domain_scores: Dict[str, float],
        trait_levels: Dict[str, str],
        high_thr: float,
        low_thr: float,
    ) -> tuple[float, bool]:
        """
        Returns: (score, valid)
        - If any min_domain_score fails → invalid
        - If any max_domain_score fails → invalid
        - Otherwise: score = weighted match of all rule components
        """

        score = 0.0

        min_domains: Dict[str, float] = ruleset.get("min_domain_scores") or {}
        max_domains: Dict[str, float] = ruleset.get("max_domain_scores") or {}
        high_traits: List[str] = ruleset.get("high_traits") or []
        low_traits: List[str] = ruleset.get("low_traits") or []

        # 1) Hard rule: all min domains must pass
        for d_id, threshold in min_domains.items():
            val = domain_scores.get(d_id)
            if val is None or val < float(threshold):
                return 0.0, False
            score += 3.0  # strong reward

        # 2) Hard rule: all max domains must be below threshold
        for d_id, threshold in max_domains.items():
            val = domain_scores.get(d_id)
            if val is None or val > float(threshold):
                return 0.0, False
            score += 1.0  # small reward for being safely under max

        # 3) Trait alignment (soft rules)
        for t in high_traits:
            lvl = trait_levels.get(t)
            if lvl == "high":
                score += 1.5
            else:
                score -= 0.5  # soft penalty

        for t in low_traits:
            lvl = trait_levels.get(t)
            if lvl == "caution":
                score += 1.5
            else:
                score -= 0.5  # soft penalty

        # 4) Slight bias to more specific rule sets (more rules = more credible)
        rule_complexity = len(min_domains) + len(max_domains) + \
                          len(high_traits) + len(low_traits)
        score += 0.1 * rule_complexity

        return score, True

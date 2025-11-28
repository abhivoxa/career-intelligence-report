# backend/services/roadmap/service.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from functools import lru_cache
import json
from pathlib import Path

from backend.core.config.settings import settings  # noqa: F401 (kept for future use)


# ---- Config loading helpers -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[3]  # project root "/"
CONFIG_DIR = BASE_DIR / "config"


def _load_json(name: str) -> Dict[str, Any]:
    """
    Small helper to load JSON configs from /config.
    We keep this central so path changes are easy later.
    """
    path = CONFIG_DIR / name
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=4)
def load_domain_groups() -> Dict[str, Any]:
    """
    Domain macro-clusters for roadmap (strategic_leadership, influence_and_presence, ...).
    Structure comes from config/domain_groups.json.
    """
    return _load_json("domain_groups.json")


@lru_cache(maxsize=4)
def load_challenge_keywords() -> Dict[str, Any]:
    """
    Keywords used to map free-text 'biggest challenges' to macro-clusters.
    """
    return _load_json("challenge_keywords.json")


@lru_cache(maxsize=4)
def load_roadmap_assets() -> Dict[str, Any]:
    """
    Roadmap assets: default objectives, micro-actions, projects, resources.
    """
    return _load_json("roadmap_assets.json")


# ---- Data shapes ------------------------------------------------------------

@dataclass
class MacroClusterScore:
    """
    Represents one macro leadership cluster (e.g. Strategic Leadership) with
    its averaged score and a challenge weight. This is used to rank priorities.
    """
    id: str
    label: str
    avg_score: Optional[float]
    challenge_weight: int


class RoadmapService:
    """
    Deterministic roadmap builder.

    Inputs:
      - domain_section: ReportGenerator's "domains" section. We rely on:
          * domains[].id, domains[].score
          * top_strength_domains / top_gap_domains (for levers/anti-patterns)
      - profile_data: AssessmentSession.profile_data (dict)
          * can include "biggest_challenges" as free text list (optional)
      - archetype: archetype dict from ArchetypeService (optional, reserved)

    Output shape (high-level):

    {
      "structure": { ... },                    # macro clusters, focus order, etc
      "trajectory_summary": None,             # filled by NarrativeService
      "priorities_ranked": [
        {"cluster_id": "...", "label": "...", "rationale": None},
        ...
      ],
      "horizons": {
        "short_term": {
          "cluster_id": "...",
          "label": "...",
          "objective": {...} or None,
          "micro_actions": [...],
          "project": {...} or None,
          "rituals": [...],
          "resources": [...],
          "narrative": None,   # LLM adds a 2–3 paragraph explanation
        },
        "mid_term": { ... },
        "long_term": { ... }
      },
      "micro_action_bank": [...],             # flattened list across clusters
      "strength_levers": [...],               # from top strength domains
      "anti_patterns": [...],                 # from top gap domains
      "future_identity": None,                # LLM creates identity snapshot

      # Legacy fields (kept for now so older frontends/tests don't explode):
      "short_term": None,
      "mid_term": None,
      "long_term": None,
    }
    """

    @classmethod
    def build(
        cls,
        domain_section: Dict[str, Any],
        profile_data: Dict[str, Any] | None,
        archetype: Dict[str, Any] | None = None,
    ) -> Dict[str, Any]:
        profile_data = profile_data or {}

        domain_groups_cfg = load_domain_groups()
        challenge_cfg = load_challenge_keywords()
        roadmap_assets = load_roadmap_assets()

        # ---- 1) Compute macro-cluster scores (average of domain scores) ----
        clusters: Dict[str, MacroClusterScore] = {}
        domain_entries: List[Dict[str, Any]] = domain_section.get("domains", [])

        # Map domain_id -> numeric score
        domain_scores_by_id: Dict[str, Optional[float]] = {
            d["id"]: d.get("score")
            for d in domain_entries
            if d.get("id") is not None
        }

        # Also build a reverse map: domain_id -> macro_cluster_id
        domain_to_cluster: Dict[str, str] = {}

        for cluster_id, cfg in domain_groups_cfg.items():
            label = cfg.get("label", cluster_id)
            domain_ids = cfg.get("domain_ids", [])
            vals: List[float] = []

            for d_id in domain_ids:
                score = domain_scores_by_id.get(d_id)
                if isinstance(score, (int, float)):
                    vals.append(float(score))
                # Map domain to cluster for later use (strength levers, etc.)
                domain_to_cluster[d_id] = cluster_id

            avg_score = sum(vals) / len(vals) if vals else None

            clusters[cluster_id] = MacroClusterScore(
                id=cluster_id,
                label=label,
                avg_score=avg_score,
                challenge_weight=0,
            )

        # ---- 2) Challenge weights from free-text "biggest_challenges" ----
        # NOTE: This is deliberately simple + deterministic.
        biggest_challenges = profile_data.get("biggest_challenges") or []
        if isinstance(biggest_challenges, str):
            # If frontend accidentally sends a single string, normalise to list
            biggest_challenges = [biggest_challenges]

        lowered_lines = [
            str(line).strip().lower()
            for line in biggest_challenges
            if str(line).strip()
        ]

        for cluster_id, cfg in challenge_cfg.items():
            kw_list = [k.lower() for k in cfg.get("keywords", [])]
            weight = 0
            for line in lowered_lines:
                if any(k in line for k in kw_list):
                    weight += 1
            if cluster_id in clusters:
                clusters[cluster_id].challenge_weight = weight

        # ---- 3) Decide focus order across macro clusters ------------------

        def score_tuple(c: MacroClusterScore) -> tuple:
            """
            Lower avg_score + higher challenge_weight = higher priority.
            None scores go to the end (treated as very high avg).
            """
            avg = c.avg_score if c.avg_score is not None else 99.0
            return (avg, -c.challenge_weight)

        sorted_clusters = sorted(clusters.values(), key=score_tuple)
        focus_order = [c.id for c in sorted_clusters]

        # Map horizons → cluster focus (0–6, 6–12, 12–18 months).
        # If fewer than 3 clusters exist, we cycle through.
        horizon_keys = ["short_term", "mid_term", "long_term"]
        focus_by_horizon: Dict[str, str] = {}
        for idx, h in enumerate(horizon_keys):
            if not sorted_clusters:
                break
            focus_by_horizon[h] = sorted_clusters[idx % len(sorted_clusters)].id

        # ---- 4) Build per-cluster horizon plans from roadmap_assets -------

        clusters_out: Dict[str, Any] = {}
        assets_clusters = roadmap_assets.get("clusters", {})

        # We also build a flattened micro-action bank as we go.
        micro_action_bank: List[Dict[str, Any]] = []

        for c_id, cluster_score in clusters.items():
            cfg_assets = assets_clusters.get(c_id, {})
            default_obj = cfg_assets.get("default_objectives", {})
            micro_actions = cfg_assets.get("micro_actions", []) or []
            projects = cfg_assets.get("projects", []) or []
            resources = cfg_assets.get("learning_resources", []) or []

            # Add micro-actions to global bank with cluster context
            for m in micro_actions:
                micro_action_bank.append(
                    {
                        "id": m.get("id"),
                        "label": m.get("label"),
                        "cluster_id": c_id,
                        "stretch_factor": m.get("stretch_factor"),
                    }
                )

            horizons_out: Dict[str, Any] = {}
            for h in horizon_keys:
                # Pick objective for this cluster / horizon
                obj_list = default_obj.get(h, []) or []
                objective = obj_list[0] if obj_list else None

                # Deterministic selection of assets; we can get fancier later.
                micro_subset = micro_actions[:2]  # 2 micro-actions per horizon
                project_subset = projects[:1]     # 1 project per horizon
                resource_subset = resources[:2]   # 2 resources per horizon

                # Simple "rituals" subset: just reuse the first micro-action
                rituals_subset = micro_actions[:1]

                horizons_out[h] = {
                    "objective": objective,
                    "micro_actions": micro_subset,
                    "project": project_subset[0] if project_subset else None,
                    "rituals": rituals_subset,
                    "resources": resource_subset,
                    "narrative": None,  # to be filled by NarrativeService
                }

            clusters_out[c_id] = {
                "id": cluster_score.id,
                "label": cluster_score.label,
                "avg_score": cluster_score.avg_score,
                "challenge_weight": cluster_score.challenge_weight,
                "horizons": horizons_out,
            }

        # This structure is kept for any other consumers + LLM context.
        roadmap_structure = {
            "focus_order": focus_order,
            "focus_by_horizon": focus_by_horizon,
            "clusters": clusters_out,
        }

        # ---- 5) Build priorities_ranked list --------------------------------

        priorities_ranked: List[Dict[str, Any]] = []
        for rank, c_id in enumerate(focus_order, start=1):
            c = clusters_out.get(c_id)
            if not c:
                continue
            priorities_ranked.append(
                {
                    "rank": rank,
                    "cluster_id": c_id,
                    "label": c.get("label", c_id),
                    "avg_score": c.get("avg_score"),
                    "challenge_weight": c.get("challenge_weight", 0),
                    # LLM will fill rationale later
                    "rationale": None,
                }
            )

        # ---- 6) Build horizon-level plans (short / mid / long) -------------

        horizons: Dict[str, Any] = {}
        for h in horizon_keys:
            cluster_id = focus_by_horizon.get(h)
            cluster_cfg = clusters_out.get(cluster_id) if cluster_id else None
            cluster_label = (
                cluster_cfg.get("label", cluster_id)
                if cluster_cfg and cluster_id
                else None
            )
            horizon_cfg = (
                cluster_cfg.get("horizons", {}).get(h)
                if cluster_cfg
                else None
            ) or {}

            horizons[h] = {
                "cluster_id": cluster_id,
                "label": cluster_label,
                "objective": horizon_cfg.get("objective"),
                "micro_actions": horizon_cfg.get("micro_actions", []),
                "project": horizon_cfg.get("project"),
                "rituals": horizon_cfg.get("rituals", []),
                "resources": horizon_cfg.get("resources", []),
                # Narrative summary for the horizon (LLM-generated later)
                "narrative": horizon_cfg.get("narrative"),
            }

        # ---- 7) Build strength_levers and anti_patterns --------------------

        top_strength_domains = domain_section.get("top_strength_domains", []) or []
        top_gap_domains = domain_section.get("top_gap_domains", []) or []

        strength_levers: List[Dict[str, Any]] = []
        for s in top_strength_domains:
            d_id = s.get("id")
            strength_levers.append(
                {
                    "id": d_id,
                    "label": s.get("name", d_id),
                    "cluster_id": domain_to_cluster.get(d_id),
                    # LLM will fill this description in NarrativeService
                    "description": None,
                }
            )

        anti_patterns: List[Dict[str, Any]] = []
        for g in top_gap_domains:
            d_id = g.get("id")
            anti_patterns.append(
                {
                    "id": d_id,
                    "label": g.get("name", d_id),
                    "cluster_id": domain_to_cluster.get(d_id),
                    # LLM will fill this description in NarrativeService
                    "description": None,
                }
            )

        # ---- 8) Final roadmap object ---------------------------------------

        roadmap = {
            "structure": roadmap_structure,
            "trajectory_summary": None,      # LLM text
            "priorities_ranked": priorities_ranked,
            "horizons": horizons,
            "micro_action_bank": micro_action_bank,
            "strength_levers": strength_levers,
            "anti_patterns": anti_patterns,
            "future_identity": None,        # LLM text

            # Backwards-compatible placeholders (no longer used in UI)
            "short_term": None,
            "mid_term": None,
            "long_term": None,
        }

        return roadmap

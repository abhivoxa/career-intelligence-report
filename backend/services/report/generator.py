from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from uuid import UUID

from sqlalchemy.orm import Session, selectinload

from backend.core.database.session import SessionLocal
from backend.models.assessment import AssessmentSession, SessionScore
from backend.models.user import User
from backend.services.questionnaire.loader import QuestionnaireService
from backend.services.scoring.rules_loader import ScoringRulesService
from backend.services.scoring.session_scoring_service import SessionScoringService
from backend.services.market_position.service import MarketPositionService
from backend.services.archetypes.service import ArchetypeService
from backend.services.domain_behaviours.service import DomainBehavioursService
from backend.services.psych_map.service import PsychMapService
from backend.services.psych_traits.service import PsychTraitCopyService
from backend.services.roadmap.service import RoadmapService
from backend.services.domain_groups.loader import load_domain_groups
from backend.services.challenges.service import ChallengeClassifierService






class ReportGenerator:
    """
    Builds a JSON-friendly dict representing the Career Intelligence Report
    for a given assessment session.
    """

    @classmethod
    def build_report(cls, db: Session, session_id: UUID) -> Dict[str, Any]:
        # 1. Ensure scores exist for this session
        existing_scores = (
            db.query(SessionScore)
            .filter(SessionScore.session_id == session_id)
            .first()
        )
        if existing_scores is None:
            # Compute and persist scores
            SessionScoringService.save_scores_for_session(db, session_id)

        # 2. Load session with user
        session: AssessmentSession | None = (
            db.query(AssessmentSession)
            .options(selectinload(AssessmentSession.user))
            .filter(AssessmentSession.id == session_id)
            .one_or_none()
        )

        if session is None:
            raise ValueError(f"AssessmentSession {session_id} not found")

        # 3. Load all scores for this session
        scores: List[SessionScore] = (
            db.query(SessionScore)
            .filter(SessionScore.session_id == session_id)
            .all()
        )

        # Organise scores by type
        domain_scores: Dict[str, Any] = {}
        subdomain_scores: Dict[str, Dict[str, Any]] = {}
        sjt_dimension_scores: Dict[str, float] = {}
        sjt_scenario_scores: Dict[str, float] = {}
        trait_scores: Dict[str, float] = {}
        overall_score: float | None = None

        for s in scores:
            if s.score_type == "domain":
                meta = s.metadata_json or {}
                domain_scores[s.key] = {
                    "final": s.value,
                    "likert": meta.get("likert_score"),
                    "sjt": meta.get("sjt_score"),
                }
                
            elif s.score_type == "subdomain":
                subdomain_scores[s.key] = {
                    "domain_id": s.metadata_json.get("domain_id") if s.metadata_json else None,
                    "subdomain_id": s.metadata_json.get("subdomain_id") if s.metadata_json else None,
                    "score": s.value,
                }
            elif s.score_type == "overall" and s.key == "overall_score":
                overall_score = s.value
            elif s.score_type == "sjt_dimension":
                sjt_dimension_scores[s.key] = s.value
            elif s.score_type == "sjt_scenario":
                sjt_scenario_scores[s.key] = s.value
            elif s.score_type == "trait":
                trait_scores[s.key] = s.value

        # 4. Load questionnaire + scoring rules
        questionnaire = QuestionnaireService.load()
        rules = ScoringRulesService.load()

        # Thresholds used to tag strengths vs development areas
        th_strength = rules.domain_thresholds.strength
        th_develop = rules.domain_thresholds.develop
        th_high_trait = rules.trait_thresholds.high
        th_caution_trait = rules.trait_thresholds.caution

        trait_labels = {
            "action_orientation": "Action Orientation",
            "risk_tolerance": "Risk Tolerance",
            "learning_agility": "Learning Agility",
            "collaborative_style": "Collaborative Style",
        }


        # 5. Build metadata section
        metadata = {
            "version": questionnaire.metadata.get("version", "v1"),
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "session_id": str(session_id),
        }

        # 6. Build profile section
        # For now, profile_data is free-form JSON stored on AssessmentSession.
        # Later, we'll standardise this schema.
        profile_data = session.profile_data or {}
        profile = {
            "user_id": str(session.user_id) if session.user_id else None,
            "email": session.user.email if session.user and session.user.email else None,
            "created_at": session.created_at.isoformat() + "Z",
            "completed_at": session.completed_at.isoformat() + "Z" if session.completed_at else None,
            "profile_data": session.profile_data or {},
        }
        # 6b. Classify free-text challenges (optional, safe if none)
        challenges_summary = ChallengeClassifierService.classify(profile_data)


        # 7. Build domains section with classifications
        domain_entries: List[Dict[str, Any]] = []
        strengths: List[str] = []
        develop_areas: List[str] = []
        gap_areas: List[str] = []

        # We assume 1–5 scoring; normalise to 0–1 for sliders
        def normalise(score: float | None) -> float | None:
            if score is None:
                return None
            return max(0.0, min(1.0, (score - 1.0) / 4.0))

        # Build faster lookup of subdomains by (domain_id, subdomain_id)
        subdomains_by_pair: Dict[tuple, Dict[str, Any]] = {}
        for key, val in subdomain_scores.items():
            d_id = val["domain_id"]
            sd_id = val["subdomain_id"]
            subdomains_by_pair[(d_id, sd_id)] = val

        for domain in questionnaire.domains:
            d_id = domain.id
            d_entry = domain_scores.get(d_id)
            d_score = d_entry["final"] if isinstance(d_entry, dict) else d_entry

            # ---- domain classification ----
            if d_score is None:
                classification = "not_enough_data"
            elif d_score >= th_strength:
                classification = "strength"
                strengths.append(d_id)
            elif d_score >= th_develop:
                classification = "develop"
                develop_areas.append(d_id)
            else:
                classification = "priority_gap"
                gap_areas.append(d_id)

            # ---- subdomains: score + classification + visual slider ----
            subdomain_entries: List[Dict[str, Any]] = []
            for sd in domain.subdomains:
                val = subdomains_by_pair.get((d_id, sd.id))
                sd_score = val["score"] if val else None

                if sd_score is None:
                    sd_class = "not_enough_data"
                elif sd_score >= th_strength:
                    sd_class = "strength"
                elif sd_score >= th_develop:
                    sd_class = "develop"
                else:
                    sd_class = "priority_gap"

                subdomain_entries.append(
                    {
                        "id": sd.id,
                        "name": sd.name,
                        "description": sd.description,
                        "score": sd_score,
                        "classification": sd_class,
                        "visual": {
                            "slider": normalise(sd_score),
                        },
                    }
                )

            # ---- domain behaviours: tactical vs expert (from config) ----
            behaviours = DomainBehavioursService.get_for_domain(d_id)

            domain_entries.append(
                {
                    "id": d_id,
                    "name": domain.name,
                    "description": domain.description,
                    "score": d_score,
                    "components": {
                        "likert": d_entry.get("likert") if isinstance(d_entry, dict) else None,
                        "sjt": d_entry.get("sjt") if isinstance(d_entry, dict) else None,
                    },
                    "classification": classification,
                    "visual": {
                        "slider": normalise(d_score),
                    },
                    "behaviours": behaviours,  # tactical_default / expert_pattern
                    "subdomains": subdomain_entries,
                    # Placeholder for LLM narrative to fill later
                    "narrative": None,
                }
            )
        
        # Identify top strengths and top gaps by score (for narrative + UI)
        # We still keep classification arrays (strengths / development_areas / priority_gaps)
        # for tags and colours in the UI, but the cards use pure ranking.

        scored_domains = [
            d for d in domain_entries
            if isinstance(d.get("score"), (int, float))
        ]

        # No valid scores → leave both lists empty
        if not scored_domains:
            top_strength_domains: List[Dict[str, Any]] = []
            top_gap_domains: List[Dict[str, Any]] = []
        else:
            # Sort by score DESC for strengths
            sorted_desc = sorted(
                scored_domains,
                key=lambda d: d["score"],   # type: ignore[arg-type]
                reverse=True,
            )

            # --- Top 3 strengths by score ---
            top_strength_list = sorted_desc[:3]
            used_ids = {d["id"] for d in top_strength_list}

            # Sort by score ASC for gaps
            sorted_asc = list(reversed(sorted_desc))

            # --- Bottom 3 gaps by score, excluding anything already in top strengths ---
            top_gap_list: List[Dict[str, Any]] = []
            for d in sorted_asc:
                if d["id"] in used_ids:
                    continue
                top_gap_list.append(d)
                if len(top_gap_list) >= 3:
                    break

            top_strength_domains = [
                {"id": d["id"], "name": d["name"]} for d in top_strength_list
            ]
            top_gap_domains = [
                {"id": d["id"], "name": d["name"]} for d in top_gap_list
            ]

        # --- Aggregate into macro domain groups for roadmap / narrative ---
        group_entries: Dict[str, Any] = {}

        # Fast lookup domain_id -> score
        score_by_dom_id = {
            d["id"]: d.get("score")
            for d in domain_entries
            if d.get("id") is not None
        }

        # Load macro-groups config if you have it via loader
        try:
            domain_groups_cfg = load_domain_groups()
            macro_groups = domain_groups_cfg.groups
        except Exception:
            # Fallback: no macro groups configured
            macro_groups = {}

        for g_id, group in macro_groups.items():
            dom_ids = group.domains
            group_scores = [
                score_by_dom_id.get(did)
                for did in dom_ids
                if isinstance(score_by_dom_id.get(did), (int, float))
            ]

            if group_scores:
                avg_score = sum(group_scores) / len(group_scores)
            else:
                avg_score = None

            if avg_score is None:
                g_class = "not_enough_data"
            elif avg_score >= th_strength:
                g_class = "strength"
            elif avg_score >= th_develop:
                g_class = "develop"
            else:
                g_class = "priority_gap"

            group_entries[g_id] = {
                "id": g_id,
                "name": group.name,
                "domain_ids": dom_ids,
                "average_score": avg_score,
                "classification": g_class,
            }

        # --- Weight macro groups by challenge buckets ---
        bucket_counts = challenges_summary.get("buckets", {}) or {}

        # Map challenge buckets -> macro groups
        bucket_to_group = {
            "strategic_leadership": "strategy_business",
            "influence_and_presence": "people_influence",
            "execution_mastery": "execution_delivery",
        }

        for g_id, entry in group_entries.items():
            challenge_weight = 0
            for bucket_id, count in bucket_counts.items():
                mapped_gid = bucket_to_group.get(bucket_id)
                if mapped_gid == g_id:
                    challenge_weight += count

            entry["challenge_weight"] = challenge_weight

            avg = entry.get("average_score")
            if isinstance(avg, (int, float)):
                # Higher risk if score is lower
                risk_component = 5.0 - float(avg)
            else:
                # Neutral if no data
                risk_component = 0.0

            # Tune these weights later if needed
            priority_score = risk_component + 0.7 * challenge_weight
            entry["priority_score"] = priority_score

        # Establish a focus order (highest priority first)
        sorted_groups = sorted(
            group_entries.values(),
            key=lambda g: g.get("priority_score") or 0.0,
            reverse=True,
        )
        group_focus_order = [g["id"] for g in sorted_groups]


        domain_section = {
            "overall_score": overall_score,
            "domains": domain_entries,
            "strengths": strengths,
            "development_areas": develop_areas,
            "priority_gaps": gap_areas,
            "top_strength_domains": top_strength_domains,
            "top_gap_domains": top_gap_domains,
            "groups": group_entries,
            "group_focus_order": group_focus_order,
        }

        # 8. Psychographics section
        # Use same thresholds for now; you can add specific trait thresholds later if needed.
        trait_entries: List[Dict[str, Any]] = []
        high_traits: List[str] = []
        low_traits: List[str] = []

        for trait_id, score in trait_scores.items():
            if score is None:
                continue

            if score >= th_high_trait:
                level = "high"
                high_traits.append(trait_id)
            elif score < th_caution_trait:
                level = "caution"
                low_traits.append(trait_id)
            else:
                level = "balanced"

            description = PsychTraitCopyService.describe(trait_id, level)

            trait_entries.append(
                {
                    "id": trait_id,
                    "name": trait_labels.get(trait_id, trait_id),
                    "score": score,
                    "level": level,
                    "description": description,
                }
            )

        psychographics = {
            "traits": trait_entries,
            "patterns": None,  # narrative filled by NarrativeService
        }
        # Compute 2x2 psychographic map for frontend visuals
        psych_map = PsychMapService.compute(trait_scores=trait_scores)
        psychographics["map"] = psych_map



        # 9. SJT behavior section
        sjt_section = {
            "dimensions": [
                {
                    "id": dim_id,
                    "score": score,
                    # future: classification & narrative
                }
                for dim_id, score in sjt_dimension_scores.items()
            ],
            "scenarios": [
                {
                    "id": scenario_id,
                    "score": score,
                }
                for scenario_id, score in sjt_scenario_scores.items()
            ],
            # Placeholder: high-level behavioral narrative
            "summary": None,
        }

        # 10. Market position section
        # Use raw profile fields (company, education, bands) and let
        # MarketPositionService compute tiers + platform_strength.
        mp_scores = MarketPositionService.compute_from_profile(profile_data)

        market_position = {
            "enabled":False, # key flag for frontend and LLM
            "raw_factors": {
                "current_company_name": profile_data.get("current_company_name"),
                "education_institution": profile_data.get("education_institution"),
                "locale": profile_data.get("locale"),
                "achievements_band": profile_data.get("achievements_band"),
                "network_strength_band": profile_data.get("network_strength_band"),
            },
            "scores": mp_scores,
            "summary": None,  # Narrative filled by NarrativeService / LLM
        }


        # 11. Archetype section (deterministic mapping)
        # Prepare domain scores as simple dict of id -> final score
        numeric_domain_scores = {
            d_id: (entry["final"] if isinstance(entry, dict) else entry)
            for d_id, entry in domain_scores.items()
            if (entry is not None and (isinstance(entry, dict) and entry.get("final") is not None))
        }

        archetype = ArchetypeService.determine_archetype(
            domain_scores=numeric_domain_scores,
            trait_scores=trait_scores,
        )

        # 12. Roadmap engine (deterministic structure + placeholders for narrative)
        roadmap = RoadmapService.build(
            domain_section=domain_section,
            profile_data=profile.get("profile_data") or {},
            archetype=archetype,
        )


        # 13. Overall summary narrative placeholder
        overall_summary = None

        # 14. Assemble final report object
        report = {
            "metadata": metadata,
            "profile": profile,
            "domains": domain_section,
            "psychographics": psychographics,
            "sjt": sjt_section,
            "market_position": market_position,
            "archetype": archetype,
            "roadmap": roadmap,
            "summary": overall_summary,
            "challenges": challenges_summary,
        }

        return report

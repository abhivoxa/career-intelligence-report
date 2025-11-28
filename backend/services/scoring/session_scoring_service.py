from typing import Any, Dict

from sqlalchemy.orm import Session, selectinload

from backend.models.assessment import AssessmentSession, QuestionResponse
from backend.services.questionnaire.loader import QuestionnaireService
from backend.services.scoring.rules_loader import ScoringRulesService
from backend.services.scoring.engine import ScoringEngine


class SessionScoringService:
    """
    DB-aware service that:
    - Loads responses for a given assessment session
    - Converts them into the in-memory format expected by ScoringEngine
    - Returns a deterministic scores dict
    """

    @classmethod
    def score_session(cls, db: Session, session_id) -> Dict[str, Any]:
        # Load session with responses
        session: AssessmentSession | None = (
            db.query(AssessmentSession)
            .options(selectinload(AssessmentSession.responses))
            .filter(AssessmentSession.id == session_id)
            .one_or_none()
        )

        if session is None:
            raise ValueError(f"AssessmentSession {session_id} not found")

        # Build response dicts for the scoring engine
        likert_responses: Dict[str, float] = {}
        sjt_responses: Dict[str, Dict[str, int]] = {}

        for resp in session.responses:
            # We expect response_json to be structured like:
            # - likert/psychometric: {"value": 1-5}
            # - sjt: {"ranks": {"A": 1, "B": 2, ...}}
            if resp.response_type in ("likert", "psychometric"):
                value = resp.response_json.get("value")
                if value is None:
                    continue
                likert_responses[resp.question_id] = float(value)

            elif resp.response_type == "sjt":
                ranks = resp.response_json.get("ranks")
                if not isinstance(ranks, dict):
                    continue
                # Enforce int ranks
                sjt_responses[resp.question_id] = {
                    opt_id: int(rank) for opt_id, rank in ranks.items()
                }

            else:
                # Unknown type: ignore for now
                continue

        # Load questionnaire + scoring rules
        questionnaire = QuestionnaireService.load()
        rules = ScoringRulesService.load()

        engine = ScoringEngine(questionnaire, rules)
        scores = engine.score_all(
            likert_responses=likert_responses,
            sjt_responses=sjt_responses,
        )

        return scores

    @classmethod
    def save_scores_for_session(cls, db: Session, session_id) -> None:
        """
        Computes scores for a given session_id and persists them into session_scores table.
        Any existing scores for the session are deleted and replaced.

        Now stores:
        - domain (final combined score per blueprint)
        - subdomain (Likert-based)
        - overall (Likert-based)
        - sjt_scenario
        - sjt_dimension
        """
        from backend.models.assessment import SessionScore  # local import to avoid circular deps

        # 1. Compute scores in-memory
        scores = cls.score_session(db, session_id)

        # 2. Delete any old scores for this session
        db.query(SessionScore).filter(SessionScore.session_id == session_id).delete()

        likert_scores = scores["likert_psychometric"]
        sjt_scores = scores["sjt"]
        domain_final = scores.get("domain_final", {})

        # 3. Insert domain scores (final)
        for domain_id, d in domain_final.items():
            db.add(SessionScore(
                session_id=session_id,
                score_type="domain",
                key=domain_id,
                value=float(d["final"]),
                metadata_json={
                    "likert_score": d["likert"],
                    "sjt_score": d["sjt"],
                },
            ))

        # 4. Subdomains (Likert-based as before)
        for key, sd in likert_scores["subdomains"].items():
            db.add(SessionScore(
                session_id=session_id,
                score_type="subdomain",
                key=key,
                value=float(sd["score"]),
                metadata_json={
                    "domain_id": sd["domain_id"],
                    "subdomain_id": sd["subdomain_id"]
                },
            ))

        # 5. Overall Likert-only score
        if likert_scores["overall"] is not None:
            db.add(SessionScore(
                session_id=session_id,
                score_type="overall",
                key="overall_score",
                value=float(likert_scores["overall"]),
                metadata_json=None,
            ))

        # 6. Trait scores
        for trait_id, t in likert_scores.get("traits", {}).items():
            db.add(SessionScore(
                session_id=session_id,
                score_type="trait",
                key=trait_id,
                value=float(t["score"]),
                metadata_json=None,
            ))

        # 7. Insert SJT scenario + dimension scores
        # Scenario-level SJT (scaled 1–5)
        for scenario_id, val in sjt_scores["scenarios"].items():
            db.add(SessionScore(
                session_id=session_id,
                score_type="sjt_scenario",
                key=scenario_id,
                value=float(val),
                metadata_json=None,
            ))

        # Dimension-level SJT (scaled 1–5)
        for dim_id, val in sjt_scores["dimensions"].items():
            db.add(SessionScore(
                session_id=session_id,
                score_type="sjt_dimension",
                key=dim_id,
                value=float(val),
                metadata_json=None,
            ))

        db.commit()

import random
import uuid

from backend.core.database.session import SessionLocal
from backend.models.user import User
from backend.models.assessment import AssessmentSession, QuestionResponse
from backend.services.questionnaire.loader import QuestionnaireService
from backend.services.scoring.session_scoring_service import SessionScoringService
from backend.services.report.generator import ReportGenerator
from backend.services.narrative.service import NarrativeService


# ----------------------------
# Helpers
# ----------------------------

def rnd(items):
    return random.choice(items)

def rnd_band():
    return random.choice(["low", "medium", "high"])

def rnd_locale():
    return random.choice(["india", "us", "global"])

def rnd_company():
    return rnd([
        "Google", "McKinsey & Company", "Accenture", "Zoho",
        "HUL", "Infosys", "Regional SME", "Series A SaaS startup"
    ])

def rnd_education():
    return rnd([
        "IIM Bangalore",
        "IIT Delhi",
        "ISB Hyderabad",
        "NMIMS Mumbai",
        "Symbiosis",
        "UC Berkeley",
        "Local University"
    ])


# ----------------------------
# MAIN
# ----------------------------

def main():
    db = SessionLocal()
    try:
        # 1) Test user
        email = "random_test@example.com"
        user = db.query(User).filter(User.email == email).one_or_none()
        if not user:
            user = User(email=email)
            db.add(user)
            db.flush()

        # ---------------------------------------
        # 2) Modern, pipeline-correct profile_data
        # ---------------------------------------

        challenge_pool = [
            "Influencing cross-functional teams",
            "Balancing strategy vs operations",
            "Managing upward expectations",
            "Driving consistent execution",
            "Handling stakeholder conflict",
            "Maintaining focus under pressure",
        ]

        challenges_structured = [
            {
                "id": f"ch_{i+1}",
                "text": text
            }
            for i, text in enumerate(random.sample(challenge_pool, 3))
        ]

        profile_data = {
            "full_name": "Random Test User",
            "email": email,

            # --- Core role info ---
            "current_role_title": rnd([
                "Analyst", "Manager", "Senior Manager", "Director"
            ]),
            "current_company_name": rnd_company(),
            "education_institution": rnd_education(),
            "locale": rnd_locale(),

            # --- Career experience ---
            "years_experience_band": rnd(["0_3", "3_7", "7_12", "12_20", "20_plus"]),
            "management_level": rnd(["ic", "team_lead", "manager_of_managers", "function_head"]),
            "primary_function": rnd([
                "product_tech", "sales_bd", "ops_delivery",
                "strategy_pmo", "hr_people", "finance_legal"
            ]),

            # --- Aspirations (used in roadmap logic) ---
            "target_role_title": rnd(["Senior Manager", "Director", "VP", "Head of Function"]),
            "aspiration_track": rnd(["climb_corporate", "expert_leadership", "portfolio_career"]),

            # --- Market position inputs ---
            "achievements_band": rnd_band(),
            "network_strength_band": rnd_band(),

            # --- User-entered challenges ---
            "challenges": challenges_structured,

            # --- Narrative support fields ---
            "free_text_obstacle": "Keeping focus under uncertainty.",
            "proudest_achievement": "Delivered a strategic program last year with cross-org alignment.",
        }

        # ---------------------------------------
        # 3) Create assessment session
        # ---------------------------------------
        session = AssessmentSession(
            user_id=user.id,
            status="in_progress",
            profile_data=profile_data,
        )
        db.add(session)
        db.flush()
        print(f"Created session_id: {session.id}")

        # ---------------------------------------
        # 4) Likert + Psychometric responses
        # ---------------------------------------
        questionnaire = QuestionnaireService.load()
        likert_meta = questionnaire.metadata.get("likert_scale", {})
        likert_min = likert_meta.get("min", 1)
        likert_max = likert_meta.get("max", 5)

        for q in questionnaire.questions:
            val = random.randint(likert_min, likert_max)
            db.add(
                QuestionResponse(
                    session_id=session.id,
                    question_id=q.id,
                    response_type=q.type,
                    response_json={"value": val},
                )
            )

        # ---------------------------------------
        # 5) SJT responses
        # ---------------------------------------
        for s in questionnaire.sjt:
            option_ids = [opt.id for opt in s.options]
            ranks = list(range(1, len(option_ids) + 1))
            random.shuffle(ranks)
            ranks_dict = {opt_id: rank for opt_id, rank in zip(option_ids, ranks)}

            db.add(
                QuestionResponse(
                    session_id=session.id,
                    question_id=s.id,
                    response_type="sjt",
                    response_json={"ranks": ranks_dict},
                )
            )

        # ---------------------------------------
        # 6) Complete session + scoring
        # ---------------------------------------
        session.status = "completed"
        db.commit()
        db.refresh(session)

        SessionScoringService.save_scores_for_session(db, session.id)

        # ---------------------------------------
        # 7) Report generation + LLM narratives
        # ---------------------------------------
        base_report = ReportGenerator.build_report(db, session.id)
        full_report = NarrativeService.enrich_report(base_report)

        # ---------------------------------------
        # 8) Debug prints
        # ---------------------------------------
        print("\n=== Summary ===")
        print(full_report.get("summary", ""))

        print("\n=== Market Position ===")
        print(full_report.get("market_position", {}))

        print("\n=== Domain Scores ===")
        for d in full_report["domains"]["domains"]:
            print(d["name"], "=>", round(d["score"], 2), "|", d["classification"])

        print("\n=== Priorities ===")
        for p in full_report["roadmap"]["priorities_ranked"]:
            print(f"{p['rank']}. {p['label']}")

        print("\n=== SJT Dimensions ===")
        for d in full_report["sjt"]["dimensions"]:
            print(d["id"], "->", d["score"])

    finally:
        db.close()
        print("\nDB session closed.")


if __name__ == "__main__":
    main()

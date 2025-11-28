from backend.services.questionnaire.loader import QuestionnaireService
from backend.services.scoring.rules_loader import ScoringRulesService
from backend.services.scoring.engine import ScoringEngine


def main():
    questionnaire = QuestionnaireService.load()
    rules = ScoringRulesService.load()

    engine = ScoringEngine(questionnaire, rules)

    # Fake Likert/psychometric responses
    likert_responses = {
        "Q1": 4,  # normal
        "Q2": 2,  # reverse-coded psychometric
    }

    # Fake SJT responses: user ranks all options, but we only care about rank 1
    sjt_responses = {
        "SJT1": {
            "A": 1,
            "B": 2,
            "C": 3,
            "D": 4,
        }
    }

    result = engine.score_all(likert_responses, sjt_responses)

    print("=== Likert/Psychometric Scores ===")
    print(result["likert_psychometric"])

    print("=== SJT Scores ===")
    print(result["sjt"])


if __name__ == "__main__":
    main()

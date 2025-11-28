from fastapi import APIRouter

from backend.services.questionnaire.loader import QuestionnaireService

router = APIRouter()

@router.get("/questionnaire")
def get_questionnaire():
    """
    Returns full questionnaire (domains, items, SJT) from config.
    """
    q = QuestionnaireService.load()
    return q

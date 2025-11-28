from typing import List, Dict, Optional, Literal, Any
from pydantic import BaseModel


class Subdomain(BaseModel):
    id: str
    name: str
    description: Optional[str] = None


class Domain(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    subdomains: List[Subdomain] = []


class Question(BaseModel):
    id: str
    domain_id: str
    subdomain_id: str
    text: str
    type: Literal["likert", "psychometric"]  # we can extend later if needed
    reverse: bool = False
    weight: float = 1.0
    trait_id: Optional[str] = None  # NEW



class SJTOption(BaseModel):
    id: str
    text: str
    # numeric ranks from blueprint, lower = better
    expert_rank: int


class SJTScenario(BaseModel):
    id: str
    prompt: str
    dimension_id: Optional[str] = None  # e.g., which competency this SJT maps to
    options: List[SJTOption]

    # Blueprint v21: optional expert ranking + weights per scenario
    expert_ranking: Optional[List[str]] = None
    weights: Optional[Dict[str, float]] = None


class Questionnaire(BaseModel):
    metadata: Dict[str, Any]
    domains: List[Domain]
    questions: List[Question]
    sjt: List[SJTScenario]

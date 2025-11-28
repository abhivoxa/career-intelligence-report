from pydantic import BaseModel
from typing import Any

class DomainThresholds(BaseModel):
    strength: float
    develop: float

class SJTScoringRules(BaseModel):
    max_score_per_scenario:float
    penalty_per_rank_diff:float

class ScoringRules(BaseModel):
    version:str
    domain_thresholds:DomainThresholds
    sjt:SJTScoringRules
    
# backend/schemas/session.py

from typing import Optional, Dict, Any, Literal, List
from pydantic import BaseModel, EmailStr, HttpUrl, Field


class SessionProfileInput(BaseModel):
    """
    Structured 'About You' profile.
    Uses raw names for company & education.
    Market position tiers are inferred server-side from catalogs.
    """

    full_name: Optional[str] = None
    email: Optional[EmailStr] = None

    current_job_title: Optional[str] = None
    current_company_name: Optional[str] = Field(
        default=None,
        description="Raw company name, e.g. 'Accenture', 'TCS', 'Google'.",
    )

    education_institution: Optional[str] = Field(
        default=None,
        description="Highest-impact institution on LinkedIn (e.g., 'IIM Bangalore', 'IIT Bombay', 'INSEAD').",
    )

    locale: Optional[str] = Field(
        default="india",
        description="Rough geography: 'india' | 'us' | 'global'. Used for tier catalogs.",
    )

    years_experience_band: Optional[str] = Field(
        default=None,
        description="0_3 | 3_7 | 7_12 | 12_20 | 20_plus",
    )

    management_level: Optional[str] = Field(
        default=None,
        description="ic | team_lead | manager_of_managers | function_head | cxo_founder",
    )

    primary_function: Optional[str] = Field(
        default=None,
        description=(
            "product_tech | sales_bd | marketing_growth | ops_delivery | "
            "strategy_pmo | hr_people | finance_legal | other"
        ),
    )

    aspired_role_3_5y: Optional[str] = None

    linkedin_url: Optional[HttpUrl] = None

    biggest_challenges: List[str] = Field(
        default_factory=list,
        description="1–3 short bullets about key challenges in reaching the aspired role.",
    )

    # Self-rated bands for things catalogs cannot infer
    achievements_band: Optional[str] = Field(
        default=None,
        description="'low' | 'medium' | 'high' – strength of visible achievements.",
    )
    network_strength_band: Optional[str] = Field(
        default=None,
        description="'low' | 'medium' | 'high' – strength of professional network.",
    )

    free_text_obstacle: Optional[str] = None
    proudest_achievement: Optional[str] = None


class StartSessionRequest(BaseModel):
    """
    Request body for POST /sessions/start.
    - email: optional convenience field
    - profile: structured profile data that goes into AssessmentSession.profile_data
    """
    email: Optional[EmailStr] = None
    profile: SessionProfileInput


class StartSessionResponse(BaseModel):
    session_id: str


class SubmitResponseRequest(BaseModel):
    question_id: str
    response_type: Literal["likert", "psychometric", "sjt"]
    # For likert/psychometric
    value: Optional[float] = None
    # For SJT (option_id -> rank)
    ranks: Optional[Dict[str, int]] = None


class SubmitResponseResponse(BaseModel):
    session_id: str
    question_id: str


class CompleteSessionResponse(BaseModel):
    session_id: str
    status: str
    report: Dict[str, Any]

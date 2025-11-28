from typing import Any, Dict

from backend.services.market_position.catalog import (
    classify_company_tier,
    classify_education_tier,
)


class MarketPositionService:
    """
    Computes platform strength from raw profile.
    - Uses catalog-based company/education classification
    - Uses self-rated achievements + network strength
    - Deterministic score 2–5
    """

    # Weight config — you can tune later
    WEIGHTS = {
        "company_tier": 0.40,
        "education_tier": 0.20,
        "achievements_band": 0.20,
        "network_strength_band": 0.20,
    }

    # Maps for converting categories → numeric scores
    COMPANY_TIER_SCORES = {
        "startup": 2.5,  # early career signal
        "tier3": 2.8,
        "tier2": 3.4,
        "tier1": 4.2,
    }

    EDUCATION_TIER_SCORES = {
        "tier3": 2.6,
        "tier2": 3.2,
        "tier1": 4.0,
    }

    BAND_SCORES = {
        "low": 2.5,
        "medium": 3.2,
        "high": 4.0,
    }

    @classmethod
    def compute_from_profile(cls, profile: Dict[str, Any] | None) -> Dict[str, Any]:
        """Main entrypoint called by ReportGenerator."""
        if not profile:
            return {"platform_strength": None}

        locale = profile.get("locale") or "india"

        company_name = profile.get("current_company_name")
        education_name = profile.get("education_institution")

        # Classify using catalogs
        company_tier = classify_company_tier(company_name, locale)
        education_tier = classify_education_tier(education_name, locale)

        achievements_band = profile.get("achievements_band") or "medium"
        network_band = profile.get("network_strength_band") or "medium"

        # Convert to scores
        comp_score = cls.COMPANY_TIER_SCORES.get(company_tier, 3.0)
        edu_score = cls.EDUCATION_TIER_SCORES.get(education_tier, 3.0)
        ach_score = cls.BAND_SCORES.get(achievements_band, 3.0)
        net_score = cls.BAND_SCORES.get(network_band, 3.0)

        # Weighted sum → final 2–5 scale
        platform_strength = round(
            comp_score * cls.WEIGHTS["company_tier"]
            + edu_score * cls.WEIGHTS["education_tier"]
            + ach_score * cls.WEIGHTS["achievements_band"]
            + net_score * cls.WEIGHTS["network_strength_band"],
            2,
        )

        return {
            "platform_strength": platform_strength,
            "components": {
                "company_tier": company_tier,
                "education_tier": education_tier,
                "achievements_band": achievements_band,
                "network_strength_band": network_band,
            },
        }

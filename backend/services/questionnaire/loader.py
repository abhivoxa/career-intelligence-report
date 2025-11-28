import json
from functools import lru_cache
from pathlib import Path
from typing import Set, Any,Dict

from backend.schemas.questionnaire import Questionnaire
from dataclasses import dataclass



CONFIG_PATH = Path("config/questionnaire.json")


class QuestionnaireService:
    """
    Loads the questionnaire JSON from config/ and returns
    validated Pydantic objects.
    """

    @staticmethod
    @lru_cache(maxsize=1)
    def load() -> Questionnaire:
        if not CONFIG_PATH.exists():
            raise FileNotFoundError(f"Missing questionnaire config at {CONFIG_PATH}")

        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)

        cfg = Questionnaire(**data)

        # --- VALIDATION ---

        # Build domain / subdomain maps
        domain_ids: Set[str] = set()
        subdomain_pairs: Set[tuple[str, str]] = set()

        for d in cfg.domains:
            domain_ids.add(d.id)
            for sd in d.subdomains:
                subdomain_pairs.add((d.id, sd.id))

        # Allowed trait IDs (if you want to constrain)
        allowed_traits: Set[str] = {
            "action_orientation",
            "risk_tolerance",
            "learning_agility",
            "collaborative_style",
        }

        # Validate questions
        for q in cfg.questions:
            if q.domain_id not in domain_ids:
                raise ValueError(f"Question {q.id} references unknown domain_id={q.domain_id}")
            pair = (q.domain_id, q.subdomain_id)
            if pair not in subdomain_pairs:
                raise ValueError(
                    f"Question {q.id} references unknown subdomain_id={q.subdomain_id} "
                    f"for domain_id={q.domain_id}"
                )

            if q.trait_id:
                if q.trait_id not in allowed_traits:
                    raise ValueError(
                        f"Question {q.id} references unknown trait_id={q.trait_id}"
                    )

        # Validate SJT dimension mapping
        for s in cfg.sjt:
            if s.dimension_id and s.dimension_id not in domain_ids:
                raise ValueError(
                    f"SJT scenario {s.id} references unknown dimension_id={s.dimension_id}"
                )

        return cfg

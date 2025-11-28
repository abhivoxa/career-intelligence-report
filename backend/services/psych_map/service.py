from __future__ import annotations

from statistics import mean
from typing import Any, Dict, Optional


class PsychMapService:
    """
    Computes a 2x2 psychographic map from trait scores.

    Axes (1–5 scale internally, normalised to 0–1 for visuals):

    - X axis (decision_style):
        low  = Deliberate / Cautious
        high = Decisive / Risk-taking
        source traits: action_orientation, risk_tolerance

    - Y axis (change_style):
        low  = Stability / Consistency
        high = Change / Experimentation
        source traits: learning_agility, collaborative_style
    """

    X_TRAITS = ("action_orientation", "risk_tolerance")
    Y_TRAITS = ("learning_agility", "collaborative_style")
    SPLIT_THRESHOLD = 3.0  # on 1–5 scale

    @classmethod
    def compute(cls, trait_scores: Dict[str, float]) -> Dict[str, Any]:
        """
        trait_scores: id -> numeric score (1–5).

        Returns a dict suitable for embedding under report["psychographics"]["map"].
        """
        def safe_get(name: str) -> Optional[float]:
            val = trait_scores.get(name)
            if val is None:
                return None
            try:
                return float(val)
            except (TypeError, ValueError):
                return None

        x_vals = [v for v in (safe_get(t) for t in cls.X_TRAITS) if v is not None]
        y_vals = [v for v in (safe_get(t) for t in cls.Y_TRAITS) if v is not None]

        if not x_vals and not y_vals:
            # Not enough data to compute anything
            return {
                "axes": None,
                "quadrant": None,
            }

        def normalise(score: Optional[float]) -> Optional[float]:
            """
            Convert 1–5 scale to 0–1, clamped.
            """
            if score is None:
                return None
            return max(0.0, min(1.0, (score - 1.0) / 4.0))

        x_raw = mean(x_vals) if x_vals else None
        y_raw = mean(y_vals) if y_vals else None

        x_norm = normalise(x_raw)
        y_norm = normalise(y_raw)

        quadrant: Optional[Dict[str, Any]] = None
        if x_raw is not None and y_raw is not None:
            qt_id, qt_label, qt_description = cls._classify_quadrant(x_raw, y_raw)
            quadrant = {
                "id": qt_id,
                "label": qt_label,
                "description": qt_description,
            }

        return {
            "axes": {
                "x": {
                    "id": "decision_style",
                    "label_low": "Deliberate / Cautious",
                    "label_high": "Decisive / Risk-taking",
                    "raw": x_raw,
                    "normalised": x_norm,
                    "source_traits": list(cls.X_TRAITS),
                },
                "y": {
                    "id": "change_style",
                    "label_low": "Stability / Consistency",
                    "label_high": "Change / Experimentation",
                    "raw": y_raw,
                    "normalised": y_norm,
                    "source_traits": list(cls.Y_TRAITS),
                },
            },
            "quadrant": quadrant,
        }

    @classmethod
    def _classify_quadrant(cls, x_raw: float, y_raw: float) -> tuple[str, str, str]:
        """
        Map raw X/Y (1–5) into one of four quadrants with stable labels.
        """
        t = cls.SPLIT_THRESHOLD

        if x_raw >= t and y_raw >= t:
            return (
                "adaptive_builder",
                "Adaptive Builder",
                "Naturally decisive and comfortable with change. You move ideas into action and adapt as conditions shift."
            )
        elif x_raw >= t and y_raw < t:
            return (
                "decisive_executor",
                "Decisive Executor",
                "Fast-moving and action-oriented, preferring clear plans and stability over constant reinvention."
            )
        elif x_raw < t and y_raw >= t:
            return (
                "thoughtful_adapter",
                "Thoughtful Adapter",
                "Deliberate in decisions but open to change, tending to think things through before shifting direction."
            )
        else:
            return (
                "steady_stabiliser",
                "Steady Stabiliser",
                "Prefers consistency and considered moves, anchoring teams during turbulence but sometimes slow to pivot."
            )

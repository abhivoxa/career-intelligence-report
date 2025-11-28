import json
from functools import lru_cache
from pathlib import Path
from typing import Any,Dict,List,Optional

BASE_DIR=Path(__file__).resolve().parents[3]
SJT_MAPPING_PATH=BASE_DIR/"config"/"sjt_mapping.json"

@lru_cache(maxsize=1)
def _load_mapping() -> Dict[str,Any]:
    with open(SJT_MAPPING_PATH,"r",encoding="utf-8") as f:
        return json.load(f)

class SjtMapService:
    """
    Purely config driven. No LLM.
    Uses sjt_mapping.json + SJT dimension scores to create one crisp behavioral insight per domain
    """

    @classmethod
    def _normalise_score(cls,raw:Optional[float]) -> Optional[float]:
        """
        Normalize arb SJT scores to o to 1 range. Heuristics : if None -> none, if >1, assume 0 to 100 and divide by 100, else assume already 0 to 1
        """

        if raw is None:
            return None
        try:
            val=float(raw)
        except (TypeError, ValueError):
            return None
        
        if val < 0:
            val = 0.0
        if val > 1.0:
            val = val/100.0
        if val >1.0:
            val =1
        return val

    
    @classmethod
    def _pick_band_text(cls,score_norm:float, dim_cfg: Dict[str,Any]) -> Optional[str]:
        """Given a 0–1 score and dimension config, pick the best band text."""
        bands: List[Dict[str,Any]]=dim_cfg.get("bands") or []
        if not bands:
            return None

        # Sort by min_score descending so we pick the highest applicable band
        sorted_bands=sorted(
            bands,
            key=lambda b:float(b.get("min_score") or 0.0),
            reverse = True,
        )
        
        for band in sorted_bands:
            min_score=float(band.get("min_score") or 0.0)
            if score_norm>=min_score:
                text=band.get("text")
                if text:
                    return text

        return None

    
    @classmethod
    def get_domain_insights_from_dimensions(
        cls,
        sjt_dimensions: List[Dict[str,Any]],
    ) -> Dict[str,str]:
        """
        Input:
          sjt_dimensions: list of { id: str, score: float, ... }
            (from report["sjt"]["dimensions"])

        Output:
          { domain_id: "SJT behavioural insight..." }
        """
        cfg = _load_mapping()
        dim_cfgs: Dict[str, Any] = cfg.get("dimensions") or {}

        # Map dimension_id -> normalised score
        dim_scores: Dict[str, float] = {}
        for dim in sjt_dimensions:
            dim_id = dim.get("id")
            if not dim_id:
                continue
            score_norm = cls._normalise_score(dim.get("score"))
            if score_norm is None:
                continue
            dim_scores[dim_id] = score_norm

        # For each domain, keep the strongest contributing dimension
        # by weight * score_norm
        domain_best: Dict[str, Dict[str, Any]] = {}

        for dim_id, score_norm in dim_scores.items():
            dim_cfg = dim_cfgs.get(dim_id)
            if not dim_cfg:
                continue

            text = cls._pick_band_text(score_norm, dim_cfg)
            if not text:
                continue

            domain_weights: Dict[str, float] = dim_cfg.get("to_domains") or {}
            for domain_id, weight in domain_weights.items():
                try:
                    w = float(weight)
                except (TypeError, ValueError):
                    continue

                strength = score_norm * w
                current = domain_best.get(domain_id)
                if not current or strength > current["strength"]:
                    domain_best[domain_id] = {
                        "strength": strength,
                        "text": text,
                        "dimension_id": dim_id,
                    }

        # Flatten to domain_id -> text
        return {d_id: info["text"] for d_id, info in domain_best.items()}

    @classmethod
    def attach_domain_sjt_insights(cls, report: Dict[str, Any]) -> None:
        """
        Mutates the report in-place:
        - adds `sjt_insight` to each domain dict when available.
        """
        sjt_block = report.get("sjt") or {}
        sjt_dimensions: List[Dict[str, Any]] = sjt_block.get("dimensions") or []

        domains_block = report.get("domains") or {}
        domains: List[Dict[str, Any]] = domains_block.get("domains") or []

        if not sjt_dimensions or not domains:
            return

        insights_by_domain = cls.get_domain_insights_from_dimensions(sjt_dimensions)

        for d in domains:
            d_id = d.get("id")
            if not d_id:
                continue
            insight = insights_by_domain.get(d_id)
            if insight:
                d["sjt_insight"] = insight



        

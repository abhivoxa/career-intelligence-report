from collections import defaultdict
from typing import Dict, List, Any

from backend.schemas.questionnaire import Questionnaire
from backend.schemas.scoring import ScoringRules
from backend.services.scoring.rules_loader import ScoringRulesService



class ScoringEngine:
    def __init__(self, questionnaire: Questionnaire, rules: ScoringRules):
        self.q = questionnaire
        self.rules = rules

        # Build a quick lookup for questions and SJT scenarios
        self.questions_by_id = {q.id: q for q in self.q.questions}
        self.sjt_by_id = {s.id: s for s in self.q.sjt}

        # Likert scale from questionnaire metadata
        likert_meta = self.q.metadata.get("likert_scale", {})
        self.likert_min = likert_meta.get("min", 1)
        self.likert_max = likert_meta.get("max", 5)

    def _reverse_score(self, value: float) -> float:
        """
        Reverse-code a Likert-style value based on min/max.
        """
        return self.likert_max + self.likert_min - value

    def score_likert_and_psychometric(
        self,
        likert_responses: Dict[str, float],
    ) -> Dict[str, Any]:
        """
        Computes:
        - domain scores
        - subdomain scores
        - overall average
        - trait scores (4 traits × 3 items)

        Applies reverse coding using questionnaire.metadata.likert_scale (min/max).
        """
        # Use the already-parsed min/max from __init__
        scale_min = self.likert_min
        scale_max = self.likert_max

        domain_agg: Dict[str, Dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})
        subdomain_agg: Dict[tuple, Dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})
        trait_agg: Dict[str, Dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})

        total_sum = 0.0
        total_count = 0

        item_scores: Dict[str, float] = {}

        for q_id, raw_value in likert_responses.items():
            q = self.questions_by_id.get(q_id)
            if not q:
                continue

            value = float(raw_value)

            # Reverse coding
            if getattr(q, "reverse", False):
                score = scale_min + scale_max - value
            else:
                score = value

            item_scores[q_id] = score

            # Domain aggregation
            if q.domain_id:
                domain_agg[q.domain_id]["sum"] += score
                domain_agg[q.domain_id]["count"] += 1

            # Subdomain aggregation
            if q.domain_id and q.subdomain_id:
                key = (q.domain_id, q.subdomain_id)
                subdomain_agg[key]["sum"] += score
                subdomain_agg[key]["count"] += 1

            # Trait aggregation
            trait_id = getattr(q, "trait_id", None)
            if trait_id:
                trait_agg[trait_id]["sum"] += score
                trait_agg[trait_id]["count"] += 1

            total_sum += score
            total_count += 1

        # Build domain scores
        domains_out: Dict[str, Dict[str, Any]] = {}
        for d in self.q.domains:
            agg = domain_agg.get(d.id)
            if not agg or agg["count"] == 0:
                continue
            domains_out[d.id] = {
                "score": agg["sum"] / agg["count"]
            }

        # Subdomains
        subdomains_out: Dict[str, Dict[str, Any]] = {}
        for (d_id, sd_id), agg in subdomain_agg.items():
            subdomains_out[f"{d_id}.{sd_id}"] = {
                "domain_id": d_id,
                "subdomain_id": sd_id,
                "score": agg["sum"] / agg["count"],
            }

        # Overall
        overall_score = (total_sum / total_count) if total_count > 0 else None

        # Traits
        traits_out: Dict[str, Dict[str, Any]] = {}
        for trait_id, agg in trait_agg.items():
            if agg["count"] == 0:
                continue
            traits_out[trait_id] = {
                "score": agg["sum"] / agg["count"]
            }

        return {
            "domains": domains_out,
            "subdomains": subdomains_out,
            "overall": overall_score,
            "traits": traits_out,
        }

    def score_sjt(
        self,
        sjt_responses: Dict[str, Dict[str, int]],
    ) -> Dict[str, Any]:
        """
        sjt_responses: { scenario_id -> { option_id -> user_rank (1=best, 4=worst) } }

        Blueprint v21 Simple Partial Credit:

        For scenario i:
        sjt_raw_score_i = sum( weight(option) * rank_factor(user_rank_for_option) )

        rank_factor: 1 → 1.0, 2 → 0.7, 3 → 0.4, 4 → 0.1

        Then normalize each scenario to 0–1 using min/max possible raw score
        (computed by iterating all permutations of ranks for that scenario),
        then map 0–1 to 1–5:
            sjt_scaled = 1 + 4 * normalized_score
        """
        import itertools

        rank_factor = {
            1: 1.0,
            2: 0.7,
            3: 0.4,
            4: 0.1,
        }

        scenario_scores: Dict[str, float] = {}
        dimension_agg: Dict[str, Dict[str, float]] = defaultdict(lambda: {"sum": 0.0, "count": 0})

        for scenario_id, ranks in sjt_responses.items():
            scenario = self.sjt_by_id.get(scenario_id)
            if not scenario:
                continue

            option_ids = [opt.id for opt in scenario.options]

            # 1) Determine weights per option
            if scenario.weights:
                weights = {opt_id: scenario.weights.get(opt_id, 0.0) for opt_id in option_ids}
            else:
                # fallback: derive from expert_rank via the same mapping
                weights = {}
                for opt in scenario.options:
                    weights[opt.id] = rank_factor.get(opt.expert_rank, 0.0)

            # 2) Ensure we have a user rank for each option
            # If missing, treat as worst rank (4)
            user_ranks: Dict[str, int] = {}
            for opt_id in option_ids:
                r = ranks.get(opt_id)
                if r is None:
                    r = 4
                user_ranks[opt_id] = int(r)

            # 3) Compute raw score for the user's ranking
            def compute_raw(rank_map: Dict[str, int]) -> float:
                total = 0.0
                for opt_id in option_ids:
                    r = rank_map[opt_id]
                    rf = rank_factor.get(r, 0.1)
                    w = weights.get(opt_id, 0.0)
                    total += w * rf
                return total

            sjt_raw = compute_raw(user_ranks)

            # 4) Compute min and max possible raw scores by enumerating all permutations
            # of ranks for these options
            all_ranks = list(range(1, len(option_ids) + 1))
            perms = itertools.permutations(all_ranks, len(option_ids))
            min_raw = float("inf")
            max_raw = float("-inf")
            for perm in perms:
                perm_rank_map = {opt_id: r for opt_id, r in zip(option_ids, perm)}
                raw = compute_raw(perm_rank_map)
                if raw < min_raw:
                    min_raw = raw
                if raw > max_raw:
                    max_raw = raw

            if max_raw > min_raw:
                normalized = (sjt_raw - min_raw) / (max_raw - min_raw)
            else:
                normalized = 0.5  # degenerate case; shouldn't really happen

            sjt_scaled = 1.0 + 4.0 * normalized  # 1–5 scale
            scenario_scores[scenario_id] = sjt_scaled

            # Aggregate by dimension (if provided)
            if scenario.dimension_id:
                dim_id = scenario.dimension_id
                dimension_agg[dim_id]["sum"] += sjt_scaled
                dimension_agg[dim_id]["count"] += 1

        dimension_scores: Dict[str, float] = {}
        for dim_id, agg in dimension_agg.items():
            if agg["count"] > 0:
                dimension_scores[dim_id] = agg["sum"] / agg["count"]

        return {
            "scenarios": scenario_scores,
            "dimensions": dimension_scores,
        }


    def score_all(
        self,
        likert_responses: Dict[str, float],
        sjt_responses: Dict[str, Dict[str, int]],
    ) -> Dict[str, Any]:
        """
        High-level method to compute all scores from simple response dicts.

        Returns:
        - likert_psychometric: domain/subdomain/overall from Likert-only
        - sjt: scenario + dimension SJT scores (1–5)
        - domain_final: combined domain scores per blueprint (likert + SJT)
        """
        likert_result = self.score_likert_and_psychometric(likert_responses)
        sjt_result = self.score_sjt(sjt_responses)

        

        domain_final: Dict[str, Dict[str, Any]] = {}
        likert_domains = likert_result["domains"]
        sjt_dimensions = sjt_result["dimensions"]
        rules = ScoringRulesService.load()

        w_likert = rules.domain_weights.likert_weight
        w_sjt = rules.domain_weights.sjt_weight



        for d_id, d_entry in likert_domains.items():
            likert_score = d_entry["score"]
            sjt_score = sjt_dimensions.get(d_id)

            if sjt_score is not None:
                final_score = w_likert * likert_score + w_sjt * sjt_score
            else:
                final_score = likert_score

            domain_final[d_id] = {
                "final": final_score,
                "likert": likert_score,
                "sjt": sjt_score,
            }

        return {
            "likert_psychometric": likert_result,
            "sjt": sjt_result,
            "domain_final": domain_final,
        }

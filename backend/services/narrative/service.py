import json
from copy import deepcopy
from typing import Any, Dict, List, Optional,Tuple

from backend.services.llm.factory import get_llm_clients_in_priority
from backend.services.llm.base_client import LLMClient
from backend.services.sjt_map.service import SjtMapService

from backend.core.config.settings import settings


def _estimate_tokens(text: str) -> int:
    """
    Very rough token estimate. Most LLMs are ~3–4 chars per token.
    """
    return max(1, len(text) // 4)


def _create_slim_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Strip the rich report payload down to the minimum needed
    for narrative generation. This cuts input tokens drastically.
    """
    slim: Dict[str, Any] = {}

    # 1) Domains: id -> {score, classification, subdomains{id->{score, classification}}}
    slim_domains: Dict[str, Any] = {}
    for d_id, d_data in (payload.get("domains") or {}).items():
        if not isinstance(d_data, dict):
            continue

        score = d_data.get("score")
        classification = d_data.get("classification")

        # Subdomains as map id -> {score, classification}
        slim_subs: Dict[str, Any] = {}
        for sd in d_data.get("subdomains") or []:
            sd_id = sd.get("id")
            if not sd_id:
                continue
            slim_subs[sd_id] = {
                "score": round(sd.get("score", 0), 2)
                if sd.get("score") is not None
                else None,
                "classification": sd.get("classification"),
            }

        slim_domains[d_id] = {
            "score": round(score, 2) if isinstance(score, (int, float)) else None,
            "classification": classification,
            "subdomains": slim_subs,
        }

    slim["domains"] = slim_domains

    # 2) Domain groups (macro themes + ordering + strength/gap lists)
    slim["domain_groups"] = payload.get("domain_groups") or {}

    # 3) Traits: keep only id + level
    traits = payload.get("traits") or []
    slim["traits"] = [
        {"id": t.get("id"), "level": t.get("level")}
        for t in traits
        if t.get("id") is not None
    ]

    # 4) SJT: only dimension scores (rounded)
    sjt = payload.get("sjt") or {}
    dims = sjt.get("dimensions") or []
    slim["sjt"] = {
        "dimensions": [
            {
                "id": d.get("id"),
                "score": round(d.get("score", 0), 2)
                if d.get("score") is not None
                else None,
            }
            for d in dims
            if d.get("id") is not None
        ]
    }

    # 5) Market position: only platform_strength (and maybe more later)
    mp = payload.get("market_position") or {}
    mp_scores = mp.get("scores") or {}
    slim["market_position"] = {
        "platform_strength": round(mp_scores.get("platform_strength", 0), 2)
        if mp_scores.get("platform_strength") is not None
        else None
    }

    # 6) Archetype: id + name only
    arch = payload.get("archetype") or {}
    slim["archetype"] = {
        "id": arch.get("id"),
        "name": arch.get("name"),
    }

    # 7) Top strengths / gaps (for coaching highlights / narrative emphasis)
    slim["top_strength_domains"] = payload.get("top_strength_domains") or []
    slim["top_gap_domains"] = payload.get("top_gap_domains") or []

    # 8) Profile (high-level only)
    profile = payload.get("profile") or {}
    slim["profile"] = {
        "name": profile.get("name"),
        "current_role": profile.get("current_role"),
        "target_role": profile.get("target_role"),
        "aspiration_track": profile.get("aspiration_track"),
        "current_challenges": profile.get("current_challenges") or [],
    }

    # 9) Challenges signal for roadmap
    challenges = payload.get("challenges") or {}
    slim["challenges"] = {
        "primary_buckets": challenges.get("primary_buckets", []),
        "bucket_counts": challenges.get("bucket_counts", {}),
    }

    return slim


class NarrativeService:
    @classmethod
    def enrich_report(cls, report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Takes a base report (from ReportGenerator) and returns a new report
        with narrative fields populated.
        Never modifies scores or IDs, only text fields.
        """
        base = deepcopy(report)
        mock_enriched = cls._enrich_with_mock(base)

        clients = get_llm_clients_in_priority()
        if not clients:
            mock_enriched.setdefault("llm_status", {})
            mock_enriched["llm_status"]["provider"] = "mock"
            mock_enriched["llm_status"]["message"] = (
                "No LLM API keys configured; using deterministic mock narratives."
            )
            return mock_enriched

        # Layer LLM narratives on top of mock baselines
        llm_enriched, status = cls._enrich_with_llm(mock_enriched, clients)
        llm_enriched["llm_status"] = status
        return llm_enriched

    @staticmethod
    def _parse_roadmap_sections(text: str) -> Dict[str, str]:
        """
        Parse the roadmap text output using simple markers:

        === TRAJECTORY ===
        ...
        === PRIORITIES ===
        ...
        === SHORT ===
        ...
        === MID ===
        ...
        === LONG ===
        ...
        === IDENTITY ===
        ...

        Returns dict with keys: trajectory, priorities, short, mid, long, identity.
        Missing sections become empty strings.
        """
        sections = {
            "trajectory": "",
            "priorities": "",
            "short": "",
            "mid": "",
            "long": "",
            "identity": "",
        }

        current: Optional[str] = None
        for line in text.splitlines():
            stripped = line.strip()

            if stripped == "=== TRAJECTORY ===":
                current = "trajectory"
                continue
            if stripped == "=== PRIORITIES ===":
                current = "priorities"
                continue
            if stripped == "=== SHORT ===":
                current = "short"
                continue
            if stripped == "=== MID ===":
                current = "mid"
                continue
            if stripped == "=== LONG ===":
                current = "long"
                continue
            if stripped == "=== IDENTITY ===":
                current = "identity"
                continue

            if current:
                sections[current] += (line + "\n")

        return {k: v.strip() for k, v in sections.items()}

    @classmethod
    def _enrich_roadmap(
        cls,
        report: Dict[str, Any],
        clients: List["BaseLLMClient"],   # type: ignore[name-defined]
        record_section,
    ) -> None:
        """
        Use the deterministic roadmap structure + scores + challenges to
        generate a high-quality narrative roadmap:

        - trajectory_summary
        - rationales for priorities_ranked
        - horizon narratives (short/mid/long)
        - future_identity

        All structure (clusters, horizons, assets) remains deterministic.
        """

        roadmap = report.get("roadmap")
        if not roadmap:
            return

        domains_section = report.get("domains", {}) or {}
        challenges = report.get("challenges", {}) or {}
        profile = report.get("profile", {}) or {}
        archetype = report.get("archetype", {}) or {}
        psych = report.get("psychographics", {}) or {}

        profile_data = profile.get("profile_data") or {}
        full_name = profile_data.get("full_name")
        current_role = profile_data.get("current_role")
        target_role = profile_data.get("target_role")

        payload = {
            "profile": {
                "full_name": full_name,
                "current_role": current_role,
                "target_role": target_role,
            },
            "archetype": {
                "name": archetype.get("name"),
                "summary": archetype.get("description"),
            },
            "top_strength_domains": domains_section.get("top_strength_domains", []),
            "top_gap_domains": domains_section.get("top_gap_domains", []),
            "macro_group_focus_order": domains_section.get("group_focus_order", []),
            "challenges": challenges,
            "roadmap_structure": roadmap.get("structure", {}),
            "priorities_ranked": roadmap.get("priorities_ranked", []),
            "psych_traits": [
                {
                    "id": t.get("id"),
                    "name": t.get("name"),
                    "level": t.get("level"),
                }
                for t in psych.get("traits", []) or []
            ],
        }

        prompt = (
            "You are an experienced executive coach writing a development roadmap "
            "for a mid-career leader.\n\n"
            "INPUT (JSON):\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
            "The JSON includes:\n"
            "- profile (name, current_role, target_role),\n"
            "- archetype (high-level style),\n"
            "- top_strength_domains / top_gap_domains,\n"
            "- macro_group_focus_order (priority macro groups),\n"
            "- challenges (buckets indicating where they feel stuck),\n"
            "- roadmap_structure (clusters, horizons, assets),\n"
            "- priorities_ranked (macro priorities in order),\n"
            "- psych_traits (selected traits with levels).\n\n"
            "TASK:\n"
            "Using ONLY the information above, write the following sections in order, "
            "using these exact markers:\n\n"
            "=== TRAJECTORY ===\n"
            "- 1–2 concise paragraphs summarising how this leader is currently showing up\n"
            "  and the direction of their growth over the next 12–18 months.\n"
            "- Explicitly reference 1–2 macro groups and 1–2 concrete themes from their strengths/gaps.\n\n"
            "=== PRIORITIES ===\n"
            "- One short paragraph PER priority cluster (in the order provided), explaining:\n"
            "    • why THIS area matters now for THEIR context (link to challenges + gaps), and\n"
            "    • what will be different in their day-to-day leadership if they improve it.\n"
            "- For each paragraph, reference at least one underlying domain name or behaviour theme.\n"
            "- Do not mention numeric scores or internal IDs.\n\n"
            "=== SHORT ===\n"
            "- 1–2 paragraphs explaining what to focus on in roughly the first 0–3 months.\n"
            "- Focus on stabilising obvious anti-patterns and creating quick, visible wins.\n\n"
            "=== MID ===\n"
            "- 1–2 paragraphs explaining what to focus on in roughly months 3–6.\n"
            "- Focus on building repeatable habits and systems around the priority clusters.\n\n"
            "=== LONG ===\n"
            "- 1–2 paragraphs explaining what to focus on in roughly months 6–12.\n"
            "- Focus on stretching scope, influence, or leadership altitude while keeping foundations solid.\n\n"
            "=== IDENTITY ===\n"
            "- 1 paragraph describing the leader they are becoming if they follow this plan.\n"
            "- Make this concrete and work-focused (no mystical language).\n\n"
            "STYLE:\n"
            "- Write directly to the person (\"you\"), not \"the leader\".\n"
            "- Keep the tone grounded, practical, and encouraging but not fluffy.\n"
            "- Do NOT invent company names, degrees, or achievements.\n"
        )


        text, stats = cls._generate_with_fallback(
            clients, prompt, max_tokens=900, section="roadmap"
        )
        record_section(stats)

        if not text:
            return

        sections = cls._parse_roadmap_sections(text)

        # 1) Trajectory summary
        roadmap["trajectory_summary"] = sections.get("trajectory") or None

        # 2) Priority rationales -> map line-by-line to priorities_ranked
        priorities_block = sections.get("priorities") or ""
        lines = [
            ln.strip()
            for ln in priorities_block.splitlines()
            if ln.strip()
        ]
        priorities = roadmap.get("priorities_ranked") or []
        for idx, p in enumerate(priorities):
            if idx < len(lines):
                p["rationale"] = lines[idx]

        # 3) Horizon narratives
        horizons = roadmap.get("horizons") or {}
        if "short_term" in horizons:
            horizons["short_term"]["narrative"] = sections.get("short") or None
        if "mid_term" in horizons:
            horizons["mid_term"]["narrative"] = sections.get("mid") or None
        if "long_term" in horizons:
            horizons["long_term"]["narrative"] = sections.get("long") or None

        roadmap["horizons"] = horizons

        # 4) Future identity
        roadmap["future_identity"] = sections.get("identity") or None


    @staticmethod
    def _generate_with_fallback(
        clients: List[LLMClient],
        prompt: str,
        max_tokens: int,
        section: str,
    ) -> (Optional[str], Dict[str, Any]):
        """
        Try multiple LLM providers in order.
        Returns (text_or_none, status_dict).
        """
        errors = []
        for client in clients:
            provider_name = client.__class__.__name__
            try:
                text = client.generate(prompt, max_tokens=max_tokens)
                return text, {
                    "provider": provider_name,
                    "section": section,
                    "status": "success",
                    "errors": errors,
                }
            except Exception as e:
                msg = f"{provider_name}: {e}"
                print(f"[LLM] Error in section {section} with {provider_name}: {e}")
                errors.append(msg)
                continue

        return None, {
            "provider": "none",
            "section": section,
            "status": "failed",
            "errors": errors,
        }

    @staticmethod
    def _enrich_with_mock(report: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deterministic, non-LLM narratives so the system works without any API key.
        """
        r = deepcopy(report)

        domains_section = r.get("domains", {}) or {}
        domain_entries: List[Dict[str, Any]] = domains_section.get("domains", []) or []
        strengths = domains_section.get("strengths", []) or []
        gaps = domains_section.get("priority_gaps", []) or []
        devs = domains_section.get("development_areas", []) or []

        # Map ids -> display names
        name_by_id = {d.get("id"): d.get("name") for d in domain_entries}

        def _names(ids: List[str]) -> List[str]:
            out: List[str] = []
            for _id in ids:
                label = name_by_id.get(_id, _id)
                out.append(str(label))
            return out

        # Domain-level narratives
        for d in domain_entries:
            name = d.get("name")
            score = d.get("score")
            classification = d.get("classification")
            if score is not None:
                try:
                    score_str = f"{float(score):.2f}"
                except Exception:
                    score_str = str(score)
                d["narrative"] = (
                    f"{name} currently has a score of {score_str} and is tagged as "
                    f"{str(classification).replace('_', ' ')}. "
                    "This indicates how consistently you show up in this area across situations."
                )
            else:
                d["narrative"] = (
                    f"There is not enough data yet to assess {name} reliably."
                )

        # Overall summary
        strength_labels = _names(strengths)
        dev_labels = _names(devs)
        gap_labels = _names(gaps)

        r["summary"] = (
            "You show strong performance in: "
            f"{', '.join(strength_labels) if strength_labels else 'no domains yet identified as clear strengths'}. "
            "Key development areas include: "
            f"{', '.join(dev_labels) if dev_labels else 'none flagged yet'}. "
            "Priority gaps (where you are currently below the development threshold) are: "
            f"{', '.join(gap_labels) if gap_labels else 'none flagged yet'}."
        )

        # Psychographics narrative
        psych = r.get("psychographics", {}) or {}
        traits = psych.get("traits", []) or []

        high = [t["name"] for t in traits if t.get("level") == "high"]
        low = [t["name"] for t in traits if t.get("level") == "caution"]

        if traits:
            parts = []
            if high:
                parts.append(
                    "You tend to lean strongly into: " + ", ".join(high) + "."
                )
            if low:
                parts.append(
                    "Areas where your natural style may create friction are: "
                    + ", ".join(low)
                    + "."
                )
            if not high and not low:
                parts.append(
                    "Your trait pattern looks broadly balanced without extreme spikes."
                )

            psych["patterns"] = " ".join(parts)
        else:
            psych["patterns"] = (
                "Trait scores were not available for this session. "
                "Once the full trait section is answered, this will describe how your "
                "action, risk, learning, and collaboration style support or hinder your leadership growth."
            )

        r["psychographics"] = psych

        # SJT summary
        sjt = r.get("sjt", {}) or {}
        dim_scores = sjt.get("dimensions", []) or []
        if dim_scores:
            dim_list = ", ".join(
                f"{d['id']} ({d['score']:.1f})"
                for d in dim_scores
                if d.get("score") is not None
            )
            sjt_summary = (
                "Your situational judgement scores suggest relative strengths in: "
                f"{dim_list}. These scores reflect how closely your choices align "
                "with expert-recommended actions in ambiguous or high-stakes situations."
            )
        else:
            sjt_summary = (
                "Situational judgement results are not yet available or incomplete. "
                "Once more scenarios are answered, this section will describe how your "
                "decisions compare to expert benchmarks."
            )
        sjt["summary"] = sjt_summary
        r["sjt"] = sjt

        # Market position summary
        mp = r.get("market_position", {}) or {}
        raw = mp.get("raw_factors", {}) or {}
        scores = mp.get("scores", {}) or {}
        platform_strength = scores.get("platform_strength")

        if platform_strength is not None:
            try:
                val = float(platform_strength)
            except Exception:
                val = platform_strength
            if isinstance(val, (int, float)):
                level = "strong" if val >= 4.0 else "developing" if val >= 3.0 else "emerging"
                mp_summary = (
                    f"Your current platform strength is approximately {val:.1f} "
                    f"on a 2–5 scale, which we would describe as {level}. "
                    "This reflects a blend of your company context, education, visible achievements, "
                    "and network strength, based on your self-report."
                )
            else:
                mp_summary = (
                    "Your market position signals are present but not in a numeric form. "
                    "This section will be refined once scoring is standardised."
                )
        elif raw:
            factors_str = ", ".join(f"{k}={v}" for k, v in raw.items())
            mp_summary = (
                "You provided some market position information, but not enough to compute a "
                "platform strength score. Raw inputs: " + factors_str + "."
            )
        else:
            mp_summary = (
                "Market position data is not yet provided. Once you add details about your "
                "company tier, education, achievements, and network, this section will estimate "
                "your platform strength and how hard each career move is likely to be."
            )

        mp["summary"] = mp_summary
        r["market_position"] = mp

        # Simple roadmap placeholders (LLM will overwrite if configured)
        roadmap = r.get("roadmap", {}) or {}
        roadmap.setdefault(
            "short_term",
            "Short term: Pick one strength domain and one development domain. "
            "Define 1–2 concrete behaviours you will practise in the next 4 weeks.",
        )
        roadmap.setdefault(
            "mid_term",
            "Mid term: Align your role, stakeholders, and projects so at least 30–40% "
            "of your time is spent exercising your top domains while deliberately working "
            "on one gap at a time.",
        )
        roadmap.setdefault(
            "long_term",
            "Long term: Revisit this report every 6–12 months to reassess your trajectory, "
            "expand your platform strength (role, scope, industry), and stress-test your "
            "readiness for the next leadership jump.",
        )
        r["roadmap"] = roadmap

        # Archetype placeholder (if mapping not configured)
        archetype = r.get("archetype", {}) or {}
        if not archetype.get("id"):
            archetype["id"] = "tbd"
            archetype["name"] = "Archetype mapping not configured"
            archetype["description"] = (
                "Once archetype rules are configured, this section will describe your "
                "dominant leadership archetype based on score patterns."
            )
            archetype["leader_twin"] = {
                "id": "tbd",
                "name": "Leader twin not configured",
                "description": (
                    "This will reference a real-world or composite leader whose pattern "
                    "matches your profile, to make the assessment more concrete."
                ),
            }
        r["archetype"] = archetype

        return r

    @staticmethod
    def _enrich_with_llm(
        report: Dict[str, Any],
        clients: List[LLMClient],
    ) -> (Dict[str, Any], Dict[str, Any]):
        """
        Single-call narrative engine.

        Builds a compact JSON payload, calls the LLM ONCE, and expects a small JSON
        envelope with plain-text fields for all narratives.
        """
        r = deepcopy(report)
        status_summary: Dict[str, Any] = {
            "provider": None,
            "status": "unknown",
            "sections": [],
        }

        


        domains_section = r.get("domains", {}) or {}
        domain_entries: List[Dict[str, Any]] = domains_section.get("domains", []) or []
        strengths = domains_section.get("strengths", []) or []
        devs = domains_section.get("development_areas", []) or []
        gaps = domains_section.get("priority_gaps", []) or []
        top_strength_domains = domains_section.get("top_strength_domains", []) or []
        top_gap_domains = domains_section.get("top_gap_domains", []) or []
        macro_groups = domains_section.get("groups", {}) or {}
        macro_focus_order = domains_section.get("group_focus_order", []) or []

        psych = r.get("psychographics", {}) or {}
        traits = psych.get("traits", []) or {}

        sjt = r.get("sjt", {}) or {}
        mp = r.get("market_position", {}) or {}
        mp_scores = mp.get("scores", {}) or {}
        archetype = r.get("archetype", {}) or {}
        challenges_section = r.get("challenges", {}) or {}

        def record_section(sec_status: Dict[str, Any]) -> None:
            status_summary.setdefault("sections", []).append(sec_status)
            if (
                sec_status.get("status") == "success"
                and not status_summary.get("provider")
            ):
                status_summary["provider"] = sec_status.get("provider")

        
        # 1) Build compact input payload (rich -> slim)
        domains_payload: Dict[str, Any] = {}
        for d in domain_entries:
            d_id = d.get("id")
            if not d_id:
                continue

            sd_list = []
            for sd in d.get("subdomains") or []:
                sd_list.append(
                    {
                        "id": sd.get("id"),
                        "name": sd.get("name"),
                        "score": sd.get("score"),
                        "classification": sd.get("classification"),
                    }
                )

            domains_payload[d_id] = {
                "id": d_id,
                "name": d.get("name"),
                "score": d.get("score"),
                "classification": d.get("classification"),
                "components": d.get("components"),
                "subdomains": sd_list,
            }

        # Profile slice for LLM
        profile = r.get("profile") or {}
        profile_data = profile.get("profile_data") or {}
        profile_payload = {
            "name": profile_data.get("full_name"),
            "current_role": profile_data.get("current_role_title")
            or profile_data.get("role_title"),
            "target_role": profile_data.get("target_role_title"),
            "aspiration_track": profile_data.get("aspiration_track"),
            "current_challenges": [
                (c.get("text") if isinstance(c, dict) else str(c))
                for c in (profile_data.get("challenges") or [])
            ],
        }

        full_payload = {
            "domains": domains_payload,
            "domain_groups": {
                "strengths": strengths,
                "development_areas": devs,
                "priority_gaps": gaps,
                # macro themes for roadmap anchoring
                "macro": macro_groups,
                "macro_focus_order": macro_focus_order,
            },
            "traits": traits,
            "sjt": {
                "dimensions": sjt.get("dimensions", []),
                "scenarios": sjt.get("scenarios", []),
            },
            "market_position": {
                "scores": mp_scores,
                "raw_factors": mp.get("raw_factors", {}),
            },
            "archetype": archetype,
            "top_strength_domains": top_strength_domains,
            "top_gap_domains": top_gap_domains,
            "profile": profile_payload,
            "challenges": {
                "primary_buckets": challenges_section.get("primary_buckets", []),
                "bucket_counts": challenges_section.get("buckets", {}),
            },
        }

        slim_payload = _create_slim_payload(full_payload)

        # 2) Build SINGLE master prompt
                # 2) Build SINGLE master prompt
        prompt = (
            "You are an executive coach writing practical development feedback directly to a mid-career leader. "
            "You are not a therapist or clinician. Do not talk about mental health.\n"
            "The JSON is work-related feedback via a quiz about how they approach their work. "
            "Translate scores into grounded, behaviour-focused guidance.\n\n"
            "Write everything in the SECOND PERSON: Always talk to the person as 'you'. "
            "You can occasionally say 'your leadership', 'your team', etc.\n\n"
            "INPUT JSON (compact work profile):\n"
            f"{json.dumps(slim_payload, ensure_ascii=False)}\n\n"
            "OUTPUT JSON SCHEMA (EXACT KEYS):\n"
            "{\n"
            "  \"summary_text\": \"string\",\n"
            "  \"domains\": {\n"
            "    \"<domain_id>\": \"string narrative for that domain\"\n"
            "  },\n"
            "  \"psychographics_text\": \"string\",\n"
            "  \"sjt_text\": \"string\",\n"
            "  \"market_position_text\": \"string\",\n"
            "  \"coaching_highlights_text\": \"string\",\n"
            "  \"strength_levers\": [\n"
            "    {\n"
            "      \"domain_id\": \"string (must be one of top_strength_domains[id])\",\n"
            "      \"title\": \"short label for the strength lever\",\n"
            "      \"body\": \"3–6 lines on how to deliberately use this strength\"\n"
            "    }\n"
            "  ],\n"
            "  \"anti_patterns\": [\n"
            "    {\n"
            "      \"domain_id\": \"string (must be one of top_gap_domains[id])\",\n"
            "      \"title\": \"short label for the risk pattern\",\n"
            "      \"body\": \"3–6 lines on how this pattern shows up and what to watch for\"\n"
            "    }\n"
            "  ]\n"
            "}\n\n"
            "GENERAL TASK RULES:\n"
            "- Use ONLY information implied by the JSON; do not invent new traits, domains, or labels.\n"
            "- Do NOT mention numeric scores, tests, assessments, or mental health.\n"
            "- Focus on day-to-day leadership behaviours and choices.\n"
            "- When you refer to domains, use their readable names from the JSON if present.\n\n"
            "SUMMARY & DOMAIN NARRATIVES:\n"
            "- \"summary_text\" should be 1–2 paragraphs describing how they currently show up at work.\n"
            "- \"domains\" must include a short narrative for EACH domain id in the JSON.\n"
            "- Domain narratives should explain what their current pattern looks like, and how it helps or hinders.\n\n"
            "PSYCHOGRAPHICS / SJT / MARKET POSITION:\n"
            "- \"psychographics_text\": describe how their trait pattern shows up (e.g. risk, action, learning, collaboration).\n"
            "- \"sjt_text\": explain what their situational judgement scores suggest about how they respond in ambiguous situations.\n"
            "- \"market_position_text\": comment on platform strength and how hard/easy career moves may feel, based ONLY on the JSON.\n\n"
            "COACHING HIGHLIGHTS:\n"
            "- \"coaching_highlights_text\" should contain three clearly separated sections in order:\n"
            "  1) Key strengths (what is already working),\n"
            "  2) Key development areas (what is limiting them now),\n"
            "  3) 6-month focus plan (how to start).\n"
            "- Use headings like 'Strengths:', 'Development areas:', 'Next 6 months:' to make this easy to scan.\n\n"
            "STRENGTH LEVERS (strength_levers):\n"
            "- Use top_strength_domains (and their underlying domain + subdomain patterns) to pick 2–3 strength levers.\n"
            "- Each lever must:\n"
            "   • use a domain_id that appears in top_strength_domains,\n"
            "   • have a title that sounds like a strength (e.g. 'Commercial Instinct You Can Trust'),\n"
            "   • have a body that explains HOW to use this strength more deliberately at work.\n"
            "- In the body, reference 1–2 concrete behaviours or subdomain themes (e.g. stakeholder alignment, prioritisation, feedback loops).\n"
            "- Do not claim new strengths outside what the JSON implies.\n\n"
            "ANTI-PATTERNS (anti_patterns):\n"
            "- Use top_gap_domains (and their subdomain patterns + challenge buckets) to pick 2–3 risk patterns.\n"
            "- Each anti-pattern must:\n"
            "   • use a domain_id that appears in top_gap_domains,\n"
            "   • have a title that sounds like a pattern to watch (e.g. 'Doing Instead of Delegating'),\n"
            "   • have a body that explains:\n"
            "       - when this pattern tends to show up,\n"
            "       - what the impact is if it continues,\n"
            "       - one or two simple interrupts they can use.\n"
            "- Do not invent dramatic or psychological language; keep it work-focused.\n\n"
            "STRICT FORMAT:\n"
            "- Respond with VALID JSON ONLY, matching the schema above.\n"
            "- Do not include any explanation, markdown, or extra text outside the JSON.\n"
        )


        if getattr(settings, "DEBUG_LLM_PROMPTS", False):
            est_tokens = _estimate_tokens(prompt)
            print("\n========== LLM SINGLE-PROMPT ==========")
            print(f"[EST TOKENS] ~{est_tokens}")
            print(prompt)
            print("=======================================\n")

        text, st = NarrativeService._generate_with_fallback(
            clients, prompt, max_tokens=1300, section="full_single_prompt"
        )
        record_section(st)

        if st.get("status") != "success" or not text:
            status_summary["provider"] = st.get("provider", "mock")
            status_summary["status"] = "fallback_mock"
            return r, status_summary

        # 3) Parse JSON safely
        try:
            data = json.loads(text)
        except Exception as e:
            print(f"[LLM] Failed to parse JSON narrative: {e}")
            status_summary["provider"] = st.get("provider", "mock")
            status_summary["status"] = "parse_error"
            return r, status_summary

        # 4) Overlay narratives onto report

        # Overall summary
        summary_text = data.get("summary_text")
        if isinstance(summary_text, str) and summary_text.strip():
            r["summary"] = summary_text.strip()

        # Domains
        dom_json = data.get("domains") or {}
        if isinstance(dom_json, dict):
            for d in domain_entries:
                d_id = d.get("id")
                if not d_id:
                    continue
                dom_text = dom_json.get(d_id)
                if isinstance(dom_text, str) and dom_text.strip():
                    d["narrative"] = dom_text.strip()

        # Psychographics
        psych_text = data.get("psychographics_text")
        if isinstance(psych_text, str) and psych_text.strip():
            psych["patterns"] = psych_text.strip()
            r["psychographics"] = psych

        # SJT
        sjt_text = data.get("sjt_text")
        if isinstance(sjt_text, str) and sjt_text.strip():
            r.setdefault("sjt", {})
            r["sjt"]["summary"] = sjt_text.strip()

        # Market position
        mp_text = data.get("market_position_text")
        if isinstance(mp_text, str) and mp_text.strip():
            r.setdefault("market_position", {})
            r["market_position"]["summary"] = mp_text.strip()

        # Coaching highlights
        ch_text = data.get("coaching_highlights_text")
        if isinstance(ch_text, str) and ch_text.strip():
            # Frontend currently only uses full_text; you can parse into
            # sub-sections later if you want.
            r["coaching_highlights"] = {
                "full_text": ch_text.strip(),
                "key_strengths_text": None,
                "key_development_text": None,
                "plan_6m_text": None,
            }

        # Strength levers & anti-patterns (for Strengths to Lean On / Anti-patterns sections)
        roadmap = r.get("roadmap") or {}

        strength_levers = data.get("strength_levers") or []
        if isinstance(strength_levers, list):
            # Keep only well-formed items
            cleaned_strengths = []
            for item in strength_levers:
                if not isinstance(item, dict):
                    continue
                d_id = item.get("domain_id")
                title = item.get("title")
                body = item.get("body")
                if not d_id or not isinstance(title, str) or not isinstance(body, str):
                    continue
                cleaned_strengths.append(
                    {
                        "domain_id": d_id,
                        "title": title.strip(),
                        "body": body.strip(),
                    }
                )
            if cleaned_strengths:
                roadmap.setdefault("pattern_insights", {})
                roadmap["pattern_insights"]["strength_levers"] = cleaned_strengths

        anti_patterns = data.get("anti_patterns") or []
        if isinstance(anti_patterns, list):
            cleaned_patterns = []
            for item in anti_patterns:
                if not isinstance(item, dict):
                    continue
                d_id = item.get("domain_id")
                title = item.get("title")
                body = item.get("body")
                if not d_id or not isinstance(title, str) or not isinstance(body, str):
                    continue
                cleaned_patterns.append(
                    {
                        "domain_id": d_id,
                        "title": title.strip(),
                        "body": body.strip(),
                    }
                )
            if cleaned_patterns:
                roadmap.setdefault("pattern_insights", {})
                roadmap["pattern_insights"]["anti_patterns"] = cleaned_patterns

        if roadmap:
            r["roadmap"] = roadmap

        status_summary["status"] = "success"
        if not status_summary.get("provider"):
            status_summary["provider"] = st.get("provider")

        # ... after other enrichment sections ...
        NarrativeService._enrich_roadmap(r, clients, record_section)

        return r, status_summary

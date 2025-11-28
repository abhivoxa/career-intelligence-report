# backend/services/domain_groups/loader.py
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Any

from pydantic import BaseModel


class DomainGroup(BaseModel):
    id: str
    name: str
    domains: List[str]


class DomainGroupsConfig(BaseModel):
    groups: Dict[str, DomainGroup]


CONFIG_PATH = (
    Path(__file__)
    .resolve()
    .parent.parent.parent  # /
    / "config"
    / "domain_groups.json"
)


@lru_cache(maxsize=1)
def load_domain_groups() -> DomainGroupsConfig:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        raw = json.load(f)

    groups: Dict[str, DomainGroup] = {}
    for g_id, cfg in raw.items():
        groups[g_id] = DomainGroup(
            id=g_id,
            name=cfg.get("name", g_id),
            domains=cfg.get("domains", []),
        )

    return DomainGroupsConfig(groups=groups)

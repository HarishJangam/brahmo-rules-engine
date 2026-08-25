from __future__ import annotations
from dataclasses import asdict, dataclass, field
from typing import Literal

Role = Literal["ADMIN", "HOD", "EDITOR", "VIEWER", "QUALITY", "AUDITOR"]

@dataclass(frozen=True)
class User:
    id: str; name: str; role: Role; department: str; ceiling_level: int; org_id: str = "supra"; write_ceiling: int | None = None; compliance_clearance: tuple[str, ...] = (); scope_departments: tuple[str, ...] = ()

@dataclass(frozen=True)
class HierarchyLevel:
    id: str; level_number: int; name: str; parent_ids: tuple[str, ...] = (); department: str | None = None; zone: int = 1

@dataclass(frozen=True)
class KnowledgeNode:
    id: str; hierarchy_level_id: str; type: str; title: str; content: str; department: str | None = None; derivability_score: float = .2; compliance_tags: tuple[str, ...] = (); status: str = "ACTIVE"; zone: int = 1; importance: float = .8; org_id: str = "supra"; valid_until: str | None = None

def serialise(value):
    if hasattr(value, "__dataclass_fields__"): return {key: serialise(item) for key, item in asdict(value).items()}
    if isinstance(value, tuple): return list(value)
    if isinstance(value, list): return [serialise(item) for item in value]
    if isinstance(value, dict): return {key: serialise(item) for key, item in value.items()}
    return value

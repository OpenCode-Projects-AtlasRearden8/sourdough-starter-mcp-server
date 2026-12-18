"""Data models for crumb notes (bake outcomes/experiments)."""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, List
import json
import os


@dataclass
class CrumbNote:
    """A bake experiment outcome with observations."""
    id: str
    timestamp: str  # ISO 8601
    formula_id: str  # Reference to Formula
    formula_name: str  # Denormalized for quick display
    # Process
    bulk_ferment_hours: float
    bulk_ferment_temp_c: float
    proof_hours: float
    proof_temp_c: float
    proof_method: str  # "banneton", "pan", "freeform"
    bake_temp_c: float
    bake_time_min: int
    steam: bool
    # Outcome
    oven_spring: int  # 1-5 scale
    crumb_structure: int  # 1-5 scale
    crust_color: int  # 1-5 scale
    flavor: int  # 1-5 scale
    overall_score: int  # 1-5 scale
    crumb_shot_path: Optional[str] = None  # Path to photo
    notes: Optional[str] = None

    @property
    def total_ferment_hours(self) -> float:
        return round(self.bulk_ferment_hours + self.proof_hours, 1)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CrumbNote":
        return cls(
            id=data["id"],
            timestamp=data["timestamp"],
            formula_id=data["formula_id"],
            formula_name=data["formula_name"],
            bulk_ferment_hours=data["bulk_ferment_hours"],
            bulk_ferment_temp_c=data["bulk_ferment_temp_c"],
            proof_hours=data["proof_hours"],
            proof_temp_c=data["proof_temp_c"],
            proof_method=data["proof_method"],
            bake_temp_c=data["bake_temp_c"],
            bake_time_min=data["bake_time_min"],
            steam=data["steam"],
            oven_spring=data["oven_spring"],
            crumb_structure=data["crumb_structure"],
            crust_color=data["crust_color"],
            flavor=data["flavor"],
            overall_score=data["overall_score"],
            crumb_shot_path=data.get("crumb_shot_path"),
            notes=data.get("notes"),
        )


class CrumbNoteStore:
    """File-based store for crumb notes."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.crumb_file = os.path.join(data_dir, "crumb_notes.json")
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.crumb_file):
            with open(self.crumb_file, "w") as f:
                json.dump([], f)

    def load(self) -> list[CrumbNote]:
        with open(self.crumb_file, "r") as f:
            data = json.load(f)
        return [CrumbNote.from_dict(d) for d in data]

    def save(self, notes: list[CrumbNote]):
        with open(self.crumb_file, "w") as f:
            json.dump([n.to_dict() for n in notes], f, indent=2)

    def add(self, note: CrumbNote):
        notes = self.load()
        notes.append(note)
        self.save(notes)

    def get(self, note_id: str) -> Optional[CrumbNote]:
        for note in self.load():
            if note.id == note_id:
                return note
        return None

    def list_by_formula(self, formula_id: str) -> list[CrumbNote]:
        return [n for n in self.load() if n.formula_id == formula_id]

    def list_recent(self, limit: int = 20) -> list[CrumbNote]:
        notes = self.load()
        notes.sort(key=lambda n: n.timestamp, reverse=True)
        return notes[:limit]

    def stats_for_formula(self, formula_id: str) -> dict:
        """Compute aggregate stats for a formula's bakes."""
        notes = self.list_by_formula(formula_id)
        if not notes:
            return {}
        return {
            "bakes": len(notes),
            "avg_oven_spring": round(sum(n.oven_spring for n in notes) / len(notes), 1),
            "avg_crumb": round(sum(n.crumb_structure for n in notes) / len(notes), 1),
            "avg_crust": round(sum(n.crust_color for n in notes) / len(notes), 1),
            "avg_flavor": round(sum(n.flavor for n in notes) / len(notes), 1),
            "avg_overall": round(sum(n.overall_score for n in notes) / len(notes), 1),
            "best_bake": max(notes, key=lambda n: n.overall_score).id if notes else None,
        }
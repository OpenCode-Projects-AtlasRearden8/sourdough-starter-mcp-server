"""Data models for sourdough formulas."""

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Optional, List
import json
import os


@dataclass
class Formula:
    """A sourdough formula/receipt."""
    id: str
    name: str
    description: Optional[str] = None
    created: str = ""  # ISO 8601, set at creation
    feeds: List[str] = None  # References to feed IDs that informed this formula
    total_flour_pct: float = 100.0
    water_pct: float = 65.0
    salt_pct: float = 2.0
    starter_pct: float = 20.0
    other_ingredients: dict = None  # e.g., seeds, nuts: {name: weight_g}
    notes: Optional[str] = None

    def __post_init__(self):
        if self.feeds is None:
            self.feeds = []
        if self.other_ingredients is None:
            self.other_ingredients = {}
        if not self.created:
            self.created = datetime.now(timezone.utc).isoformat()

    @property
    def hydration(self) -> float:
        return self.water_pct

    def scaled_weights(self, total_flour_g: float) -> dict:
        """Scale formula to use a specific total flour weight. Returns weights in grams."""
        scale = total_flour_g / self.total_flour_pct
        return {
            "flour_g": round(total_flour_g, 1),
            "water_g": round(self.water_pct * scale, 1),
            "salt_g": round(self.salt_pct * scale, 1),
            "starter_g": round(self.starter_pct * scale, 1),
        }

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Formula":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description"),
            created=data.get("created", ""),
            feeds=data.get("feeds", []),
            total_flour_pct=data.get("total_flour_pct", 100.0),
            water_pct=data.get("water_pct", 65.0),
            salt_pct=data.get("salt_pct", 2.0),
            starter_pct=data.get("starter_pct", 20.0),
            other_ingredients=data.get("other_ingredients", {}),
            notes=data.get("notes"),
        )


class FormulaStore:
    """File-based store for formulas."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.formulas_file = os.path.join(data_dir, "formulas.json")
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.formulas_file):
            with open(self.formulas_file, "w") as f:
                json.dump([], f)

    def load(self) -> list[Formula]:
        with open(self.formulas_file, "r") as f:
            data = json.load(f)
        return [Formula.from_dict(d) for d in data]

    def save(self, formulas: list[Formula]):
        with open(self.formulas_file, "w") as f:
            json.dump([f.to_dict() for f in formulas], f, indent=2)

    def add(self, formula: Formula):
        formulas = self.load()
        # Avoid duplicate names
        existing_names = [f.name for f in formulas]
        if formula.name not in existing_names:
            formulas.append(formula)
        else:
            # Update existing
            for i, f in enumerate(formulas):
                if f.name == formula.name:
                    formulas[i] = formula
                    break
        self.save(formulas)

    def get(self, formula_id: str) -> Optional[Formula]:
        for formula in self.load():
            if formula.id == formula_id:
                return formula
        return None

    def list_all(self) -> list[Formula]:
        return self.load()

    def get_by_name(self, name: str) -> Optional[Formula]:
        for formula in self.load():
            if formula.name == name:
                return formula
        return None
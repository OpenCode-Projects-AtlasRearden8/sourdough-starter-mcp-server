"""Data models for sourdough starter feeds."""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional
import json
import os


@dataclass
class Feed:
    """A single starter feeding event."""
    id: str
    timestamp: str  # ISO 8601
    ratio: str      # e.g., "1:2:2"
    starter_weight_g: float
    flour_weight_g: float
    water_weight_g: float
    flour_type: str  # e.g., "bread", "whole_wheat", "rye"
    water_temp_c: float
    ambient_temp_c: float
    notes: Optional[str] = None

    @property
    def hydration_pct(self) -> float:
        """Calculate hydration percentage (water / flour * 100)."""
        if self.flour_weight_g == 0:
            return 0.0
        return round((self.water_weight_g / self.flour_weight_g) * 100, 1)

    @property
    def total_weight_g(self) -> float:
        """Total weight of the feed (starter + flour + water)."""
        return round(self.starter_weight_g + self.flour_weight_g + self.water_weight_g, 1)

    @property
    def inoculation_pct(self) -> float:
        """Inoculation percentage (starter / (flour + water) * 100)."""
        total_flour_water = self.flour_weight_g + self.water_weight_g
        if total_flour_water == 0:
            return 0.0
        return round((self.starter_weight_g / total_flour_water) * 100, 1)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["hydration_pct"] = self.hydration_pct
        d["total_weight_g"] = self.total_weight_g
        d["inoculation_pct"] = self.inoculation_pct
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "Feed":
        return cls(
            id=data["id"],
            timestamp=data["timestamp"],
            ratio=data["ratio"],
            starter_weight_g=data["starter_weight_g"],
            flour_weight_g=data["flour_weight_g"],
            water_weight_g=data["water_weight_g"],
            flour_type=data["flour_type"],
            water_temp_c=data["water_temp_c"],
            ambient_temp_c=data["ambient_temp_c"],
            notes=data.get("notes"),
        )


class FeedStore:
    """File-based store for feeds."""

    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.feeds_file = os.path.join(data_dir, "feeds.json")
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.feeds_file):
            with open(self.feeds_file, "w") as f:
                json.dump([], f)

    def load(self) -> list[Feed]:
        with open(self.feeds_file, "r") as f:
            data = json.load(f)
        return [Feed.from_dict(d) for d in data]

    def save(self, feeds: list[Feed]):
        with open(self.feeds_file, "w") as f:
            json.dump([f.to_dict() for f in feeds], f, indent=2)

    def add(self, feed: Feed):
        feeds = self.load()
        feeds.append(feed)
        self.save(feeds)

    def get(self, feed_id: str) -> Optional[Feed]:
        for feed in self.load():
            if feed.id == feed_id:
                return feed
        return None

    def list_recent(self, limit: int = 20) -> list[Feed]:
        feeds = self.load()
        feeds.sort(key=lambda f: f.timestamp, reverse=True)
        return feeds[:limit]
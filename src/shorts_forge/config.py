"""Project configuration: load and validate a JSON scene script."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

SCENE_TYPES = {"hook", "tier", "timeline", "punchline", "endcard"}


@dataclass
class Caption:
    at: float  # fraction of the line's narration, 0..1
    text: str
    accent: bool = False


@dataclass
class Tier:
    label: str        # e.g. "₹1 CRORE"
    short: str        # e.g. "₹1 Cr"
    days: int         # days to spend it at the daily rate

    @property
    def years(self) -> float:
        return self.days / 365.0

    @property
    def years_label(self) -> str:
        return f"{self.years:.1f}"


@dataclass
class Line:
    say: str
    scene: str = "hook"
    tier: int | None = None
    captions: list[Caption] = field(default_factory=list)
    stages: list[str] = field(default_factory=list)      # timeline scene
    left: str = ""                                        # punchline scene
    right: str = ""
    word: str = ""


@dataclass
class ProjectConfig:
    title: str
    brand: str
    tagline: str = ""
    daily_label: str = "₹1 LAKH"
    symbol: str = "₹"
    voice: str = "hi-IN-SwaraNeural"
    voice_rate: str = "+0%"   # normal 1x speed by default
    tiers: list[Tier] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectConfig":
        if not isinstance(data, dict):
            raise ValueError("config must be a JSON object")
        for key in ("title", "brand", "lines"):
            if not data.get(key):
                raise ValueError(f"config is missing required field: {key}")
        voice = data.get("voice") or {}
        tiers = [Tier(label=t["label"], short=t.get("short", t["label"]),
                      days=int(t["days"])) for t in data.get("tiers", [])]
        lines = []
        for i, raw in enumerate(data["lines"]):
            if not raw.get("say"):
                raise ValueError(f"line {i + 1} is missing 'say' text")
            scene = raw.get("scene", "hook")
            if scene not in SCENE_TYPES:
                raise ValueError(f"line {i + 1}: unknown scene {scene!r} "
                                 f"(choose from {sorted(SCENE_TYPES)})")
            tier = raw.get("tier")
            if scene == "tier" and (tier is None or not 0 <= tier < len(tiers)):
                raise ValueError(f"line {i + 1}: tier scene needs a valid "
                                 f"'tier' index (0..{len(tiers) - 1})")
            captions = [Caption(at=float(c.get("at", 0.0)), text=c["text"],
                                accent=bool(c.get("accent", False)))
                        for c in raw.get("captions", [])]
            for c in captions:
                if not 0.0 <= c.at <= 1.0:
                    raise ValueError(f"line {i + 1}: caption 'at' must be 0..1")
            lines.append(Line(
                say=raw["say"], scene=scene, tier=tier, captions=captions,
                stages=list(raw.get("stages", [])),
                left=raw.get("left", ""), right=raw.get("right", ""),
                word=raw.get("word", "")))
        return cls(
            title=data["title"], brand=data["brand"],
            tagline=data.get("tagline", ""),
            daily_label=data.get("daily_label", "₹1 LAKH"),
            symbol=data.get("symbol", "₹"),
            voice=voice.get("name", "hi-IN-SwaraNeural"),
            voice_rate=voice.get("rate", "+0%"),
            tiers=tiers, lines=lines)

    @classmethod
    def load(cls, path: str | Path) -> "ProjectConfig":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

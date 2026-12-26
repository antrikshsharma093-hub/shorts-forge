import json
import unittest
from pathlib import Path

from shorts_forge.config import Caption, ProjectConfig, Tier
from shorts_forge.timing import caption_at, compute_timeline, ease, format_number

EXAMPLE = Path(__file__).parent.parent / "examples" / "wealth-scale.json"


class ConfigTests(unittest.TestCase):
    def test_example_loads(self):
        cfg = ProjectConfig.load(EXAMPLE)
        self.assertEqual(len(cfg.lines), 7)
        self.assertEqual(len(cfg.tiers), 3)
        self.assertEqual(cfg.voice_rate, "+0%")  # normal 1x speed

    def test_missing_brand_rejected(self):
        with self.assertRaises(ValueError):
            ProjectConfig.from_dict({"title": "x", "lines": [{"say": "hi"}]})

    def test_unknown_scene_rejected(self):
        with self.assertRaises(ValueError):
            ProjectConfig.from_dict({
                "title": "x", "brand": "y",
                "lines": [{"say": "hi", "scene": "spaceship"}]})

    def test_tier_scene_needs_valid_tier(self):
        with self.assertRaises(ValueError):
            ProjectConfig.from_dict({
                "title": "x", "brand": "y", "tiers": [],
                "lines": [{"say": "hi", "scene": "tier", "tier": 0}]})

    def test_example_is_valid_json_with_maths(self):
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        days = [t["days"] for t in data["tiers"]]
        self.assertEqual(days, [100, 1000, 10000])  # ₹1L/day spend-down


class MathsTests(unittest.TestCase):
    def test_years_label(self):
        self.assertEqual(Tier("₹10 CRORE", "₹10 Cr", 1000).years_label, "2.7")
        self.assertEqual(Tier("₹100 CRORE", "₹100 Cr", 10000).years_label, "27.4")

    def test_format_number(self):
        self.assertEqual(format_number(10000), "10,000")
        self.assertEqual(format_number(999.6), "1,000")


class TimingTests(unittest.TestCase):
    def test_timeline_starts_and_total(self):
        starts, total = compute_timeline([2.0, 3.0], intro=0.3, gap=0.4,
                                         end_hold=2.0)
        self.assertAlmostEqual(starts[0], 0.3)
        self.assertAlmostEqual(starts[1], 2.7)
        self.assertAlmostEqual(total, 0.3 + 2.0 + 0.4 + 3.0 + 2.0)

    def test_caption_switches_at_threshold(self):
        caps = [Caption(0.0, "first"), Caption(0.45, "second", accent=True)]
        self.assertEqual(caption_at(caps, 0.44).text, "first")
        self.assertEqual(caption_at(caps, 0.45).text, "second")
        self.assertTrue(caption_at(caps, 0.9).accent)

    def test_ease_bounds(self):
        self.assertEqual(ease(-1), 0.0)
        self.assertEqual(ease(2), 1.0)


if __name__ == "__main__":
    unittest.main()

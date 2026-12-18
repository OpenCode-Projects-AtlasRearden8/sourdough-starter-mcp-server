"""Schema and integration tests for the sourdough MCP server."""

import json
import tempfile
import os

import pytest

from sourdough_mcp.feeds import Feed, FeedStore
from sourdough_mcp.formulas import Formula, FormulaStore
from sourdough_mcp.crumb_notes import CrumbNote, CrumbNoteStore
from sourdough_mcp import scheduling


class TestFeedSchema:
    def test_feed_creation(self):
        feed = Feed(
            id="f1",
            timestamp="2026-01-15T08:00:00Z",
            ratio="1:2:2",
            starter_weight_g=50.0,
            flour_weight_g=100.0,
            water_weight_g=100.0,
            flour_type="bread",
            water_temp_c=25.0,
            ambient_temp_c=22.0,
            notes="Active, bubbly",
        )
        assert feed.id == "f1"
        assert feed.hydration_pct == 100.0
        assert feed.total_weight_g == 250.0
        assert feed.inoculation_pct == 25.0  # 50 / (100+100) * 100

    def test_feed_to_from_dict(self):
        feed = Feed(
            id="f2",
            timestamp="2026-01-15T08:00:00Z",
            ratio="1:1:1",
            starter_weight_g=30.0,
            flour_weight_g=30.0,
            water_weight_g=30.0,
            flour_type="rye",
            water_temp_c=24.0,
            ambient_temp_c=21.0,
        )
        d = feed.to_dict()
        assert d["hydration_pct"] == 100.0
        assert d["total_weight_g"] == 90.0

        restored = Feed.from_dict(d)
        assert restored.id == feed.id
        assert restored.hydration_pct == feed.hydration_pct

    def test_feed_store_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = FeedStore(tmp)
            feed = Feed(
                id="f3",
                timestamp="2026-01-15T08:00:00Z",
                ratio="1:2:2",
                starter_weight_g=50.0,
                flour_weight_g=100.0,
                water_weight_g=100.0,
                flour_type="bread",
                water_temp_c=25.0,
                ambient_temp_c=22.0,
            )
            store.add(feed)
            loaded = store.get("f3")
            assert loaded is not None
            assert loaded.id == "f3"
            assert loaded.hydration_pct == 100.0


class TestFormulaSchema:
    def test_formula_creation(self):
        f = Formula(
            id="form1",
            name="Classic Country",
            description="Everyday loaf",
            water_pct=68.0,
            salt_pct=2.0,
            starter_pct=18.0,
        )
        assert f.hydration == 68.0
        weights = f.scaled_weights(500.0)
        assert weights["flour_g"] == 500.0
        assert weights["water_g"] == 340.0
        assert weights["salt_g"] == 10.0
        assert weights["starter_g"] == 90.0

    def test_formula_store_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = FormulaStore(tmp)
            f1 = Formula(id="a", name="Test", water_pct=65.0)
            f2 = Formula(id="b", name="Test", water_pct=70.0)  # same name
            store.add(f1)
            store.add(f2)
            all_formulas = store.list_all()
            assert len(all_formulas) == 1
            assert all_formulas[0].water_pct == 70.0  # updated


class TestCrumbNoteSchema:
    def test_crumb_note_creation(self):
        n = CrumbNote(
            id="n1",
            timestamp="2026-01-16T14:00:00Z",
            formula_id="form1",
            formula_name="Classic Country",
            bulk_ferment_hours=4.5,
            bulk_ferment_temp_c=24.0,
            proof_hours=2.0,
            proof_temp_c=22.0,
            proof_method="banneton",
            bake_temp_c=230.0,
            bake_time_min=40,
            steam=True,
            oven_spring=4,
            crumb_structure=4,
            crust_color=5,
            flavor=5,
            overall_score=5,
            notes="Great oven spring",
        )
        assert n.total_ferment_hours == 6.5

    def test_crumb_store_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = CrumbNoteStore(tmp)
            for i in range(3):
                n = CrumbNote(
                    id=f"n{i}",
                    timestamp="2026-01-16T14:00:00Z",
                    formula_id="form1",
                    formula_name="Classic",
                    bulk_ferment_hours=4.0,
                    bulk_ferment_temp_c=24.0,
                    proof_hours=2.0,
                    proof_temp_c=22.0,
                    proof_method="banneton",
                    bake_temp_c=230.0,
                    bake_time_min=40,
                    steam=True,
                    oven_spring=4,
                    crumb_structure=4,
                    crust_color=5,
                    flavor=5,
                    overall_score=[4, 5, 5][i],  # 4, 5, 5 -> avg 4.67
                )
                store.add(n)
            stats = store.stats_for_formula("form1")
            assert stats["bakes"] == 3
            assert stats["avg_overall"] == 4.7  # (4+5+5)/3 rounded to 1 dp
            assert stats["best_bake"] in ("n1", "n2")


class TestScheduling:
    def test_predict_rise(self):
        # At 25C, 20% inoc, 65% hyd -> ~8h base
        hrs = scheduling.predict_rise_time(65.0, 25.0, 20.0)
        assert hrs == 8.0

    def test_predict_rise_warmer_faster(self):
        hrs_25 = scheduling.predict_rise_time(65.0, 25.0, 20.0)
        hrs_30 = scheduling.predict_rise_time(65.0, 30.0, 20.0)
        assert hrs_30 < hrs_25

    def test_suggest_temp_for_window(self):
        temp = scheduling.suggest_temperature_for_window(4.0, 65.0, 20.0)
        assert temp > 25.0  # Need warmer for 4h target
        temp2 = scheduling.suggest_temperature_for_window(12.0, 65.0, 20.0)
        assert temp2 < 25.0  # Need cooler for 12h target

    def test_adjust_hydration(self):
        result = scheduling.adjust_hydration(current_water_g=325.0, current_flour_g=500.0, target_hydration_pct=75.0)
        assert result["current_hydration_pct"] == 65.0
        assert result["new_water_g"] == 375.0
        assert result["delta_water_g"] == 50.0

    def test_scale_recipe(self):
        result = scheduling.scale_recipe(500.0, 68.0, 2.0, 18.0)
        assert result == {"flour_g": 500.0, "water_g": 340.0, "salt_g": 10.0, "starter_g": 90.0}

    def test_schedule_forecast(self):
        result = scheduling.schedule_forecast("2026-01-16T08:00:00Z", 4.5, 2.0)
        assert "mix_start" in result
        assert "bulk_end" in result
        assert "proof_end" in result
        assert "bake_ready" in result


class TestIntegration:
    def test_full_workflow(self):
        """Simulate a baker's workflow: feed -> formula -> bake -> export."""
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["SOURDOUGH_DATA_DIR"] = tmp
            feed_store = FeedStore(tmp)
            formula_store = FormulaStore(tmp)
            crumb_store = CrumbNoteStore(tmp)

            # Record a feed
            feed = Feed(
                id="feed1",
                timestamp="2026-01-15T08:00:00Z",
                ratio="1:2:2",
                starter_weight_g=50.0,
                flour_weight_g=100.0,
                water_weight_g=100.0,
                flour_type="bread",
                water_temp_c=25.0,
                ambient_temp_c=22.0,
            )
            feed_store.add(feed)

            # Create formula informed by feed
            formula = Formula(
                id="form1",
                name="Test Loaf",
                feeds=["feed1"],
                water_pct=68.0,
                salt_pct=2.0,
                starter_pct=20.0,
            )
            formula_store.add(formula)

            # Record bake outcome
            crumb = CrumbNote(
                id="bake1",
                timestamp="2026-01-16T14:00:00Z",
                formula_id="form1",
                formula_name="Test Loaf",
                bulk_ferment_hours=4.5,
                bulk_ferment_temp_c=24.0,
                proof_hours=2.0,
                proof_temp_c=22.0,
                proof_method="banneton",
                bake_temp_c=230.0,
                bake_time_min=40,
                steam=True,
                oven_spring=5,
                crumb_structure=4,
                crust_color=5,
                flavor=5,
                overall_score=5,
            )
            crumb_store.add(crumb)

            # Export
            exports = {
                "feeds": [f.to_dict() for f in feed_store.load()],
                "formulas": [f.to_dict() for f in formula_store.load()],
                "crumb_notes": [n.to_dict() for n in crumb_store.load()],
            }
            assert len(exports["feeds"]) == 1
            assert len(exports["formulas"]) == 1
            assert len(exports["crumb_notes"]) == 1

            # Stats
            stats = crumb_store.stats_for_formula("form1")
            assert stats["bakes"] == 1
            assert stats["avg_overall"] == 5.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
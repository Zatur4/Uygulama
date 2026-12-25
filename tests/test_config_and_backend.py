"""Ayar kaydı (JSON) ve soyut arka uç testleri."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from src.backend import LocalStubBackend
from src.config_store import config_from_dict, config_to_dict, load_config, save_config
from src.game_data import DEFAULT_FILTER_VNUMS
from src.models import AutoHuntConfig, AutoHuntState, ItemFilter, Vec2, Waypoint


class TestConfigAndBackend(unittest.TestCase):
    def test_config_roundtrip_json(self) -> None:
        cfg = AutoHuntConfig(
            enabled=True,
            selected_metin_vnums={8001, 8006},
            item_filter=ItemFilter([27993, None, 27994]),
            waypoints=[Waypoint(Vec2(120.0, 240.0), "Merkez")],
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            save_config(cfg, path)
            loaded = load_config(path)

        # Güvenlik için açılışta oto av her zaman kapalı yüklenir
        self.assertFalse(loaded.enabled)
        self.assertEqual(loaded.selected_metin_vnums, {8001, 8006})
        self.assertEqual(loaded.item_filter.slots, [27993, None, 27994])
        self.assertEqual(len(loaded.waypoints), 1)
        self.assertEqual(loaded.waypoints[0].pos.to_int_tuple(), (120, 240))
        self.assertEqual(loaded.waypoints[0].label, "Merkez")

    def test_config_filters_invalid_vnums(self) -> None:
        loaded = config_from_dict(
            {
                "selected_metin_vnums": [8001, 999999, "bad"],
                "item_filter_slots": [27992, 888888, None, 27993],
                "waypoints": [{"x": 10, "y": 20}, {"x": "oops", "y": 30}],
            }
        )
        self.assertEqual(loaded.selected_metin_vnums, {8001})
        self.assertEqual(loaded.item_filter.slots, [27992, None, None])
        self.assertEqual(len(loaded.waypoints), 1)

    def test_missing_or_corrupt_config_returns_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = load_config(Path(tmp) / "nope.json")
            self.assertEqual(missing.item_filter.slots, DEFAULT_FILTER_VNUMS)

            corrupt_path = Path(tmp) / "bad.json"
            corrupt_path.write_text("{broken json", encoding="utf-8")
            corrupt = load_config(corrupt_path)
            self.assertEqual(corrupt.item_filter.slots, DEFAULT_FILTER_VNUMS)

    def test_local_stub_backend_lifecycle(self) -> None:
        backend = LocalStubBackend()
        cfg = AutoHuntConfig(item_filter=ItemFilter(DEFAULT_FILTER_VNUMS))

        ok, msg = backend.start(cfg)
        self.assertFalse(ok)
        self.assertIn("metin", msg.lower())

        cfg.selected_metin_vnums = {8001}
        cfg.waypoints = [Waypoint(Vec2(100, 100), "N1")]
        ok, _ = backend.start(cfg)
        self.assertTrue(ok)
        self.assertEqual(backend.get_snapshot().state, AutoHuntState.PATROLLING)

        ok, msg = backend.notify_manual_input()
        self.assertTrue(ok)
        self.assertIn("Manuel", msg)
        self.assertEqual(backend.get_snapshot().state, AutoHuntState.IDLE)

    def test_config_to_dict_forces_disabled(self) -> None:
        cfg = AutoHuntConfig(enabled=True)
        self.assertFalse(config_to_dict(cfg)["enabled"])


if __name__ == "__main__":
    unittest.main()

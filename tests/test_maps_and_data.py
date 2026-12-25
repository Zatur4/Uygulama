"""Harita verisi, koordinat donusumu ve genisletilmis metin/esya testleri."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from src.config_store import config_from_dict, load_config, save_config
from src.game_data import ITEM_PROTOS, METIN_PROTOS, find_item_vnums_by_name, find_metin_vnums_by_name
from src.maps_data import MAPS, format_map_option, get_map_info, parse_map_option
from src.models import AutoHuntConfig


class TestMapsAndExpandedData(unittest.TestCase):
    def test_all_maps_have_valid_dimensions_and_metins(self) -> None:
        self.assertGreaterEqual(len(MAPS), 20)
        for code, info in MAPS.items():
            self.assertEqual(code, info.code)
            self.assertGreater(info.max_local_x, 0)
            self.assertGreater(info.max_local_y, 0)
            self.assertEqual(parse_map_option(format_map_option(info)), code)
            for vnum in info.metin_vnums:
                self.assertIn(vnum, METIN_PROTOS)

    def test_local_global_coord_roundtrip(self) -> None:
        yongan = get_map_info("metin2_map_a1")
        gx, gy = yongan.local_to_global(500, 600)
        self.assertEqual((gx, gy), (409600 + 50000, 896000 + 60000))
        self.assertEqual(yongan.global_to_local(gx, gy), (500, 600))
        self.assertTrue(yongan.is_within_bounds(500, 600))
        self.assertFalse(yongan.is_within_bounds(5000, 600))

    def test_all_classic_and_high_level_metins_present(self) -> None:
        levels = {proto.level for proto in METIN_PROTOS.values()}
        for expected_level in (5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 105, 120):
            self.assertIn(expected_level, levels)
        self.assertIn(8001, find_metin_vnums_by_name("üzüntü"))
        self.assertIn(8027, find_metin_vnums_by_name("8027"))
        self.assertIn(8061, find_metin_vnums_by_name("120"))

    def test_expanded_items_present(self) -> None:
        self.assertGreaterEqual(len(ITEM_PROTOS), 25)
        self.assertIn(50513, find_item_vnums_by_name("ruh taşı"))
        self.assertIn(25040, find_item_vnums_by_name("kutsama kağıdı"))
        self.assertIn(71084, find_item_vnums_by_name("efsun"))
        self.assertIn(30006, find_item_vnums_by_name("ork dişi"))

    def test_selected_map_persisted_in_config(self) -> None:
        cfg = AutoHuntConfig(selected_map_code="metin2_map_trent02")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            save_config(cfg, path)
            loaded = load_config(path)
        self.assertEqual(loaded.selected_map_code, "metin2_map_trent02")

        fallback = config_from_dict({"selected_map_code": "olmayan_harita"})
        self.assertEqual(fallback.selected_map_code, "metin2_map_a1")

    def test_bakra_map_image_detected(self) -> None:
        bakra = get_map_info("metin2_map_c3")
        img_path = bakra.find_image_path()
        self.assertIsNotNone(img_path)
        assert img_path is not None
        self.assertTrue(img_path.exists())
        self.assertEqual(img_path.stem, "metin2_map_c3")


if __name__ == "__main__":
    unittest.main()

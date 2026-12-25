"""Veri modelleri ve oyun verisi birim testleri."""

from __future__ import annotations

import unittest

from src.game_data import (
    DEFAULT_FILTER_VNUMS,
    ITEM_PROTOS,
    METIN_PROTOS,
    find_item_vnums_by_name,
    find_metin_vnums_by_name,
    get_item_proto,
    get_metin_proto,
)
from src.models import (
    AutoHuntConfig,
    AutoHuntState,
    Character,
    GroundItem,
    Inventory,
    ItemFilter,
    MetinInstance,
    Vec2,
    Waypoint,
)


class TestModelsAndGameData(unittest.TestCase):
    def test_vec2_distance(self) -> None:
        a = Vec2(0.0, 0.0)
        b = Vec2(3.0, 4.0)
        self.assertAlmostEqual(a.distance_to(b), 5.0)
        self.assertEqual(b.to_int_tuple(), (3, 4))

    def test_metin_availability(self) -> None:
        proto = get_metin_proto(8001)
        metin = MetinInstance(instance_id=1, proto=proto, pos=Vec2(100, 120))
        self.assertEqual(metin.hp, proto.max_hp)
        self.assertTrue(metin.is_available)
        self.assertTrue(metin.is_available_for("Savasci"))

        metin.engaged_by = "DigerOyuncu"
        self.assertFalse(metin.is_available)
        self.assertFalse(metin.is_available_for("Savasci"))
        self.assertTrue(metin.is_available_for("DigerOyuncu"))

        metin.engaged_by = None
        metin.alive = False
        self.assertFalse(metin.is_available)

    def test_item_filter_three_slots(self) -> None:
        item_filter = ItemFilter(DEFAULT_FILTER_VNUMS)
        self.assertEqual(len(item_filter.slots), 3)
        self.assertTrue(item_filter.matches(27992))  # Beyaz İnci
        self.assertTrue(item_filter.matches(27993))  # Mavi İnci
        self.assertTrue(item_filter.matches(27994))  # Kırmızı İnci
        self.assertFalse(item_filter.matches(27001))  # Kırmızı İksir

        item_filter.clear_slot(1)
        self.assertFalse(item_filter.matches(27992))
        with self.assertRaises(IndexError):
            item_filter.set_slot(3, 27987)

    def test_inventory_stacking_and_full(self) -> None:
        inv = Inventory(capacity=2)
        pearl = get_item_proto(27993)
        sword = get_item_proto(10)  # max_stack=1

        self.assertTrue(inv.add_item(pearl, 150))
        self.assertEqual(inv.used_slots, 1)
        self.assertTrue(inv.add_item(pearl, 50))
        self.assertEqual(inv.used_slots, 1)
        self.assertEqual(inv.count_of(27993), 200)

        self.assertTrue(inv.add_item(sword, 1))
        self.assertTrue(inv.is_full)
        self.assertFalse(inv.can_add(sword, 1))
        self.assertFalse(inv.add_item(sword, 1))

    def test_game_data_lookups_and_drop_integrity(self) -> None:
        self.assertIn(8006, find_metin_vnums_by_name("karanlık"))
        self.assertIn(8006, find_metin_vnums_by_name("KARANLIK"))
        self.assertIn(27993, find_item_vnums_by_name("mavi inci"))
        self.assertIn(27987, find_item_vnums_by_name("İSTİRİDYE"))
        self.assertIn(27987, find_item_vnums_by_name("istiridye"))
        for metin_proto in METIN_PROTOS.values():
            for item_vnum, chance in metin_proto.drop_table:
                self.assertIn(item_vnum, ITEM_PROTOS)
                self.assertGreater(chance, 0.0)
                self.assertLessEqual(chance, 1.0)

    def test_character_and_config_defaults(self) -> None:
        char = Character(name="TestOyuncu", pos=Vec2(50, 60))
        item = GroundItem(drop_id=1, proto=get_item_proto(27994), pos=Vec2(80, 90))
        cfg = AutoHuntConfig(
            enabled=False,
            selected_metin_vnums={8001, 8005},
            item_filter=ItemFilter(DEFAULT_FILTER_VNUMS),
            waypoints=[Waypoint(Vec2(100, 100), "Nokta 1")],
        )
        self.assertEqual(AutoHuntState.IDLE.value, "BOSTA")
        self.assertEqual(char.name, "TestOyuncu")
        self.assertEqual(item.vnum, 27994)
        self.assertEqual(len(cfg.waypoints), 1)


if __name__ == "__main__":
    unittest.main()

"""AutoHuntConfig ayarlarını JSON dosyasına kaydetme ve yükleme modülü."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.game_data import DEFAULT_FILTER_VNUMS, ITEM_PROTOS, METIN_PROTOS
from src.maps_data import DEFAULT_MAP_CODE, MAPS
from src.models import AutoHuntConfig, ItemFilter, Vec2, Waypoint


DEFAULT_CONFIG_PATH = Path("config.json")


def config_to_dict(config: AutoHuntConfig) -> dict[str, Any]:
    """AutoHuntConfig nesnesini JSON uyumlu sözlüğe dönüştürür."""
    return {
        "enabled": False,  # Güvenlik için açılışta her zaman kapalı başlar
        "selected_map_code": config.selected_map_code,
        "selected_metin_vnums": sorted(config.selected_metin_vnums),
        "item_filter_slots": list(config.item_filter.slots),
        "waypoints": [
            {"x": wp.pos.x, "y": wp.pos.y, "label": wp.label}
            for wp in config.waypoints
        ],
    }


def config_from_dict(data: dict[str, Any]) -> AutoHuntConfig:
    """JSON sözlüğünden doğrulanmış AutoHuntConfig nesnesi üretir."""
    raw_metins = data.get("selected_metin_vnums", [])
    selected_metins = {
        int(vnum) for vnum in raw_metins if isinstance(vnum, int) and vnum in METIN_PROTOS
    }

    raw_slots = data.get("item_filter_slots", DEFAULT_FILTER_VNUMS)
    slots: list[int | None] = []
    for raw in list(raw_slots)[: ItemFilter.SLOT_COUNT]:
        if raw is None:
            slots.append(None)
        elif isinstance(raw, int) and raw in ITEM_PROTOS:
            slots.append(raw)
        else:
            slots.append(None)
    while len(slots) < ItemFilter.SLOT_COUNT:
        slots.append(None)

    waypoints: list[Waypoint] = []
    for item in data.get("waypoints", []):
        if not isinstance(item, dict):
            continue
        x = item.get("x")
        y = item.get("y")
        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
            waypoints.append(Waypoint(pos=Vec2(float(x), float(y)), label=str(item.get("label", ""))))

    raw_map = data.get("selected_map_code", DEFAULT_MAP_CODE)
    selected_map_code = raw_map if isinstance(raw_map, str) and raw_map in MAPS else DEFAULT_MAP_CODE

    return AutoHuntConfig(
        enabled=False,
        selected_map_code=selected_map_code,
        selected_metin_vnums=selected_metins,
        item_filter=ItemFilter(slots),
        waypoints=waypoints,
    )


def default_config() -> AutoHuntConfig:
    """İlk açılışta kullanılan varsayılan ayarlar."""
    return AutoHuntConfig(
        enabled=False,
        selected_map_code=DEFAULT_MAP_CODE,
        selected_metin_vnums=set(),
        item_filter=ItemFilter(DEFAULT_FILTER_VNUMS),
        waypoints=[],
    )


def save_config(config: AutoHuntConfig, path: Path = DEFAULT_CONFIG_PATH) -> Path:
    """Ayarları UTF-8 JSON dosyasına kaydeder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(config_to_dict(config), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return path


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AutoHuntConfig:
    """JSON dosyasından ayarları okur; dosya yoksa veya bozuksa varsayılanı döner."""
    if not path.exists():
        return default_config()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default_config()
    if not isinstance(data, dict):
        return default_config()
    return config_from_dict(data)

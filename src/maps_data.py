"""Standart Metin2 harita bilgileri (atlasinfo.txt / Setting.txt uyumlu).

Not:
- Koordinat ve sektör boyutları (1 sektör = 256 yerel birim / 25600 sunucu birimi)
  standart Metin2 `atlasinfo.txt` değerlerine göre tanımlanmıştır.
- Telifli oyun görselleri indirilip paketlenmemiştir. İsterseniz kendi sunucunuzun
  PNG harita görselini `assets/maps/<map_code>.png` yoluna koyduğunuzda arayüz
  otomatik olarak arka planda gösterir; dosya yoksa koordinat ızgarası çizilir.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


UNITS_PER_SECTOR_LOCAL = 256
UNITS_PER_SECTOR_GLOBAL = 25600
MAP_IMAGES_DIR = Path("assets/maps")
SUPPORTED_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


@dataclass(frozen=True, slots=True)
class MapInfo:
    """Tek bir Metin2 haritasının yapılandırılmış meta verisi."""

    code: str
    name: str
    map_index: int
    base_x: int
    base_y: int
    width_sectors: int
    height_sectors: int
    group: str
    level_hint: str
    metin_vnums: tuple[int, ...] = ()

    @property
    def max_local_x(self) -> int:
        return self.width_sectors * UNITS_PER_SECTOR_LOCAL

    @property
    def max_local_y(self) -> int:
        return self.height_sectors * UNITS_PER_SECTOR_LOCAL

    def local_to_global(self, local_x: float, local_y: float) -> tuple[int, int]:
        """Minimap yerel (x, y) koordinatını sunucu PIXEL_POSITION değerine çevirir."""
        return (
            self.base_x + round(local_x * 100),
            self.base_y + round(local_y * 100),
        )

    def global_to_local(self, global_x: float, global_y: float) -> tuple[int, int]:
        """Sunucu global PIXEL_POSITION değerini yerel minimap (x, y) değerine çevirir."""
        return (
            round((global_x - self.base_x) / 100),
            round((global_y - self.base_y) / 100),
        )

    def is_within_bounds(self, local_x: float, local_y: float) -> bool:
        return 0 <= local_x <= self.max_local_x and 0 <= local_y <= self.max_local_y

    @property
    def image_path(self) -> Path:
        for ext in SUPPORTED_IMAGE_EXTENSIONS:
            candidate = MAP_IMAGES_DIR / f"{self.code}{ext}"
            if candidate.exists():
                return candidate
        return MAP_IMAGES_DIR / f"{self.code}.png"

    def find_image_path(self) -> Path | None:
        for ext in SUPPORTED_IMAGE_EXTENSIONS:
            candidate = MAP_IMAGES_DIR / f"{self.code}{ext}"
            if candidate.exists():
                return candidate
        return None


MAPS: dict[str, MapInfo] = {
    # 1. Köyler
    "metin2_map_a1": MapInfo(
        code="metin2_map_a1",
        name="Yongan (Shinsoo 1. Köy)",
        map_index=1,
        base_x=409600,
        base_y=896000,
        width_sectors=4,
        height_sectors=5,
        group="1. Köyler",
        level_hint="Lv 1-25",
        metin_vnums=(8001, 8002, 8003, 8004, 8005),
    ),
    "metin2_map_b1": MapInfo(
        code="metin2_map_b1",
        name="Joan (Chunjo 1. Köy)",
        map_index=21,
        base_x=0,
        base_y=102400,
        width_sectors=4,
        height_sectors=5,
        group="1. Köyler",
        level_hint="Lv 1-25",
        metin_vnums=(8001, 8002, 8003, 8004, 8005),
    ),
    "metin2_map_c1": MapInfo(
        code="metin2_map_c1",
        name="Pyungmoo (Jinno 1. Köy)",
        map_index=41,
        base_x=921600,
        base_y=204800,
        width_sectors=4,
        height_sectors=5,
        group="1. Köyler",
        level_hint="Lv 1-25",
        metin_vnums=(8001, 8002, 8003, 8004, 8005),
    ),
    # 2. Köyler
    "metin2_map_a3": MapInfo(
        code="metin2_map_a3",
        name="Jayang (Shinsoo 2. Köy)",
        map_index=3,
        base_x=307200,
        base_y=819200,
        width_sectors=4,
        height_sectors=4,
        group="2. Köyler",
        level_hint="Lv 20-35",
        metin_vnums=(8005, 8006, 8007),
    ),
    "metin2_map_b3": MapInfo(
        code="metin2_map_b3",
        name="Bokjung (Chunjo 2. Köy)",
        map_index=23,
        base_x=102400,
        base_y=204800,
        width_sectors=4,
        height_sectors=4,
        group="2. Köyler",
        level_hint="Lv 20-35",
        metin_vnums=(8005, 8006, 8007),
    ),
    "metin2_map_c3": MapInfo(
        code="metin2_map_c3",
        name="Bakra (Jinno 2. Köy)",
        map_index=43,
        base_x=819200,
        base_y=204800,
        width_sectors=4,
        height_sectors=4,
        group="2. Köyler",
        level_hint="Lv 20-35",
        metin_vnums=(8005, 8006, 8007),
    ),
    # Lonca bölgeleri
    "map_a2": MapInfo(
        code="map_a2",
        name="Jungrang (Shinsoo Lonca)",
        map_index=4,
        base_x=256000,
        base_y=665600,
        width_sectors=6,
        height_sectors=6,
        group="Lonca Bölgeleri",
        level_hint="Lv 10-30",
        metin_vnums=(),
    ),
    "map_b2": MapInfo(
        code="map_b2",
        name="Waryong (Chunjo Lonca)",
        map_index=24,
        base_x=102400,
        base_y=51200,
        width_sectors=6,
        height_sectors=6,
        group="Lonca Bölgeleri",
        level_hint="Lv 10-30",
        metin_vnums=(),
    ),
    "map_c2": MapInfo(
        code="map_c2",
        name="Imha (Jinno Lonca)",
        map_index=44,
        base_x=665600,
        base_y=281600,
        width_sectors=6,
        height_sectors=6,
        group="Lonca Bölgeleri",
        level_hint="Lv 10-30",
        metin_vnums=(),
    ),
    # Orta / Yüksek Seviye Haritalar
    "map_n_threeway": MapInfo(
        code="map_n_threeway",
        name="Seungryong Vadisi",
        map_index=64,
        base_x=256000,
        base_y=665600,
        width_sectors=6,
        height_sectors=6,
        group="Orta Seviye",
        level_hint="Lv 30-55",
        metin_vnums=(8009,),
    ),
    "metin2_map_n_desert_01": MapInfo(
        code="metin2_map_n_desert_01",
        name="Yongbi Çölü",
        map_index=63,
        base_x=204800,
        base_y=486400,
        width_sectors=6,
        height_sectors=6,
        group="Orta Seviye",
        level_hint="Lv 35-55",
        metin_vnums=(8008, 8009, 8010),
    ),
    "map_n_snowm_01": MapInfo(
        code="map_n_snowm_01",
        name="Sohan Dağı",
        map_index=61,
        base_x=358400,
        base_y=153600,
        width_sectors=6,
        height_sectors=6,
        group="Orta Seviye",
        level_hint="Lv 45-70",
        metin_vnums=(8010, 8011, 8013),
    ),
    "metin2_map_n_flame_01": MapInfo(
        code="metin2_map_n_flame_01",
        name="Doyyumhwan (Ateş Diyarı)",
        map_index=62,
        base_x=588800,
        base_y=614400,
        width_sectors=6,
        height_sectors=6,
        group="Orta / Yüksek Seviye",
        level_hint="Lv 60-75",
        metin_vnums=(8014,),
    ),
    "metin2_map_milgyo": MapInfo(
        code="metin2_map_milgyo",
        name="Hwang Tapınağı",
        map_index=65,
        base_x=537600,
        base_y=51200,
        width_sectors=4,
        height_sectors=4,
        group="Orta Seviye",
        level_hint="Lv 45-65",
        metin_vnums=(),
    ),
    "metin2_map_deviltower1": MapInfo(
        code="metin2_map_deviltower1",
        name="Şeytan Kulesi",
        map_index=66,
        base_x=204800,
        base_y=665600,
        width_sectors=3,
        height_sectors=3,
        group="Zindan",
        level_hint="Lv 40-75",
        metin_vnums=(8010, 8011, 8012, 8013, 8014),
    ),
    "metin2_map_trent": MapInfo(
        code="metin2_map_trent",
        name="Hayalet Orman",
        map_index=67,
        base_x=768000,
        base_y=614400,
        width_sectors=3,
        height_sectors=3,
        group="Yüksek Seviye",
        level_hint="Lv 65-80",
        metin_vnums=(8024, 8025),
    ),
    "metin2_map_trent02": MapInfo(
        code="metin2_map_trent02",
        name="Kızıl Orman",
        map_index=68,
        base_x=921600,
        base_y=614400,
        width_sectors=3,
        height_sectors=3,
        group="Yüksek Seviye",
        level_hint="Lv 75-95",
        metin_vnums=(8026, 8027),
    ),
    # 90+ Beta / Efsunlu Haritalar
    "Metin2_map_CapeDragonHead": MapInfo(
        code="Metin2_map_CapeDragonHead",
        name="Ejderha Ateşi Burnu",
        map_index=301,
        base_x=1024000,
        base_y=1664000,
        width_sectors=6,
        height_sectors=6,
        group="90+ Haritalar",
        level_hint="Lv 90-105",
        metin_vnums=(8051, 8052),
    ),
    "metin2_map_BayBlackSand": MapInfo(
        code="metin2_map_BayBlackSand",
        name="Nefrit Körfezi",
        map_index=302,
        base_x=1049600,
        base_y=1510400,
        width_sectors=3,
        height_sectors=6,
        group="90+ Haritalar",
        level_hint="Lv 90-105",
        metin_vnums=(8052, 8053),
    ),
    "metin2_map_Mt_Thunder": MapInfo(
        code="metin2_map_Mt_Thunder",
        name="Yıldırım Dağları",
        map_index=303,
        base_x=1126400,
        base_y=1510400,
        width_sectors=4,
        height_sectors=6,
        group="90+ Haritalar",
        level_hint="Lv 95-110",
        metin_vnums=(8054, 8055),
    ),
    "metin2_map_dawnmistwood": MapInfo(
        code="metin2_map_dawnmistwood",
        name="Gautama Uçurumu",
        map_index=304,
        base_x=1177600,
        base_y=1664000,
        width_sectors=7,
        height_sectors=4,
        group="90+ Haritalar",
        level_hint="Lv 95-120",
        metin_vnums=(8054, 8056, 8059, 8061),
    ),
}

DEFAULT_MAP_CODE = "metin2_map_a1"


def get_map_info(map_code: str) -> MapInfo:
    return MAPS.get(map_code, MAPS[DEFAULT_MAP_CODE])


def format_map_option(map_info: MapInfo) -> str:
    return f"{map_info.name} [{map_info.code}] ({map_info.level_hint})"


def parse_map_option(label: str) -> str:
    if "[" in label and "]" in label:
        code = label.split("[", 1)[1].split("]", 1)[0].strip()
        if code in MAPS:
            return code
    return DEFAULT_MAP_CODE

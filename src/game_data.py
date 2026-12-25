"""Örnek Metin2 oyun verisi (mob_proto / item_proto karşılığı).

Not: Bu vnum ve isimler sunucu tarafındaki gerçek mob_proto / item_proto
veritabanına göre kolayca güncellenebilir. Görüntü tanıma veya ekran okuma
kullanılmaz; tüm tanıma doğrudan vnum ve isim verisiyle yapılır.
"""

from __future__ import annotations

from src.models import ItemProto, MetinProto


# Klasik Metin2 eşya vnum örnekleri
ITEM_PROTOS: dict[int, ItemProto] = {
    27992: ItemProto(vnum=27992, name="Beyaz İnci", max_stack=200),
    27993: ItemProto(vnum=27993, name="Mavi İnci", max_stack=200),
    27994: ItemProto(vnum=27994, name="Kırmızı İnci", max_stack=200),
    27987: ItemProto(vnum=27987, name="İstiridye", max_stack=200),
    50300: ItemProto(vnum=50300, name="Beceri Kitabı", max_stack=200),
    27001: ItemProto(vnum=27001, name="Kırmızı İksir (K)", max_stack=200),
    27002: ItemProto(vnum=27002, name="Kırmızı İksir (O)", max_stack=200),
    10: ItemProto(vnum=10, name="Kılıç +0", max_stack=1),
}

# Varsayılan 3 slot item filtresi (Plan.md örneğine uygun)
DEFAULT_FILTER_VNUMS: list[int] = [27993, 27992, 27994]  # Mavi, Beyaz, Kırmızı İnci


# Klasik Metin2 metin taşı vnum örnekleri
METIN_PROTOS: dict[int, MetinProto] = {
    8001: MetinProto(
        vnum=8001,
        name="Üzüntü Metini",
        level=5,
        max_hp=120,
        respawn_sec=10.0,
        drop_table=(
            (27992, 0.35),
            (27993, 0.30),
            (27994, 0.25),
            (27001, 0.70),
            (10, 0.45),
        ),
    ),
    8005: MetinProto(
        vnum=8005,
        name="Siyah Metin",
        level=25,
        max_hp=180,
        respawn_sec=12.0,
        drop_table=(
            (27992, 0.40),
            (27993, 0.40),
            (27994, 0.30),
            (27987, 0.50),
            (27002, 0.65),
        ),
    ),
    8006: MetinProto(
        vnum=8006,
        name="Karanlık Metin",
        level=30,
        max_hp=210,
        respawn_sec=12.0,
        drop_table=(
            (27992, 0.45),
            (27993, 0.45),
            (27994, 0.35),
            (50300, 0.55),
            (27002, 0.60),
        ),
    ),
    8007: MetinProto(
        vnum=8007,
        name="Kıskançlık Metini",
        level=35,
        max_hp=240,
        respawn_sec=14.0,
        drop_table=(
            (27992, 0.50),
            (27993, 0.50),
            (27994, 0.40),
            (50300, 0.60),
            (27987, 0.55),
        ),
    ),
    8009: MetinProto(
        vnum=8009,
        name="Gölge Metini",
        level=45,
        max_hp=300,
        respawn_sec=15.0,
        drop_table=(
            (27992, 0.55),
            (27993, 0.55),
            (27994, 0.50),
            (50300, 0.70),
            (10, 0.40),
        ),
    ),
    8010: MetinProto(
        vnum=8010,
        name="Dayanıklılık Metini",
        level=50,
        max_hp=340,
        respawn_sec=16.0,
        drop_table=(
            (27992, 0.60),
            (27993, 0.60),
            (27994, 0.55),
            (27987, 0.65),
            (50300, 0.75),
        ),
    ),
}


def get_metin_proto(vnum: int) -> MetinProto:
    return METIN_PROTOS[vnum]


def get_item_proto(vnum: int) -> ItemProto:
    return ITEM_PROTOS[vnum]


def _turkish_lower(text: str) -> str:
    """Türkçe karakterleri (İ/i, I/ı) doğru küçülten yardımcı fonksiyon."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def find_metin_vnums_by_name(query: str) -> list[int]:
    """İsim parçasına göre metin vnum listesi döndürür (Türkçe büyük/küçük harf duyarsız)."""
    q = _turkish_lower(query.strip())
    if not q:
        return list(METIN_PROTOS.keys())
    return [vnum for vnum, proto in METIN_PROTOS.items() if q in _turkish_lower(proto.name)]


def find_item_vnums_by_name(query: str) -> list[int]:
    """İsim parçasına göre eşya vnum listesi döndürür (Türkçe büyük/küçük harf duyarsız)."""
    q = _turkish_lower(query.strip())
    if not q:
        return list(ITEM_PROTOS.keys())
    return [vnum for vnum, proto in ITEM_PROTOS.items() if q in _turkish_lower(proto.name)]

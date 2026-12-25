"""Metin2 oyun verisi (mob_proto / item_proto karşılığı).

Not: Bu vnum ve isimler sunucu tarafındaki gerçek mob_proto / item_proto
veritabanına göre kolayca güncellenebilir. Görüntü tanıma veya ekran okuma
kullanılmaz; tüm tanıma doğrudan vnum ve isim verisiyle yapılır.
"""

from __future__ import annotations

from src.models import ItemProto, MetinProto


# Klasik Metin2 eşya vnum listesi (item_proto karşılığı)
ITEM_PROTOS: dict[int, ItemProto] = {
    # İnciler ve istiridye
    27992: ItemProto(vnum=27992, name="Beyaz İnci", max_stack=200),
    27993: ItemProto(vnum=27993, name="Mavi İnci", max_stack=200),
    27994: ItemProto(vnum=27994, name="Kırmızı İnci", max_stack=200),
    27987: ItemProto(vnum=27987, name="İstiridye", max_stack=200),
    # Değerli taş ve geliştirme eşyaları
    50513: ItemProto(vnum=50513, name="Ruh Taşı", max_stack=200),
    70102: ItemProto(vnum=70102, name="Zen Fasulyesi", max_stack=200),
    25040: ItemProto(vnum=25040, name="Kutsama Kağıdı", max_stack=200),
    25041: ItemProto(vnum=25041, name="Sihirli Metal", max_stack=200),
    70024: ItemProto(vnum=70024, name="Kutsama Küresi", max_stack=200),
    # Beceri ve efsun eşyaları
    50300: ItemProto(vnum=50300, name="Beceri Kitabı", max_stack=200),
    71001: ItemProto(vnum=71001, name="Kötü Ruh Kovma Kağıdı", max_stack=200),
    71094: ItemProto(vnum=71094, name="Münzevi Tavsiyesi", max_stack=200),
    71084: ItemProto(vnum=71084, name="Efsun Nesnesi", max_stack=200),
    71085: ItemProto(vnum=71085, name="Arttırma Kağıdı", max_stack=200),
    # Biyolog, +basma ve anahtarlar
    30006: ItemProto(vnum=30006, name="Ork Dişi", max_stack=200),
    30047: ItemProto(vnum=30047, name="Lanet Kitabı", max_stack=200),
    30050: ItemProto(vnum=30050, name="Buz Topu", max_stack=200),
    30073: ItemProto(vnum=30073, name="B. Domuzkuyruğu Kurdele+", max_stack=200),
    30179: ItemProto(vnum=30179, name="Kıvrık Anahtar", max_stack=200),
    # Zihin taşları (+4 örnekleri)
    28430: ItemProto(vnum=28430, name="Kavrama Taşı +4", max_stack=1),
    28442: ItemProto(vnum=28442, name="Savunma Taşı +4", max_stack=1),
    # İksirler
    27001: ItemProto(vnum=27001, name="Kırmızı İksir (K)", max_stack=200),
    27002: ItemProto(vnum=27002, name="Kırmızı İksir (O)", max_stack=200),
    27003: ItemProto(vnum=27003, name="Kırmızı İksir (B)", max_stack=200),
    27004: ItemProto(vnum=27004, name="Mavi İksir (K)", max_stack=200),
    27005: ItemProto(vnum=27005, name="Mavi İksir (O)", max_stack=200),
    27006: ItemProto(vnum=27006, name="Mavi İksir (B)", max_stack=200),
    27103: ItemProto(vnum=27103, name="Yeşil İksir (B)", max_stack=200),
    27106: ItemProto(vnum=27106, name="Mor İksir (B)", max_stack=200),
    # Yığınlanamayan test ekipmanı
    10: ItemProto(vnum=10, name="Kılıç +0", max_stack=1),
}

# Varsayılan 3 slot item filtresi (Plan.md örneğine uygun)
DEFAULT_FILTER_VNUMS: list[int] = [27993, 27992, 27994]  # Mavi, Beyaz, Kırmızı İnci


_DEFAULT_LOW_DROPS: tuple[tuple[int, float], ...] = (
    (27992, 0.20),
    (27993, 0.20),
    (27994, 0.15),
    (50300, 0.65),
    (27001, 0.70),
    (10, 0.35),
)

_DEFAULT_MID_DROPS: tuple[tuple[int, float], ...] = (
    (27992, 0.35),
    (27993, 0.35),
    (27994, 0.30),
    (50513, 0.25),
    (50300, 0.70),
    (25040, 0.20),
    (27987, 0.45),
)

_DEFAULT_HIGH_DROPS: tuple[tuple[int, float], ...] = (
    (27992, 0.50),
    (27993, 0.50),
    (27994, 0.45),
    (50513, 0.45),
    (25040, 0.35),
    (25041, 0.15),
    (70102, 0.35),
    (28430, 0.15),
)


# Seviye 5'ten Seviye 120'ye kadar Metin2 metin taşları (mob_proto vnum karşılığı)
METIN_PROTOS: dict[int, MetinProto] = {
    # Lv 5 - 35 (1. ve 2. Köyler)
    8001: MetinProto(8001, "Üzüntü Metini", 5, 120, 10.0, _DEFAULT_LOW_DROPS),
    8002: MetinProto(8002, "Dövüş Metini", 10, 140, 10.0, _DEFAULT_LOW_DROPS),
    8003: MetinProto(8003, "Savaş Metini", 15, 160, 10.0, _DEFAULT_LOW_DROPS),
    8004: MetinProto(8004, "Hırs Metini", 20, 180, 11.0, _DEFAULT_LOW_DROPS),
    8005: MetinProto(8005, "Siyah Metin", 25, 200, 12.0, _DEFAULT_LOW_DROPS),
    8006: MetinProto(8006, "Karanlık Metin", 30, 220, 12.0, _DEFAULT_MID_DROPS),
    8007: MetinProto(8007, "Kıskançlık Metini", 35, 240, 14.0, _DEFAULT_MID_DROPS),
    # Lv 40 - 70 (Orta Seviye Haritalar & Kule)
    8008: MetinProto(8008, "Ruh Metini", 40, 270, 14.0, _DEFAULT_MID_DROPS),
    8009: MetinProto(8009, "Gölge Metini", 45, 300, 15.0, _DEFAULT_MID_DROPS),
    8010: MetinProto(8010, "Dayanıklılık Metini", 50, 340, 16.0, _DEFAULT_MID_DROPS),
    8011: MetinProto(8011, "Şeytan Metini", 55, 380, 16.0, _DEFAULT_MID_DROPS),
    8012: MetinProto(8012, "Lanet Metini", 60, 420, 18.0, _DEFAULT_MID_DROPS),
    8013: MetinProto(8013, "Ölüm Metini", 65, 470, 18.0, _DEFAULT_MID_DROPS),
    8014: MetinProto(8014, "Katil Metini", 70, 520, 20.0, _DEFAULT_HIGH_DROPS),
    # Lv 75 - 90 (Orman Haritaları)
    8024: MetinProto(8024, "Metin Pung-Ma", 75, 580, 22.0, _DEFAULT_HIGH_DROPS),
    8025: MetinProto(8025, "Metin Ma-An", 80, 650, 24.0, _DEFAULT_HIGH_DROPS),
    8026: MetinProto(8026, "Metin Tu-Young", 85, 720, 26.0, _DEFAULT_HIGH_DROPS),
    8027: MetinProto(8027, "Metin Jeon-Un", 90, 800, 28.0, _DEFAULT_HIGH_DROPS),
    # Lv 95 - 120 (Beta / Zindan / Büyülü Orman Metinleri)
    8051: MetinProto(8051, "Işıksızlık Metini", 95, 920, 30.0, _DEFAULT_HIGH_DROPS),
    8052: MetinProto(8052, "Korluğun Metini", 95, 920, 30.0, _DEFAULT_HIGH_DROPS),
    8053: MetinProto(8053, "Mağrurluğun Metini", 100, 1050, 32.0, _DEFAULT_HIGH_DROPS),
    8054: MetinProto(8054, "Öfkenin Metini", 100, 1050, 32.0, _DEFAULT_HIGH_DROPS),
    8057: MetinProto(8057, "Cehennem Ateşi Metini", 100, 1100, 32.0, _DEFAULT_HIGH_DROPS),
    8058: MetinProto(8058, "Ayaz Metini", 100, 1100, 32.0, _DEFAULT_HIGH_DROPS),
    8055: MetinProto(8055, "Felaketin Metini", 105, 1200, 35.0, _DEFAULT_HIGH_DROPS),
    8056: MetinProto(8056, "Namertlik Metini", 105, 1200, 35.0, _DEFAULT_HIGH_DROPS),
    8059: MetinProto(8059, "Orman Metini", 120, 1450, 40.0, _DEFAULT_HIGH_DROPS),
    8061: MetinProto(8061, "Ormanların Metini", 120, 1500, 40.0, _DEFAULT_HIGH_DROPS),
}


def get_metin_proto(vnum: int) -> MetinProto:
    return METIN_PROTOS[vnum]


def get_item_proto(vnum: int) -> ItemProto:
    return ITEM_PROTOS[vnum]


def _turkish_lower(text: str) -> str:
    """Türkçe karakterleri (İ/i, I/ı) doğru küçülten yardımcı fonksiyon."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def find_metin_vnums_by_name(query: str) -> list[int]:
    """İsim parçasına veya vnum/seviyeye göre metin vnum listesi döndürür."""
    q = _turkish_lower(query.strip())
    if not q:
        return list(METIN_PROTOS.keys())
    return [
        vnum
        for vnum, proto in METIN_PROTOS.items()
        if q in _turkish_lower(proto.name) or q in str(vnum) or q == str(proto.level)
    ]


def find_item_vnums_by_name(query: str) -> list[int]:
    """İsim parçasına veya vnum değerine göre eşya vnum listesi döndürür."""
    q = _turkish_lower(query.strip())
    if not q:
        return list(ITEM_PROTOS.keys())
    return [
        vnum
        for vnum, proto in ITEM_PROTOS.items()
        if q in _turkish_lower(proto.name) or q in str(vnum)
    ]

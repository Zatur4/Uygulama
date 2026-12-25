"""Metin2 Oto Av için arayüzden bağımsız veri modelleri.

Buradaki alan adları ve yapılar (vnum, name, koordinat, envanter slotları,
durum makinesi) ilerideki Metin2 server (C++) ve client (Python)
entegrasyonuna doğrudan eşlenebilecek şekilde tasarlanmıştır.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import math


class AutoHuntState(Enum):
    """Sunucu tarafındaki oto av state machine karşılığı."""

    IDLE = "BOSTA"
    PATROLLING = "DEVRIYE"
    MOVING_TO_METIN = "METINE_GIDIYOR"
    ATTACKING_METIN = "METIN_KESIYOR"
    MOVING_TO_ITEM = "ITEME_GIDIYOR"


@dataclass(slots=True)
class Vec2:
    """2B oyun koordinatı (Metin2 PIXEL_POSITION x, y karşılığı)."""

    x: float
    y: float

    def distance_to(self, other: Vec2) -> float:
        return math.hypot(other.x - self.x, other.y - self.y)

    def to_int_tuple(self) -> tuple[int, int]:
        return (round(self.x), round(self.y))

    def copy(self) -> Vec2:
        return Vec2(self.x, self.y)


@dataclass(frozen=True, slots=True)
class ItemProto:
    """item_proto kaydının basitleştirilmiş karşılığı."""

    vnum: int
    name: str
    max_stack: int = 200


@dataclass(frozen=True, slots=True)
class MetinProto:
    """mob_proto içindeki metin taşı kaydının basitleştirilmiş karşılığı."""

    vnum: int
    name: str
    level: int
    max_hp: int
    respawn_sec: float = 12.0
    # (item_vnum, düşme_olasılığı 0.0 - 1.0)
    drop_table: tuple[tuple[int, float], ...] = ()


@dataclass(slots=True)
class MetinInstance:
    """Haritadaki tek bir metin taşı örneği (server CHARACTER / VID karşılığı)."""

    instance_id: int
    proto: MetinProto
    pos: Vec2
    hp: int = field(init=False)
    engaged_by: str | None = None
    alive: bool = True
    respawn_timer: float = 0.0

    def __post_init__(self) -> None:
        self.hp = self.proto.max_hp

    @property
    def vnum(self) -> int:
        return self.proto.vnum

    @property
    def name(self) -> str:
        return self.proto.name

    @property
    def is_available(self) -> bool:
        """Canlı ve başka bir oyuncu tarafından tutulmamış (boş) mu?"""
        return self.alive and self.engaged_by is None

    def is_available_for(self, player_name: str) -> bool:
        """Belirtilen oyuncu için uygun (boş veya zaten kendisine ait) mu?"""
        return self.alive and (self.engaged_by is None or self.engaged_by == player_name)


@dataclass(slots=True)
class GroundItem:
    """Yerdeki eşya örneği (server CItem / ground item karşılığı)."""

    drop_id: int
    proto: ItemProto
    pos: Vec2
    count: int = 1
    owner: str | None = None

    @property
    def vnum(self) -> int:
        return self.proto.vnum

    @property
    def name(self) -> str:
        return self.proto.name


@dataclass(slots=True)
class InventorySlot:
    """Tek bir envanter gözü."""

    item_vnum: int
    item_name: str
    count: int
    max_stack: int


class Inventory:
    """Slot tabanlı, yığınlanabilir (stack) envanter modeli."""

    def __init__(self, capacity: int = 12) -> None:
        if capacity <= 0:
            raise ValueError("Envanter kapasitesi pozitif olmalıdır.")
        self.capacity = capacity
        self.slots: list[InventorySlot] = []

    @property
    def used_slots(self) -> int:
        return len(self.slots)

    @property
    def is_full(self) -> bool:
        return len(self.slots) >= self.capacity

    def can_add(self, proto: ItemProto, count: int = 1) -> bool:
        """Envanterde bu eşyadan 'count' adet için yer var mı?"""
        if count <= 0:
            return True
        remaining = count
        for slot in self.slots:
            if slot.item_vnum == proto.vnum and slot.count < slot.max_stack:
                remaining -= slot.max_stack - slot.count
                if remaining <= 0:
                    return True
        free_slots = self.capacity - len(self.slots)
        needed_slots = math.ceil(remaining / proto.max_stack)
        return free_slots >= needed_slots

    def add_item(self, proto: ItemProto, count: int = 1) -> bool:
        """Eşyayı envantere ekler. Yer yoksa hiçbir değişiklik yapmadan False döner."""
        if not self.can_add(proto, count):
            return False
        remaining = count
        for slot in self.slots:
            if slot.item_vnum == proto.vnum and slot.count < slot.max_stack:
                take = min(remaining, slot.max_stack - slot.count)
                slot.count += take
                remaining -= take
                if remaining == 0:
                    return True
        while remaining > 0:
            take = min(remaining, proto.max_stack)
            self.slots.append(
                InventorySlot(
                    item_vnum=proto.vnum,
                    item_name=proto.name,
                    count=take,
                    max_stack=proto.max_stack,
                )
            )
            remaining -= take
        return True

    def count_of(self, item_vnum: int) -> int:
        return sum(s.count for s in self.slots if s.item_vnum == item_vnum)

    def clear(self) -> None:
        self.slots.clear()


@dataclass(slots=True)
class Waypoint:
    """Devriye noktası."""

    pos: Vec2
    label: str = ""


class ItemFilter:
    """Tam olarak 3 slotlu eşya toplama filtresi."""

    SLOT_COUNT = 3

    def __init__(self, initial_vnums: list[int | None] | None = None) -> None:
        self.slots: list[int | None] = [None] * self.SLOT_COUNT
        if initial_vnums:
            for idx, vnum in enumerate(initial_vnums[: self.SLOT_COUNT]):
                self.slots[idx] = vnum

    def set_slot(self, index: int, vnum: int | None) -> None:
        if not (0 <= index < self.SLOT_COUNT):
            raise IndexError(f"Filtre slot indexi 0-{self.SLOT_COUNT - 1} arası olmalıdır.")
        self.slots[index] = vnum

    def clear_slot(self, index: int) -> None:
        self.set_slot(index, None)

    def matches(self, item_vnum: int) -> bool:
        return item_vnum in self.slots

    def active_vnums(self) -> list[int]:
        return [v for v in self.slots if v is not None]


@dataclass(slots=True)
class Character:
    """Oyuncu karakteri veri modeli."""

    name: str
    pos: Vec2
    move_speed: float = 135.0
    attack_damage: int = 35
    attack_range: float = 42.0
    attack_interval: float = 0.65
    pickup_range: float = 34.0
    inventory: Inventory = field(default_factory=lambda: Inventory(capacity=12))
    target_metin_id: int | None = None
    target_item_id: int | None = None
    attack_cooldown: float = 0.0


@dataclass(slots=True)
class AutoHuntConfig:
    """Oyuncunun oto av ayarları (client <-> server paket yüküne eşlenecek)."""

    enabled: bool = False
    selected_map_code: str = "metin2_map_a1"
    selected_metin_vnums: set[int] = field(default_factory=set)
    item_filter: ItemFilter = field(default_factory=ItemFilter)
    waypoints: list[Waypoint] = field(default_factory=list)
    current_waypoint_index: int = 0

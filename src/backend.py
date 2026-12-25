"""Resmi oyun sunucusu / oyun içi IPC bağlantısı için soyut arka uç arayüzü.

Bu modül yalnızca yapılandırılmış oyun verilerini (vnum, isim, koordinat, HP,
envanter durumu) alıp yüksek seviyeli oto av komutlarını (start/stop/update_config)
iletmek için tasarlanmıştır. Ekran okuma, görüntü tanıma, bellek okuma veya
klavye/fare taklidi içermez.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from src.models import AutoHuntConfig, AutoHuntState, Vec2


@dataclass(slots=True)
class MetinSnapshot:
    """Sunucudan gelen tek bir metin taşı özeti."""

    instance_id: int
    vnum: int
    name: str
    pos: Vec2
    hp: int
    max_hp: int
    engaged_by: str | None = None

    @property
    def is_available(self) -> bool:
        return self.hp > 0 and self.engaged_by is None


@dataclass(slots=True)
class GameSnapshot:
    """Arayüzün her güncellemede tükettiği yapılandırılmış oyun durumu."""

    connected: bool = False
    state: AutoHuntState = AutoHuntState.IDLE
    character_name: str = "-"
    character_pos: Vec2 = field(default_factory=lambda: Vec2(0.0, 0.0))
    map_name: str = "Bağlı değil"
    inventory_used: int = 0
    inventory_capacity: int = 12
    metins: list[MetinSnapshot] = field(default_factory=list)
    last_message: str = ""
    manual_interrupt_detected: bool = False

    @property
    def inventory_full(self) -> bool:
        return self.inventory_capacity > 0 and self.inventory_used >= self.inventory_capacity


class AutoHuntBackend(Protocol):
    """Kendi Metin2 sunucunuzun resmi API/soket katmanıyla uygulanacak arayüz."""

    def start(self, config: AutoHuntConfig) -> tuple[bool, str]:
        """Oto avı başlatır. (başarılı_mı, mesaj) döndürür."""

    def stop(self, reason: str = "Kullanıcı durdurdu") -> tuple[bool, str]:
        """Oto avı durdurur. (başarılı_mı, mesaj) döndürür."""

    def update_config(self, config: AutoHuntConfig) -> None:
        """Güncel ayarları (metin seçimi, 3 slot item filtresi, devriye) bildirir."""

    def notify_manual_input(self) -> tuple[bool, str]:
        """Oyuncudan manuel hareket/komut geldiğinde oto avı kapatır."""

    def get_snapshot(self) -> GameSnapshot:
        """Güncel oyun durumu özetini döndürür."""


class LocalStubBackend:
    """Sunucu bağlantısı henüz bağlanmamışken arayüzü çalıştıran yerel iskelet.

    Gerçek bir oyuna bağlanmaz; ayar doğrulamasını, durum geçişlerini ve
    manuel durdurma akışını arayüzde yerel olarak test etmeyi sağlar.
    """

    def __init__(self) -> None:
        self._running = False
        self._config = AutoHuntConfig()
        self._last_message = "Sunucu bağlantısı hazır değil (yerel arayüz modu)."

    def start(self, config: AutoHuntConfig) -> tuple[bool, str]:
        if not config.selected_metin_vnums:
            self._last_message = "En az bir metin türü seçmelisiniz."
            return False, self._last_message
        self._config = config
        self._running = True
        self._last_message = (
            f"Oto av başlatıldı ({len(config.selected_metin_vnums)} metin türü, "
            f"{len(config.item_filter.active_vnums())} filtre slotu, "
            f"{len(config.waypoints)} devriye noktası)."
        )
        return True, self._last_message

    def stop(self, reason: str = "Kullanıcı durdurdu") -> tuple[bool, str]:
        self._running = False
        self._last_message = f"Oto av durduruldu: {reason}"
        return True, self._last_message

    def update_config(self, config: AutoHuntConfig) -> None:
        self._config = config

    def notify_manual_input(self) -> tuple[bool, str]:
        if self._running:
            return self.stop(reason="Manuel girdi algılandı")
        return True, "Oto av zaten kapalı."

    def get_snapshot(self) -> GameSnapshot:
        state = AutoHuntState.PATROLLING if (self._running and self._config.waypoints) else (
            AutoHuntState.MOVING_TO_METIN if self._running else AutoHuntState.IDLE
        )
        return GameSnapshot(
            connected=False,
            state=state,
            character_name="-",
            character_pos=Vec2(0.0, 0.0),
            map_name="Bağlı değil (Yerel arayüz)",
            inventory_used=0,
            inventory_capacity=12,
            metins=[],
            last_message=self._last_message,
        )

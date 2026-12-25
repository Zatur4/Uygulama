"""Yerel loopback (127.0.0.1) TCP üzerinden Metin2 game server bağlantısı.

Protokol: satır sonu (\n) ile ayrılmış UTF-8 JSON mesajları.
Güvenlik: Varsayılan olarak yalnızca 127.0.0.1 (loopback) adresine bağlanır ve
isteğe bağlı paylaşımlı token destekler. Ekran okuma, görüntü tanıma, bellek
okuma veya fare/klavye taklidi içermez.
"""

from __future__ import annotations

import json
import socket
import threading
from typing import Any

from src.backend import GameSnapshot, MetinSnapshot
from src.models import AutoHuntConfig, AutoHuntState, Vec2


DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 47890
DEFAULT_TIMEOUT_SEC = 1.5
_ALLOWED_LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _parse_state(raw_state: Any) -> AutoHuntState:
    if isinstance(raw_state, str):
        name = raw_state.strip().upper()
        if name in AutoHuntState.__members__:
            return AutoHuntState[name]
        for member in AutoHuntState:
            if member.value.upper() == name:
                return member
    return AutoHuntState.IDLE


class ServerBackend:
    """Kendi Metin2 game server'ınızdaki C++ AutoHunt köprüsüne bağlanır."""

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        player_name: str = "",
        auth_token: str = "",
        timeout_sec: float = DEFAULT_TIMEOUT_SEC,
        allow_remote: bool = False,
    ) -> None:
        if not allow_remote and host.strip().lower() not in _ALLOWED_LOCAL_HOSTS:
            raise ValueError(
                "Güvenlik gereği ServerBackend varsayılan olarak yalnızca "
                "127.0.0.1 / localhost adresine bağlanır."
            )
        if not (1 <= port <= 65535):
            raise ValueError("Port 1 ile 65535 arasında olmalıdır.")

        self.host = host
        self.port = port
        self.player_name = player_name.strip()
        self.auth_token = auth_token
        self.timeout_sec = timeout_sec

        self._lock = threading.Lock()
        self._last_message = f"Sunucuya bağlanılmadı ({self.host}:{self.port})."
        self._last_config = AutoHuntConfig()

    def _serialize_config(self, config: AutoHuntConfig) -> dict[str, Any]:
        return {
            "selected_metin_vnums": sorted(config.selected_metin_vnums),
            "item_filter_slots": list(config.item_filter.slots),
            "waypoints": [
                {"x": wp.pos.x, "y": wp.pos.y, "label": wp.label}
                for wp in config.waypoints
            ],
        }

    def _send_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        request = dict(payload)
        if self.player_name:
            request["player_name"] = self.player_name
        if self.auth_token:
            request["token"] = self.auth_token

        raw = (json.dumps(request, ensure_ascii=False) + "\n").encode("utf-8")

        with self._lock:
            with socket.create_connection(
                (self.host, self.port), timeout=self.timeout_sec
            ) as sock:
                sock.settimeout(self.timeout_sec)
                sock.sendall(raw)
                response_bytes = bytearray()
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    newline_pos = chunk.find(b"\n")
                    if newline_pos != -1:
                        response_bytes.extend(chunk[:newline_pos])
                        break
                    response_bytes.extend(chunk)

        if not response_bytes:
            raise ConnectionError("Sunucudan boş yanıt alındı.")
        data = json.loads(response_bytes.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Sunucu yanıtı JSON nesnesi olmalıdır.")
        return data

    def start(self, config: AutoHuntConfig) -> tuple[bool, str]:
        if not config.selected_metin_vnums:
            self._last_message = "En az bir metin türü seçmelisiniz."
            return False, self._last_message

        self._last_config = config
        payload = {"cmd": "start", **self._serialize_config(config)}
        try:
            resp = self._send_request(payload)
            ok = bool(resp.get("ok", False))
            msg = str(resp.get("message", "Sunucu yanıt verdi."))
            self._last_message = msg
            return ok, msg
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._last_message = f"Sunucuya bağlanılamadı ({self.host}:{self.port}): {exc}"
            return False, self._last_message

    def stop(self, reason: str = "Kullanıcı durdurdu") -> tuple[bool, str]:
        try:
            resp = self._send_request({"cmd": "stop", "reason": reason})
            ok = bool(resp.get("ok", False))
            msg = str(resp.get("message", f"Oto av durduruldu: {reason}"))
            self._last_message = msg
            return ok, msg
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._last_message = f"Durdurma komutu gönderilemedi: {exc}"
            return False, self._last_message

    def update_config(self, config: AutoHuntConfig) -> None:
        self._last_config = config
        payload = {"cmd": "update_config", **self._serialize_config(config)}
        try:
            resp = self._send_request(payload)
            if "message" in resp:
                self._last_message = str(resp["message"])
        except (OSError, ValueError, json.JSONDecodeError):
            # Çevrimdışıyken arayüz donmasın; ayarlar yerel bellekte tutulur.
            pass

    def notify_manual_input(self) -> tuple[bool, str]:
        try:
            resp = self._send_request({"cmd": "manual_input"})
            ok = bool(resp.get("ok", False))
            msg = str(resp.get("message", "Manuel girdi bildirildi, oto av durduruldu."))
            self._last_message = msg
            return ok, msg
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._last_message = f"Manuel girdi bildirilemedi: {exc}"
            return False, self._last_message

    def get_snapshot(self) -> GameSnapshot:
        try:
            resp = self._send_request({"cmd": "snapshot"})
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            return GameSnapshot(
                connected=False,
                state=AutoHuntState.IDLE,
                character_name=self.player_name or "-",
                character_pos=Vec2(0.0, 0.0),
                map_name=f"Bağlı değil ({self.host}:{self.port})",
                inventory_used=0,
                inventory_capacity=0,
                metins=[],
                last_message=str(exc),
            )

        if not resp.get("ok", False):
            return GameSnapshot(
                connected=False,
                state=AutoHuntState.IDLE,
                character_name=self.player_name or "-",
                map_name=f"Hata ({self.host}:{self.port})",
                inventory_used=0,
                inventory_capacity=0,
                last_message=str(resp.get("message", "Sunucu hatası.")),
            )

        snap = resp.get("snapshot", {})
        if not isinstance(snap, dict):
            snap = {}

        metins: list[MetinSnapshot] = []
        for raw in snap.get("metins", []):
            if not isinstance(raw, dict):
                continue
            engaged = raw.get("engaged_by")
            metins.append(
                MetinSnapshot(
                    instance_id=int(raw.get("instance_id", 0)),
                    vnum=int(raw.get("vnum", 0)),
                    name=str(raw.get("name", "")),
                    pos=Vec2(float(raw.get("x", 0.0)), float(raw.get("y", 0.0))),
                    hp=int(raw.get("hp", 0)),
                    max_hp=int(raw.get("max_hp", 0)),
                    engaged_by=str(engaged) if engaged is not None else None,
                )
            )

        return GameSnapshot(
            connected=bool(snap.get("connected", True)),
            state=_parse_state(snap.get("state", "IDLE")),
            character_name=str(snap.get("character_name", self.player_name or "-")),
            character_pos=Vec2(float(snap.get("x", 0.0)), float(snap.get("y", 0.0))),
            map_name=str(snap.get("map_name", "-")),
            inventory_used=int(snap.get("inventory_used", 0)),
            inventory_capacity=int(snap.get("inventory_capacity", 0)),
            metins=metins,
            last_message=str(snap.get("last_message", self._last_message)),
            manual_interrupt_detected=bool(snap.get("manual_interrupt_detected", False)),
        )

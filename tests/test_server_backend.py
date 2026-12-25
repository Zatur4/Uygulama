"""ServerBackend icin gercek 127.0.0.1 TCP loopback testleri."""

from __future__ import annotations

import json
import socketserver
import threading
import unittest

from src.game_data import DEFAULT_FILTER_VNUMS
from src.models import AutoHuntConfig, AutoHuntState, ItemFilter, Vec2, Waypoint
from src.server_backend import ServerBackend


class _MockGameServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True

    def __init__(self, expected_token: str = "") -> None:
        self.expected_token = expected_token
        self.state = "IDLE"
        self.manual_interrupt = False
        self.inventory_used = 12
        self.inventory_capacity = 12
        self.last_config: dict | None = None
        super().__init__(("127.0.0.1", 0), _MockHandler)


class _MockHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        line = self.rfile.readline()
        if not line:
            return
        req = json.loads(line.decode("utf-8"))
        srv: _MockGameServer = self.server  # type: ignore[assignment]

        if srv.expected_token and req.get("token") != srv.expected_token:
            resp = {"ok": False, "message": "Yetkisiz token"}
        else:
            cmd = req.get("cmd")
            if cmd == "start":
                srv.state = "MOVING_TO_METIN"
                srv.last_config = req
                resp = {"ok": True, "message": "Oto av baslatildi."}
            elif cmd == "stop":
                srv.state = "IDLE"
                resp = {"ok": True, "message": f"Durduruldu: {req.get('reason', '')}"}
            elif cmd == "update_config":
                srv.last_config = req
                resp = {"ok": True, "message": "Ayarlar guncellendi."}
            elif cmd == "manual_input":
                srv.state = "IDLE"
                srv.manual_interrupt = False
                resp = {"ok": True, "message": "Manuel girdi algilandi."}
            elif cmd == "snapshot":
                resp = {
                    "ok": True,
                    "snapshot": {
                        "connected": True,
                        "state": srv.state,
                        "character_name": req.get("player_name", "Savasci"),
                        "map_name": "metin2_map_a1",
                        "x": 450,
                        "y": 620,
                        "inventory_used": srv.inventory_used,
                        "inventory_capacity": srv.inventory_capacity,
                        "metins": [
                            {
                                "instance_id": 1001,
                                "vnum": 8001,
                                "name": "Üzüntü Metini",
                                "x": 480,
                                "y": 650,
                                "hp": 120,
                                "max_hp": 120,
                                "engaged_by": None,
                            }
                        ],
                        "last_message": "OK",
                        "manual_interrupt_detected": srv.manual_interrupt,
                    },
                }
            else:
                resp = {"ok": False, "message": "Bilinmeyen komut"}

        self.wfile.write((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
        self.wfile.flush()


class TestServerBackend(unittest.TestCase):
    def test_loopback_restriction(self) -> None:
        with self.assertRaises(ValueError):
            ServerBackend(host="8.8.8.8", port=47890)

    def test_end_to_end_tcp_protocol(self) -> None:
        server = _MockGameServer(expected_token="secret-123")
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            backend = ServerBackend(
                host="127.0.0.1",
                port=port,
                player_name="Savasci1",
                auth_token="secret-123",
            )
            cfg = AutoHuntConfig(
                selected_metin_vnums={8001},
                item_filter=ItemFilter(DEFAULT_FILTER_VNUMS),
                waypoints=[Waypoint(Vec2(450, 620), "Baslangic")],
            )

            ok, msg = backend.start(cfg)
            self.assertTrue(ok)
            self.assertIn("baslatildi", msg.lower())
            self.assertIsNotNone(server.last_config)
            self.assertEqual(server.last_config["selected_metin_vnums"], [8001])

            snap = backend.get_snapshot()
            self.assertTrue(snap.connected)
            self.assertEqual(snap.state, AutoHuntState.MOVING_TO_METIN)
            self.assertEqual(snap.character_name, "Savasci1")
            self.assertEqual(snap.character_pos.to_int_tuple(), (450, 620))
            self.assertTrue(snap.inventory_full)
            self.assertEqual(len(snap.metins), 1)
            self.assertEqual(snap.metins[0].vnum, 8001)

            server.manual_interrupt = True
            self.assertTrue(backend.get_snapshot().manual_interrupt_detected)
            ok, _ = backend.notify_manual_input()
            self.assertTrue(ok)
            self.assertEqual(backend.get_snapshot().state, AutoHuntState.IDLE)

            ok, _ = backend.stop("Test")
            self.assertTrue(ok)
        finally:
            server.shutdown()
            server.server_close()

    def test_offline_server_returns_disconnected_snapshot(self) -> None:
        # Boşta bir port bul ve kapat
        srv = _MockGameServer()
        port = srv.server_address[1]
        srv.server_close()

        backend = ServerBackend(host="127.0.0.1", port=port, timeout_sec=0.3)
        snap = backend.get_snapshot()
        self.assertFalse(snap.connected)
        self.assertEqual(snap.state, AutoHuntState.IDLE)


if __name__ == "__main__":
    unittest.main()

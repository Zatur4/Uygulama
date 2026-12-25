"""Metin2 Oto Av — Bağımsız masaüstü kontrol arayüzü (tkinter/ttk).

Tüm veriler soyut AutoHuntBackend arayüzü üzerinden alınır ve iletilir.
Ekran okuma, görüntü tanıma, bellek okuma veya fare/klavye taklidi içermez.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from src.backend import AutoHuntBackend, GameSnapshot, LocalStubBackend
from src.config_store import DEFAULT_CONFIG_PATH, load_config, save_config
from src.game_data import ITEM_PROTOS, METIN_PROTOS, find_metin_vnums_by_name
from src.models import AutoHuntConfig, ItemFilter, Vec2, Waypoint
from src.server_backend import DEFAULT_HOST, DEFAULT_PORT, ServerBackend


EMPTY_SLOT_LABEL = "(Boş)"
REFRESH_INTERVAL_MS = 250


def _format_item_option(vnum: int) -> str:
    proto = ITEM_PROTOS[vnum]
    return f"{proto.vnum} - {proto.name}"


def _parse_item_option(label: str) -> int | None:
    if not label or label == EMPTY_SLOT_LABEL:
        return None
    try:
        vnum = int(label.split(" - ", 1)[0].strip())
    except ValueError:
        return None
    return vnum if vnum in ITEM_PROTOS else None


class AutoHuntDesktopApp(tk.Tk):
    """Resmi Metin2 Oto Av masaüstü kontrol paneli."""

    def __init__(
        self,
        backend: AutoHuntBackend | None = None,
        config_path: Path = DEFAULT_CONFIG_PATH,
    ) -> None:
        super().__init__()
        self.backend: AutoHuntBackend = backend if backend is not None else LocalStubBackend()
        self.config_path = config_path
        self.config_data: AutoHuntConfig = load_config(self.config_path)

        self.title("Metin2 Oto Av — Kontrol Paneli")
        self.geometry("960x720")
        self.minsize(840, 620)

        self._metin_vars: dict[int, tk.BooleanVar] = {}
        self._filter_vars: list[tk.StringVar] = []
        self._item_options = [EMPTY_SLOT_LABEL] + [
            _format_item_option(vnum) for vnum in ITEM_PROTOS
        ]

        self._setup_style()
        self._build_layout()
        self._apply_config_to_widgets()
        self._log("Arayüz hazır. (Yerel kontrol modu — sunucu bağlantısı bekleniyor.)")
        self._schedule_refresh()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Section.TLabelframe.Label", font=("Segoe UI", 10, "bold"))
        style.configure("StatusOff.TLabel", foreground="#8b2635", font=("Segoe UI", 10, "bold"))
        style.configure("StatusOn.TLabel", foreground="#1b6e3c", font=("Segoe UI", 10, "bold"))
        style.configure("Warn.TLabel", foreground="#a33300", font=("Segoe UI", 9, "bold"))
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))

    def _build_layout(self) -> None:
        root_frame = ttk.Frame(self, padding=12)
        root_frame.pack(fill=tk.BOTH, expand=True)

        # Üst başlık ve kontrol çubuğu
        header = ttk.Frame(root_frame)
        header.pack(fill=tk.X, pady=(0, 8))

        title_box = ttk.Frame(header)
        title_box.pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Label(title_box, text="Metin2 Oto Av — Kontrol Paneli", style="Title.TLabel").pack(
            anchor=tk.W
        )
        self.conn_label = ttk.Label(title_box, text="Durum: Bağlı değil (Yerel arayüz)")
        self.conn_label.pack(anchor=tk.W)

        controls = ttk.Frame(header)
        controls.pack(side=tk.RIGHT)

        self.status_badge = ttk.Label(controls, text="KAPALI", style="StatusOff.TLabel")
        self.status_badge.pack(side=tk.LEFT, padx=(0, 12))

        self.toggle_btn = ttk.Button(
            controls, text="Başlat", style="Action.TButton", command=self._on_toggle
        )
        self.toggle_btn.pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(controls, text="Kaydet", command=self._on_save_config).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(controls, text="Yükle", command=self._on_load_config).pack(side=tk.LEFT)

        # Envanter dolu / sistem uyarı bandı
        self.warning_var = tk.StringVar(value="")
        self.warning_label = ttk.Label(root_frame, textvariable=self.warning_var, style="Warn.TLabel")
        self.warning_label.pack(fill=tk.X, pady=(0, 6))

        # Yerel sunucu bağlantı çubuğu (127.0.0.1)
        conn_bar = ttk.Labelframe(
            root_frame,
            text="Yerel Game Server Bağlantısı (127.0.0.1)",
            padding=6,
            style="Section.TLabelframe",
        )
        conn_bar.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(conn_bar, text="Host:").pack(side=tk.LEFT)
        self.host_var = tk.StringVar(value=DEFAULT_HOST)
        ttk.Entry(conn_bar, textvariable=self.host_var, width=13).pack(
            side=tk.LEFT, padx=(3, 8)
        )
        ttk.Label(conn_bar, text="Port:").pack(side=tk.LEFT)
        self.port_var = tk.StringVar(value=str(DEFAULT_PORT))
        ttk.Entry(conn_bar, textvariable=self.port_var, width=7).pack(
            side=tk.LEFT, padx=(3, 8)
        )
        ttk.Label(conn_bar, text="Karakter:").pack(side=tk.LEFT)
        self.player_name_var = tk.StringVar(value="")
        ttk.Entry(conn_bar, textvariable=self.player_name_var, width=14).pack(
            side=tk.LEFT, padx=(3, 8)
        )
        ttk.Label(conn_bar, text="Token:").pack(side=tk.LEFT)
        self.token_var = tk.StringVar(value="")
        ttk.Entry(conn_bar, textvariable=self.token_var, width=12, show="*").pack(
            side=tk.LEFT, padx=(3, 8)
        )
        self.connect_btn = ttk.Button(
            conn_bar, text="Sunucuya Bağlan", command=self._on_connect_server
        )
        self.connect_btn.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(conn_bar, text="Yerel Mod", command=self._on_use_local_mode).pack(
            side=tk.LEFT
        )

        # Orta 2 sütunlu alan
        columns = ttk.Frame(root_frame)
        columns.pack(fill=tk.BOTH, expand=True)
        columns.columnconfigure(0, weight=1)
        columns.columnconfigure(1, weight=1)
        columns.rowconfigure(0, weight=1)

        left_col = ttk.Frame(columns)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right_col = ttk.Frame(columns)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self._build_metin_section(left_col)
        self._build_item_filter_section(left_col)
        self._build_status_section(right_col)
        self._build_waypoint_section(right_col)

        # Alt log alanı
        log_frame = ttk.Labelframe(
            root_frame, text="İşlem Kaydı", padding=8, style="Section.TLabelframe"
        )
        log_frame.pack(fill=tk.X, pady=(8, 0))
        self.log_text = tk.Text(log_frame, height=6, state=tk.DISABLED, wrap=tk.WORD)
        log_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_metin_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Metin Tanıma ve Seçimi (vnum / isim)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        search_row = ttk.Frame(frame)
        search_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(search_row, text="Ara:").pack(side=tk.LEFT, padx=(0, 6))
        self.metin_search_var = tk.StringVar()
        search_entry = ttk.Entry(search_row, textvariable=self.metin_search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        search_entry.bind("<KeyRelease>", lambda _e: self._refresh_metin_list())

        ttk.Button(search_row, text="Tümü", width=6, command=self._select_all_metins).pack(
            side=tk.LEFT, padx=(6, 2)
        )
        ttk.Button(search_row, text="Temizle", width=8, command=self._clear_all_metins).pack(
            side=tk.LEFT
        )

        self.metin_list_frame = ttk.Frame(frame)
        self.metin_list_frame.pack(fill=tk.BOTH, expand=True)

        for vnum in METIN_PROTOS:
            var = tk.BooleanVar(value=False)
            self._metin_vars[vnum] = var

        self._refresh_metin_list()

    def _refresh_metin_list(self) -> None:
        for child in self.metin_list_frame.winfo_children():
            child.destroy()
        query = self.metin_search_var.get()
        for vnum in find_metin_vnums_by_name(query):
            proto = METIN_PROTOS[vnum]
            cb = ttk.Checkbutton(
                self.metin_list_frame,
                text=f"[{proto.vnum}] {proto.name} (Lv {proto.level})",
                variable=self._metin_vars[vnum],
                command=self._sync_config_from_widgets,
            )
            cb.pack(anchor=tk.W, pady=2)

    def _build_item_filter_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Eşya Toplama Filtresi (3 Slot)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X)

        for idx in range(ItemFilter.SLOT_COUNT):
            row = ttk.Frame(frame)
            row.pack(fill=tk.X, pady=3)
            ttk.Label(row, text=f"Slot {idx + 1}:", width=7).pack(side=tk.LEFT)
            var = tk.StringVar(value=EMPTY_SLOT_LABEL)
            self._filter_vars.append(var)
            combo = ttk.Combobox(
                row,
                textvariable=var,
                values=self._item_options,
                state="readonly",
            )
            combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
            combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_config_from_widgets())
            ttk.Button(
                row,
                text="Temizle",
                width=8,
                command=lambda i=idx: self._clear_filter_slot(i),
            ).pack(side=tk.LEFT)

    def _build_status_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Canlı Koordinat ve Karakter Durumu",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X, pady=(0, 8))

        self.char_name_var = tk.StringVar(value="-")
        self.map_name_var = tk.StringVar(value="Bağlı değil")
        self.coord_var = tk.StringVar(value="X: 0, Y: 0")
        self.state_var = tk.StringVar(value="BOSTA")
        self.inv_var = tk.StringVar(value="0 / 12")
        self.nearby_metins_var = tk.StringVar(value="0")

        rows = [
            ("Karakter:", self.char_name_var),
            ("Harita:", self.map_name_var),
            ("Konum (x, y):", self.coord_var),
            ("Durum:", self.state_var),
            ("Envanter:", self.inv_var),
            ("Görünür Metin:", self.nearby_metins_var),
        ]
        for r, (label, var) in enumerate(rows):
            ttk.Label(frame, text=label, width=15).grid(row=r, column=0, sticky=tk.W, pady=2)
            ttk.Label(frame, textvariable=var).grid(row=r, column=1, sticky=tk.W, pady=2)

    def _build_waypoint_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Devriye Noktaları (Koordinat)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.BOTH, expand=True)

        input_row = ttk.Frame(frame)
        input_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(input_row, text="X:").pack(side=tk.LEFT)
        self.wp_x_var = tk.StringVar()
        ttk.Entry(input_row, textvariable=self.wp_x_var, width=8).pack(
            side=tk.LEFT, padx=(3, 8)
        )
        ttk.Label(input_row, text="Y:").pack(side=tk.LEFT)
        self.wp_y_var = tk.StringVar()
        ttk.Entry(input_row, textvariable=self.wp_y_var, width=8).pack(
            side=tk.LEFT, padx=(3, 8)
        )
        ttk.Label(input_row, text="Etiket:").pack(side=tk.LEFT)
        self.wp_label_var = tk.StringVar()
        ttk.Entry(input_row, textvariable=self.wp_label_var, width=12).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 6)
        )
        ttk.Button(input_row, text="Ekle", width=7, command=self._on_add_waypoint).pack(
            side=tk.LEFT
        )

        list_box_frame = ttk.Frame(frame)
        list_box_frame.pack(fill=tk.BOTH, expand=True)
        self.wp_listbox = tk.Listbox(list_box_frame, height=8)
        wp_scroll = ttk.Scrollbar(list_box_frame, orient=tk.VERTICAL, command=self.wp_listbox.yview)
        self.wp_listbox.configure(yscrollcommand=wp_scroll.set)
        self.wp_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        wp_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(btn_row, text="Seçileni Sil", command=self._on_remove_waypoint).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(btn_row, text="Tümünü Temizle", command=self._on_clear_waypoints).pack(
            side=tk.LEFT
        )

    def _apply_config_to_widgets(self) -> None:
        for vnum, var in self._metin_vars.items():
            var.set(vnum in self.config_data.selected_metin_vnums)
        for idx, var in enumerate(self._filter_vars):
            vnum = self.config_data.item_filter.slots[idx]
            var.set(_format_item_option(vnum) if vnum in ITEM_PROTOS else EMPTY_SLOT_LABEL)
        self._refresh_waypoint_listbox()
        self.backend.update_config(self.config_data)

    def _sync_config_from_widgets(self) -> None:
        selected = {vnum for vnum, var in self._metin_vars.items() if var.get()}
        self.config_data.selected_metin_vnums = selected
        for idx, var in enumerate(self._filter_vars):
            self.config_data.item_filter.set_slot(idx, _parse_item_option(var.get()))
        self.backend.update_config(self.config_data)

    def _refresh_waypoint_listbox(self) -> None:
        self.wp_listbox.delete(0, tk.END)
        for idx, wp in enumerate(self.config_data.waypoints, start=1):
            label = f" - {wp.label}" if wp.label else ""
            x, y = wp.pos.to_int_tuple()
            self.wp_listbox.insert(tk.END, f"{idx}. ({x}, {y}){label}")

    def _select_all_metins(self) -> None:
        for vnum in find_metin_vnums_by_name(self.metin_search_var.get()):
            self._metin_vars[vnum].set(True)
        self._sync_config_from_widgets()

    def _clear_all_metins(self) -> None:
        for var in self._metin_vars.values():
            var.set(False)
        self._sync_config_from_widgets()

    def _clear_filter_slot(self, index: int) -> None:
        self._filter_vars[index].set(EMPTY_SLOT_LABEL)
        self._sync_config_from_widgets()

    def _on_add_waypoint(self) -> None:
        raw_x = self.wp_x_var.get().strip().replace(",", ".")
        raw_y = self.wp_y_var.get().strip().replace(",", ".")
        try:
            x = float(raw_x)
            y = float(raw_y)
        except ValueError:
            messagebox.showwarning("Geçersiz Koordinat", "Lütfen X ve Y için geçerli sayı girin.")
            return
        label = self.wp_label_var.get().strip()
        self.config_data.waypoints.append(Waypoint(pos=Vec2(x, y), label=label))
        self.wp_x_var.set("")
        self.wp_y_var.set("")
        self.wp_label_var.set("")
        self._refresh_waypoint_listbox()
        self.backend.update_config(self.config_data)
        self._log(f"Devriye noktası eklendi: ({round(x)}, {round(y)}) {label}".strip())

    def _on_remove_waypoint(self) -> None:
        selection = self.wp_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        removed = self.config_data.waypoints.pop(idx)
        self._refresh_waypoint_listbox()
        self.backend.update_config(self.config_data)
        x, y = removed.pos.to_int_tuple()
        self._log(f"Devriye noktası silindi: ({x}, {y})")

    def _on_clear_waypoints(self) -> None:
        if not self.config_data.waypoints:
            return
        self.config_data.waypoints.clear()
        self._refresh_waypoint_listbox()
        self.backend.update_config(self.config_data)
        self._log("Tüm devriye noktaları temizlendi.")

    def _on_connect_server(self) -> None:
        host = self.host_var.get().strip() or DEFAULT_HOST
        try:
            port = int(self.port_var.get().strip())
        except ValueError:
            messagebox.showwarning("Geçersiz Port", "Lütfen 1-65535 arası geçerli bir port girin.")
            return
        player_name = self.player_name_var.get().strip()
        token = self.token_var.get()
        try:
            server_backend = ServerBackend(
                host=host,
                port=port,
                player_name=player_name,
                auth_token=token,
                timeout_sec=0.35,
            )
        except ValueError as exc:
            messagebox.showwarning("Bağlantı Ayarı Hatası", str(exc))
            return

        self.backend = server_backend
        self.config_data.enabled = False
        self._set_running_ui(False)
        snap = self.backend.get_snapshot()
        self._render_snapshot(snap)
        if snap.connected:
            self._log(f"Sunucuya bağlanıldı: {host}:{port} ({snap.map_name})")
        else:
            self._log(f"Sunucuya ulaşılamadı ({host}:{port}): {snap.last_message}")

    def _on_use_local_mode(self) -> None:
        self.backend = LocalStubBackend()
        self.config_data.enabled = False
        self._set_running_ui(False)
        self.backend.update_config(self.config_data)
        self._log("Yerel arayüz moduna geçildi.")

    def _on_toggle(self) -> None:
        self._sync_config_from_widgets()
        if self.config_data.enabled:
            ok, msg = self.backend.stop("Kullanıcı durdurdu")
            if ok:
                self.config_data.enabled = False
                self._set_running_ui(False)
            self._log(msg)
        else:
            ok, msg = self.backend.start(self.config_data)
            if ok:
                self.config_data.enabled = True
                self._set_running_ui(True)
            else:
                messagebox.showwarning("Oto Av Başlatılamadı", msg)
            self._log(msg)

    def _set_running_ui(self, running: bool) -> None:
        if running:
            self.status_badge.configure(text="AÇIK", style="StatusOn.TLabel")
            self.toggle_btn.configure(text="Durdur")
        else:
            self.status_badge.configure(text="KAPALI", style="StatusOff.TLabel")
            self.toggle_btn.configure(text="Başlat")

    def _on_save_config(self) -> None:
        self._sync_config_from_widgets()
        saved = save_config(self.config_data, self.config_path)
        self._log(f"Ayarlar kaydedildi: {saved}")

    def _on_load_config(self) -> None:
        self.config_data = load_config(self.config_path)
        self._set_running_ui(False)
        self._apply_config_to_widgets()
        self._log(f"Ayarlar yüklendi: {self.config_path}")

    def _log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    def _schedule_refresh(self) -> None:
        snapshot = self.backend.get_snapshot()
        self._render_snapshot(snapshot)
        self.after(REFRESH_INTERVAL_MS, self._schedule_refresh)

    def _render_snapshot(self, snapshot: GameSnapshot) -> None:
        if snapshot.connected:
            self.conn_label.configure(text=f"Durum: Bağlı | Harita: {snapshot.map_name}")
        else:
            self.conn_label.configure(text=f"Durum: {snapshot.map_name}")
        self.char_name_var.set(snapshot.character_name)
        self.map_name_var.set(snapshot.map_name)
        x, y = snapshot.character_pos.to_int_tuple()
        self.coord_var.set(f"X: {x}, Y: {y}")
        self.state_var.set(snapshot.state.value)
        self.inv_var.set(f"{snapshot.inventory_used} / {snapshot.inventory_capacity}")
        self.nearby_metins_var.set(str(len(snapshot.metins)))

        if snapshot.manual_interrupt_detected and self.config_data.enabled:
            _, msg = self.backend.notify_manual_input()
            self.config_data.enabled = False
            self._set_running_ui(False)
            self._log(msg)

        if snapshot.inventory_full:
            self.warning_var.set("UYARI: Envanter dolu! Yeni eşya toplanamıyor.")
        else:
            self.warning_var.set("")


def run_desktop_app() -> None:
    app = AutoHuntDesktopApp()
    app.mainloop()

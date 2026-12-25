"""Metin2 Oto Av — Bağımsız masaüstü kontrol arayüzü (tkinter/ttk).

Tüm veriler soyut AutoHuntBackend arayüzü üzerinden alınır ve iletilir.
Ekran okuma, görüntü tanıma, bellek okuma veya fare/klavye taklidi içermez.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from PIL import Image, ImageTk
except ImportError:  # Pillow kurulu degilse yalnizca PNG destegi
    Image = None  # type: ignore[assignment]
    ImageTk = None  # type: ignore[assignment]

from src.backend import AutoHuntBackend, GameSnapshot, LocalStubBackend
from src.config_store import DEFAULT_CONFIG_PATH, load_config, save_config
from src.game_data import ITEM_PROTOS, METIN_PROTOS, find_metin_vnums_by_name
from src.maps_data import (
    DEFAULT_MAP_CODE,
    MAP_IMAGES_DIR,
    MAPS,
    MapInfo,
    format_map_option,
    get_map_info,
    parse_map_option,
)
from src.models import AutoHuntConfig, ItemFilter, Vec2, Waypoint
from src.server_backend import DEFAULT_HOST, DEFAULT_PORT, ServerBackend


EMPTY_SLOT_LABEL = "(Boş)"
REFRESH_INTERVAL_MS = 250
MAP_CANVAS_WIDTH = 380
MAP_CANVAS_HEIGHT = 270
MAP_PADDING = 14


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
        self.geometry("1080x820")
        self.minsize(940, 720)

        self._metin_vars: dict[int, tk.BooleanVar] = {}
        self._filter_vars: list[tk.StringVar] = []
        self._item_options = [EMPTY_SLOT_LABEL] + [
            _format_item_option(vnum) for vnum in ITEM_PROTOS
        ]
        self._map_options = [format_map_option(info) for info in MAPS.values()]
        self._map_bg_image: object | None = None
        self._last_snapshot: GameSnapshot = GameSnapshot()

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
        style.configure("Hint.TLabel", foreground="#555555", font=("Segoe UI", 8))
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 6))

    def _build_layout(self) -> None:
        root_frame = ttk.Frame(self, padding=10)
        root_frame.pack(fill=tk.BOTH, expand=True)

        # Üst başlık ve kontrol çubuğu
        header = ttk.Frame(root_frame)
        header.pack(fill=tk.X, pady=(0, 6))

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
        self.warning_label.pack(fill=tk.X, pady=(0, 4))

        # Yerel sunucu bağlantı çubuğu (127.0.0.1)
        conn_bar = ttk.Labelframe(
            root_frame,
            text="Yerel Game Server Bağlantısı (127.0.0.1)",
            padding=6,
            style="Section.TLabelframe",
        )
        conn_bar.pack(fill=tk.X, pady=(0, 6))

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
        columns.columnconfigure(0, weight=5)
        columns.columnconfigure(1, weight=6)
        columns.rowconfigure(0, weight=1)

        left_col = ttk.Frame(columns)
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right_col = ttk.Frame(columns)
        right_col.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self._build_metin_section(left_col)
        self._build_item_filter_section(left_col)
        self._build_map_section(right_col)
        self._build_waypoint_section(right_col)
        self._build_status_section(right_col)

        # Alt log alanı
        log_frame = ttk.Labelframe(
            root_frame, text="İşlem Kaydı", padding=6, style="Section.TLabelframe"
        )
        log_frame.pack(fill=tk.X, pady=(6, 0))
        self.log_text = tk.Text(log_frame, height=5, state=tk.DISABLED, wrap=tk.WORD)
        log_scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.X, expand=True)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_metin_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text=f"Metin Tanıma ve Seçimi — Lv 5–120 ({len(METIN_PROTOS)} taş)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        search_row = ttk.Frame(frame)
        search_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(search_row, text="Ara:").pack(side=tk.LEFT, padx=(0, 4))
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

        # Kaydırılabilir metin listesi
        list_container = ttk.Frame(frame)
        list_container.pack(fill=tk.BOTH, expand=True)
        self.metin_canvas = tk.Canvas(list_container, highlightthickness=0)
        metin_scroll = ttk.Scrollbar(
            list_container, orient=tk.VERTICAL, command=self.metin_canvas.yview
        )
        self.metin_list_frame = ttk.Frame(self.metin_canvas)
        self.metin_list_frame.bind(
            "<Configure>",
            lambda _e: self.metin_canvas.configure(scrollregion=self.metin_canvas.bbox("all")),
        )
        self.metin_canvas.create_window((0, 0), window=self.metin_list_frame, anchor="nw")
        self.metin_canvas.configure(yscrollcommand=metin_scroll.set)
        self.metin_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        metin_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        for vnum in METIN_PROTOS:
            self._metin_vars[vnum] = tk.BooleanVar(value=False)

        self._refresh_metin_list()

    def _refresh_metin_list(self) -> None:
        for child in self.metin_list_frame.winfo_children():
            child.destroy()
        query = self.metin_search_var.get()
        for vnum in find_metin_vnums_by_name(query):
            proto = METIN_PROTOS[vnum]
            cb = ttk.Checkbutton(
                self.metin_list_frame,
                text=f"Lv {proto.level:>3} | [{proto.vnum}] {proto.name}",
                variable=self._metin_vars[vnum],
                command=self._sync_config_from_widgets,
            )
            cb.pack(anchor=tk.W, pady=1)

    def _build_item_filter_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text=f"Eşya Toplama Filtresi (3 Slot — {len(ITEM_PROTOS)} eşya)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X)

        for idx in range(ItemFilter.SLOT_COUNT):
            row = ttk.Frame(frame)
            row.pack(fill=tk.X, pady=2)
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

    def _build_map_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text=f"Harita Seçimi ve Koordinat Izgarası ({len(MAPS)} harita)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X, pady=(0, 6))

        top_row = ttk.Frame(frame)
        top_row.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(top_row, text="Harita:").pack(side=tk.LEFT, padx=(0, 4))
        self.map_var = tk.StringVar(value=format_map_option(get_map_info(DEFAULT_MAP_CODE)))
        self.map_combo = ttk.Combobox(
            top_row,
            textvariable=self.map_var,
            values=self._map_options,
            state="readonly",
        )
        self.map_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.map_combo.bind("<<ComboboxSelected>>", lambda _e: self._on_map_changed())
        ttk.Button(
            top_row,
            text="Metinlerini Seç",
            command=self._select_map_metins,
        ).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(
            top_row,
            text="Görsel Ekle",
            command=self._on_pick_map_image,
        ).pack(side=tk.LEFT)

        self.map_info_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.map_info_var, style="Hint.TLabel").pack(
            anchor=tk.W, pady=(0, 4)
        )

        self.map_canvas = tk.Canvas(
            frame,
            width=MAP_CANVAS_WIDTH,
            height=MAP_CANVAS_HEIGHT,
            bg="#1e242b",
            highlightthickness=1,
            highlightbackground="#4b5563",
        )
        self.map_canvas.pack(fill=tk.X)
        self.map_canvas.bind("<Motion>", self._on_map_hover)
        self.map_canvas.bind("<Button-1>", self._on_map_click)

        self.hover_coord_var = tk.StringVar(
            value="Harita üzerinde gezinin veya tıklayarak X / Y doldurun."
        )
        ttk.Label(frame, textvariable=self.hover_coord_var, style="Hint.TLabel").pack(
            anchor=tk.W, pady=(3, 0)
        )

    def _build_waypoint_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Devriye Noktaları (Yerel Koordinat)",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        input_row = ttk.Frame(frame)
        input_row.pack(fill=tk.X, pady=(0, 2))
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
        ttk.Entry(input_row, textvariable=self.wp_label_var, width=14).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 6)
        )
        ttk.Button(input_row, text="Ekle", width=7, command=self._on_add_waypoint).pack(
            side=tk.LEFT
        )

        ttk.Label(
            frame,
            text="Etiket: İsteğe bağlı kısa isim (ör. 'Köy çıkışı', 'Orta bölge') — listede ve loglarda noktayı ayırt etmenizi sağlar.",
            style="Hint.TLabel",
        ).pack(anchor=tk.W, pady=(0, 4))

        list_box_frame = ttk.Frame(frame)
        list_box_frame.pack(fill=tk.BOTH, expand=True)
        self.wp_listbox = tk.Listbox(list_box_frame, height=5)
        wp_scroll = ttk.Scrollbar(list_box_frame, orient=tk.VERTICAL, command=self.wp_listbox.yview)
        self.wp_listbox.configure(yscrollcommand=wp_scroll.set)
        self.wp_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        wp_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        btn_row = ttk.Frame(frame)
        btn_row.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(btn_row, text="Seçileni Sil", command=self._on_remove_waypoint).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(btn_row, text="Tümünü Temizle", command=self._on_clear_waypoints).pack(
            side=tk.LEFT
        )

    def _build_status_section(self, parent: ttk.Frame) -> None:
        frame = ttk.Labelframe(
            parent,
            text="Canlı Koordinat ve Karakter Durumu",
            padding=8,
            style="Section.TLabelframe",
        )
        frame.pack(fill=tk.X)

        self.char_name_var = tk.StringVar(value="-")
        self.map_name_var = tk.StringVar(value="Bağlı değil")
        self.coord_var = tk.StringVar(value="X: 0, Y: 0")
        self.state_var = tk.StringVar(value="BOSTA")
        self.inv_var = tk.StringVar(value="0 / 12")
        self.nearby_metins_var = tk.StringVar(value="0")

        rows = [
            ("Karakter:", self.char_name_var, "Durum:", self.state_var),
            ("Harita:", self.map_name_var, "Envanter:", self.inv_var),
            ("Konum (x, y):", self.coord_var, "Görünür Metin:", self.nearby_metins_var),
        ]
        for r, (l1, v1, l2, v2) in enumerate(rows):
            ttk.Label(frame, text=l1, width=13).grid(row=r, column=0, sticky=tk.W, pady=1)
            ttk.Label(frame, textvariable=v1, width=22).grid(row=r, column=1, sticky=tk.W, pady=1)
            ttk.Label(frame, text=l2, width=13).grid(row=r, column=2, sticky=tk.W, pady=1)
            ttk.Label(frame, textvariable=v2).grid(row=r, column=3, sticky=tk.W, pady=1)

    def _current_map(self) -> MapInfo:
        return get_map_info(self.config_data.selected_map_code)

    def _map_draw_rect(self, map_info: MapInfo) -> tuple[float, float, float, float]:
        canvas_w = max(self.map_canvas.winfo_width(), MAP_CANVAS_WIDTH)
        canvas_h = max(self.map_canvas.winfo_height(), MAP_CANVAS_HEIGHT)
        avail_w = max(canvas_w - 2 * MAP_PADDING, 50)
        avail_h = max(canvas_h - 2 * MAP_PADDING, 50)
        aspect = map_info.max_local_x / map_info.max_local_y
        if avail_w / avail_h > aspect:
            draw_h = avail_h
            draw_w = draw_h * aspect
        else:
            draw_w = avail_w
            draw_h = draw_w / aspect
        left = (canvas_w - draw_w) / 2
        top = (canvas_h - draw_h) / 2
        return left, top, draw_w, draw_h

    def _canvas_to_local(self, cx: float, cy: float) -> tuple[int, int] | None:
        info = self._current_map()
        left, top, draw_w, draw_h = self._map_draw_rect(info)
        if not (left <= cx <= left + draw_w and top <= cy <= top + draw_h):
            return None
        lx = round(((cx - left) / draw_w) * info.max_local_x)
        ly = round(((cy - top) / draw_h) * info.max_local_y)
        return lx, ly

    def _local_to_canvas(self, lx: float, ly: float, info: MapInfo) -> tuple[float, float]:
        left, top, draw_w, draw_h = self._map_draw_rect(info)
        cx = left + (lx / info.max_local_x) * draw_w
        cy = top + (ly / info.max_local_y) * draw_h
        return cx, cy

    def _redraw_map_canvas(self) -> None:
        info = self._current_map()
        self.map_canvas.delete("all")
        self._map_bg_image = None
        left, top, draw_w, draw_h = self._map_draw_rect(info)

        # Kullanıcı kendi sunucu görselini assets/maps/<map_code>.(png|jpg|jpeg|webp) olarak koyarsa tam sığdırarak çiz
        img_path = info.find_image_path()
        if img_path is not None:
            target_w = max(1, round(draw_w))
            target_h = max(1, round(draw_h))
            try:
                if Image is not None and ImageTk is not None:
                    with Image.open(img_path) as pil_img:
                        resized = pil_img.convert("RGBA").resize(
                            (target_w, target_h), Image.Resampling.LANCZOS
                        )
                    self._map_bg_image = ImageTk.PhotoImage(resized)
                elif img_path.suffix.lower() == ".png":
                    self._map_bg_image = tk.PhotoImage(file=str(img_path))
                if self._map_bg_image is not None:
                    self.map_canvas.create_image(
                        left, top, anchor="nw", image=self._map_bg_image
                    )
            except (OSError, tk.TclError):
                self._map_bg_image = None

        # Harita dış çerçevesi
        self.map_canvas.create_rectangle(
            left, top, left + draw_w, top + draw_h, outline="#60a5fa", width=1.5
        )

        # Sektör ızgarası (256 yerel birim = 1 sektör)
        for sx in range(1, info.width_sectors):
            x = left + (sx / info.width_sectors) * draw_w
            self.map_canvas.create_line(x, top, x, top + draw_h, fill="#334155", dash=(2, 3))
        for sy in range(1, info.height_sectors):
            y = top + (sy / info.height_sectors) * draw_h
            self.map_canvas.create_line(left, y, left + draw_w, y, fill="#334155", dash=(2, 3))

        # Köşe koordinat etiketleri
        self.map_canvas.create_text(
            left + 4, top + 4, anchor="nw", text="(0, 0)", fill="#94a3b8", font=("Segoe UI", 7)
        )
        self.map_canvas.create_text(
            left + draw_w - 4,
            top + draw_h - 4,
            anchor="se",
            text=f"({info.max_local_x}, {info.max_local_y})",
            fill="#94a3b8",
            font=("Segoe UI", 7),
        )

        # Devriye noktaları ve rota çizgileri
        pts: list[tuple[float, float]] = []
        for idx, wp in enumerate(self.config_data.waypoints, start=1):
            cx, cy = self._local_to_canvas(wp.pos.x, wp.pos.y, info)
            pts.append((cx, cy))
        if len(pts) >= 2:
            flat = [coord for pt in pts for coord in pt]
            self.map_canvas.create_line(*flat, fill="#fbbf24", width=1.5, dash=(4, 2))
        for idx, (cx, cy) in enumerate(pts, start=1):
            self.map_canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#f59e0b", outline="#ffffff")
            self.map_canvas.create_text(
                cx, cy - 10, text=str(idx), fill="#fde68a", font=("Segoe UI", 8, "bold")
            )

        # Sunucu bağlıysa canlı karakter işareti
        if self._last_snapshot.connected:
            lx, ly = self._last_snapshot.character_pos.x, self._last_snapshot.character_pos.y
            if info.is_within_bounds(lx, ly):
                cx, cy = self._local_to_canvas(lx, ly, info)
                self.map_canvas.create_oval(
                    cx - 6, cy - 6, cx + 6, cy + 6, fill="#22c55e", outline="#ffffff", width=1.5
                )

    def _update_map_info_label(self) -> None:
        info = self._current_map()
        metin_count = len(info.metin_vnums)
        img_path = info.find_image_path()
        img_status = f"Görsel: {img_path.name}" if img_path else "Görsel: Yok ('Görsel Ekle' ile ekleyin)"
        self.map_info_var.set(
            f"Index: {info.map_index} | Yerel: 0..{info.max_local_x} x 0..{info.max_local_y} | "
            f"Base: ({info.base_x}, {info.base_y}) | {metin_count} metin | {img_status}"
        )

    def _on_pick_map_image(self) -> None:
        info = self._current_map()
        selected = filedialog.askopenfilename(
            title=f"{info.name} için harita görseli seç",
            filetypes=[
                ("Görsel dosyaları", "*.png *.jpg *.jpeg *.webp"),
                ("Tüm dosyalar", "*.*"),
            ],
        )
        if not selected:
            return
        src = Path(selected)
        MAP_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        # Eski farklı uzantılı kopyaları temizle ki her harita tek görsel kullansın
        for old_ext in (".png", ".jpg", ".jpeg", ".webp"):
            old = MAP_IMAGES_DIR / f"{info.code}{old_ext}"
            if old.exists():
                old.unlink()
        dst = MAP_IMAGES_DIR / f"{info.code}{src.suffix.lower()}"
        shutil.copy2(src, dst)
        self._update_map_info_label()
        self._redraw_map_canvas()
        self._log(f"{info.name} için görsel eklendi: {dst}")

    def _on_map_changed(self) -> None:
        self.config_data.selected_map_code = parse_map_option(self.map_var.get())
        self._update_map_info_label()
        self._redraw_map_canvas()
        self.backend.update_config(self.config_data)
        info = self._current_map()
        self._log(f"Harita seçildi: {info.name} (0..{info.max_local_x} x 0..{info.max_local_y})")

    def _select_map_metins(self) -> None:
        info = self._current_map()
        if not info.metin_vnums:
            self._log(f"{info.name} için tanımlı varsayılan metin yok.")
            return
        for vnum in info.metin_vnums:
            if vnum in self._metin_vars:
                self._metin_vars[vnum].set(True)
        self._sync_config_from_widgets()
        self._log(f"{info.name} metinleri seçildi ({len(info.metin_vnums)} tür).")

    def _on_map_hover(self, event: tk.Event) -> None:
        coords = self._canvas_to_local(event.x, event.y)
        if coords is None:
            return
        lx, ly = coords
        info = self._current_map()
        gx, gy = info.local_to_global(lx, ly)
        self.hover_coord_var.set(
            f"Fare -> Yerel: ({lx}, {ly}) | Sunucu Global: ({gx}, {gy})  [Tıkla: X/Y doldur]"
        )

    def _on_map_click(self, event: tk.Event) -> None:
        coords = self._canvas_to_local(event.x, event.y)
        if coords is None:
            return
        lx, ly = coords
        self.wp_x_var.set(str(lx))
        self.wp_y_var.set(str(ly))
        self._log(f"Haritadan koordinat alındı: ({lx}, {ly})")

    def _apply_config_to_widgets(self) -> None:
        self.map_var.set(format_map_option(self._current_map()))
        self._update_map_info_label()
        for vnum, var in self._metin_vars.items():
            var.set(vnum in self.config_data.selected_metin_vnums)
        for idx, var in enumerate(self._filter_vars):
            vnum = self.config_data.item_filter.slots[idx]
            var.set(_format_item_option(vnum) if vnum in ITEM_PROTOS else EMPTY_SLOT_LABEL)
        self._refresh_waypoint_listbox()
        self._redraw_map_canvas()
        self.backend.update_config(self.config_data)

    def _sync_config_from_widgets(self) -> None:
        self.config_data.selected_map_code = parse_map_option(self.map_var.get())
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

        info = self._current_map()
        if not info.is_within_bounds(x, y):
            messagebox.showwarning(
                "Koordinat Harita Dışında",
                f"{info.name} için geçerli aralık: X 0..{info.max_local_x}, Y 0..{info.max_local_y}.",
            )
            return

        label = self.wp_label_var.get().strip()
        self.config_data.waypoints.append(Waypoint(pos=Vec2(x, y), label=label))
        self.wp_x_var.set("")
        self.wp_y_var.set("")
        self.wp_label_var.set("")
        self._refresh_waypoint_listbox()
        self._redraw_map_canvas()
        self.backend.update_config(self.config_data)
        self._log(f"Devriye noktası eklendi: ({round(x)}, {round(y)}) {label}".strip())

    def _on_remove_waypoint(self) -> None:
        selection = self.wp_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        removed = self.config_data.waypoints.pop(idx)
        self._refresh_waypoint_listbox()
        self._redraw_map_canvas()
        self.backend.update_config(self.config_data)
        x, y = removed.pos.to_int_tuple()
        self._log(f"Devriye noktası silindi: ({x}, {y})")

    def _on_clear_waypoints(self) -> None:
        if not self.config_data.waypoints:
            return
        self.config_data.waypoints.clear()
        self._refresh_waypoint_listbox()
        self._redraw_map_canvas()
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
        self._last_snapshot = snapshot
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

        if snapshot.connected:
            self._redraw_map_canvas()


def run_desktop_app() -> None:
    app = AutoHuntDesktopApp()
    app.mainloop()

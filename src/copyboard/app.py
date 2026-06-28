from __future__ import annotations

import tkinter as tk
from typing import Callable

from .monitors import Monitor, enable_dpi_awareness, enum_monitors
from .storage import CopyBoardStore, CopyItem, DataProtectionError


PANEL_WIDTH = 620
PANEL_HEIGHT = 780
MIN_PANEL_WIDTH = 520
MIN_PANEL_HEIGHT = 580
MAX_PANEL_WIDTH = 980
MAX_PANEL_HEIGHT = 1180
HANDLE_WIDTH = 20
COLLAPSE_DELAY_MS = 700
FONT_FAMILY = "Microsoft YaHei UI"
RESIZE_MARGIN = 8
SCROLLBAR_WIDTH = 9


THEMES = {
    "light": {
        "bg": "#f6f4ef",
        "surface": "#ffffff",
        "surface_alt": "#ece7dd",
        "text": "#1f2328",
        "muted": "#667085",
        "accent": "#2f6f73",
        "accent_text": "#ffffff",
        "danger": "#b33f3f",
        "border": "#ddd5c8",
    },
    "dark": {
        "bg": "#1f2327",
        "surface": "#2b3036",
        "surface_alt": "#384047",
        "text": "#f5f7f8",
        "muted": "#b2bbc3",
        "accent": "#79b88a",
        "accent_text": "#101b14",
        "danger": "#ff9b9b",
        "border": "#49535d",
    },
}


PALETTES = [
    ("海盐", {"bg": "#f6f4ef", "surface": "#ffffff", "surface_alt": "#ece7dd", "text": "#1f2328", "muted": "#667085", "accent": "#2f6f73", "border": "#ddd5c8"}),
    ("松林", {"bg": "#f2f5f0", "surface": "#ffffff", "surface_alt": "#e4eadf", "text": "#1e2a24", "muted": "#667367", "accent": "#4f7f52", "border": "#d4dece"}),
    ("墨蓝", {"bg": "#20252c", "surface": "#2b323b", "surface_alt": "#37424d", "text": "#f3f6f8", "muted": "#aeb8c3", "accent": "#8ab4f8", "border": "#465360"}),
    ("葡萄柚", {"bg": "#fff4f0", "surface": "#ffffff", "surface_alt": "#f5ded7", "text": "#2b2020", "muted": "#806c68", "accent": "#cf5c51", "border": "#ecd2cb"}),
    ("石墨", {"bg": "#efefed", "surface": "#fbfbfa", "surface_alt": "#dededb", "text": "#222222", "muted": "#666666", "accent": "#575b62", "border": "#d2d2ce"}),
    ("薄荷", {"bg": "#f1fbf6", "surface": "#ffffff", "surface_alt": "#def3e9", "text": "#182820", "muted": "#5f746b", "accent": "#2f9b78", "border": "#c8eadb"}),
    ("靛青", {"bg": "#f2f5ff", "surface": "#ffffff", "surface_alt": "#e3e9ff", "text": "#1d2438", "muted": "#65708d", "accent": "#5267c9", "border": "#d4dcfb"}),
    ("玫瑰", {"bg": "#fff3f7", "surface": "#ffffff", "surface_alt": "#f7dde8", "text": "#302028", "muted": "#806675", "accent": "#b85c82", "border": "#eccbd8"}),
    ("琥珀", {"bg": "#fff8e8", "surface": "#ffffff", "surface_alt": "#f5e8c7", "text": "#2d2415", "muted": "#7c6d54", "accent": "#b7791f", "border": "#ead8ad"}),
    ("天空", {"bg": "#eef7ff", "surface": "#ffffff", "surface_alt": "#dceeff", "text": "#172437", "muted": "#607087", "accent": "#2878bd", "border": "#c7def3"}),
    ("丁香", {"bg": "#f7f2ff", "surface": "#ffffff", "surface_alt": "#eadfff", "text": "#271f35", "muted": "#716382", "accent": "#7b5bb8", "border": "#ded0f5"}),
]


CUSTOM_SWATCHES = [
    "#2f6f73", "#2f9b78", "#4f7f52", "#2878bd", "#5267c9", "#7b5bb8",
    "#b85c82", "#cf5c51", "#b7791f", "#575b62", "#1f2328", "#f6f4ef",
    "#ffffff", "#ece7dd", "#def3e9", "#e3e9ff", "#f7dde8", "#f5e8c7",
]


COLOR_FIELDS = [
    ("accent", "强调色"),
    ("bg", "背景"),
    ("surface", "卡片"),
    ("surface_alt", "输入区"),
    ("text", "正文"),
    ("muted", "辅助文字"),
    ("border", "边框"),
]


def system_theme() -> str:
    try:
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if value else "dark"
    except OSError:
        return "light"


def shade(hex_color: str, amount: int) -> str:
    value = hex_color.lstrip("#")
    parts = [int(value[i : i + 2], 16) for i in (0, 2, 4)]
    shifted = [max(0, min(255, part + amount)) for part in parts]
    return "#" + "".join(f"{part:02x}" for part in shifted)


def readable_preview(text: str, limit: int = 260) -> str:
    compact = " ".join(line.strip() for line in text.splitlines() if line.strip())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1] + "..."


class CopyBoardApp:
    def __init__(self) -> None:
        enable_dpi_awareness()
        self.store = CopyBoardStore()
        self.settings = self.store.settings()
        self.monitors = enum_monitors()
        self._normalize_initial_placement()

        self.view = "main"
        self.expanded = False
        self.composer_open = False
        self.editing_item_id: str | None = None
        self.palette_open = False
        self.custom_open = False
        self.custom_field = "accent"

        self.collapse_after_id: str | None = None
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.dragging = False
        self.resizing = False
        self.resize_edges = ""
        self.resize_start_x = 0
        self.resize_start_y = 0
        self.resize_start_width = 0
        self.resize_start_height = 0
        self.resize_start_root_x = 0
        self.resize_start_root_y = 0
        self.pending_resize_geometry: str | None = None
        self.resize_after_id: str | None = None
        self.panel_shell: tk.Frame | None = None
        self.header_host: tk.Frame | None = None
        self.content_host: tk.Frame | None = None
        self.content_panel: tk.Frame | None = None
        self.page_frames: dict[str, tk.Frame] = {}
        self.page_dirty: set[str] = {"main", "settings"}
        self.header_dirty = True
        self.main_toolbar: tk.Frame | None = None
        self.settings_toolbar: tk.Frame | None = None
        self.pin_buttons: list[tk.Label] = []
        self.palette_area: tk.Frame | None = None
        self.palette_label: tk.Label | None = None
        self.palette_anchor: tk.Widget | None = None
        self.theme_buttons: dict[str, tk.Label] = {}
        self.last_geometry = ""

        self.root = tk.Tk()
        self.root.title("CopyBoard")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.quit_app)

        self.colors = self._colors()
        self._bind_window_events()
        self.render_collapsed()

    def run(self) -> None:
        self.root.mainloop()

    def _normalize_initial_placement(self) -> None:
        changed = False
        if not self.settings.get("theme_configured") and self.settings.get("theme") == "system":
            self.settings["theme"] = "light"
            changed = True
        if not self.settings.get("placement_configured"):
            self.settings["monitor_index"] = self._preferred_monitor_index()
            self.settings["edge"] = "right"
            self.settings["y_ratio"] = 0.38
            self.settings["placement_configured"] = True
            changed = True
        if changed:
            self.store.update_settings(**self.settings)

    def _preferred_monitor_index(self) -> int:
        if not self.monitors:
            return 0
        ranked = sorted(enumerate(self.monitors), key=lambda pair: (-pair[1].width * pair[1].height, pair[1].left))
        return ranked[0][0]

    def _colors(self) -> dict[str, str]:
        theme = self.settings.get("theme", "light")
        if theme == "system":
            theme = system_theme()
        base = dict(THEMES.get(theme, THEMES["light"]))
        if theme == "custom":
            base.update(self.settings.get("custom_colors", {}))
            base["accent_text"] = "#ffffff"
        base["accent_hover"] = shade(base["accent"], -18)
        return base

    def _bind_window_events(self) -> None:
        self.root.bind("<Enter>", lambda _event: self.expand())
        self.root.bind("<Leave>", lambda _event: self.schedule_collapse())
        self.root.bind("<Escape>", lambda _event: self.collapse())
        self.root.bind("<Motion>", self._update_resize_cursor, add="+")
        self.root.bind("<ButtonPress-1>", self._start_resize, add="+")
        self.root.bind("<B1-Motion>", self._resize_window, add="+")
        self.root.bind("<ButtonRelease-1>", self._end_resize, add="+")

    def _monitor(self) -> Monitor:
        index = int(self.settings.get("monitor_index", 0) or 0)
        if index < 0 or index >= len(self.monitors):
            index = self._preferred_monitor_index()
        return self.monitors[index]

    def _panel_height(self) -> int:
        monitor = self._monitor()
        saved_height = int(self.settings.get("panel_height", PANEL_HEIGHT) or PANEL_HEIGHT)
        return max(MIN_PANEL_HEIGHT, min(saved_height, monitor.height - 64, MAX_PANEL_HEIGHT))

    def _panel_width(self) -> int:
        saved_width = int(self.settings.get("panel_width", PANEL_WIDTH) or PANEL_WIDTH)
        return max(MIN_PANEL_WIDTH, min(saved_width, MAX_PANEL_WIDTH))

    def _window_y(self, height: int) -> int:
        monitor = self._monitor()
        ratio = float(self.settings.get("y_ratio", 0.38) or 0.38)
        ratio = min(1.0, max(0.0, ratio))
        return monitor.top + int(max(0, monitor.height - height) * ratio)

    def _geometry(self, expanded: bool) -> str:
        monitor = self._monitor()
        height = self._panel_height()
        width = self._panel_width() if expanded else HANDLE_WIDTH
        y = self._window_y(height)
        x = monitor.left if self.settings.get("edge") == "left" else monitor.right - width
        return f"{width}x{height}+{x}+{y}"

    def _apply_geometry(self, geometry: str) -> None:
        if self.last_geometry != geometry and self.root.winfo_geometry() != geometry:
            self.root.geometry(geometry)
        self.last_geometry = geometry

    def _configure_root_bg(self, color: str) -> None:
        if self.root.cget("bg") != color:
            self.root.configure(bg=color)

    def _layout_width(self) -> int:
        width = self.root.winfo_width()
        if self.expanded and width > HANDLE_WIDTH:
            return max(MIN_PANEL_WIDTH, min(width, MAX_PANEL_WIDTH))
        return self._panel_width()

    def _clear(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()
        self.panel_shell = None
        self.header_host = None
        self.content_host = None
        self.content_panel = None
        self.page_frames = {}
        self.page_dirty = {"main", "settings"}
        self.header_dirty = True
        self.main_toolbar = None
        self.settings_toolbar = None
        self.pin_buttons = []
        self.palette_area = None
        self.palette_label = None
        self.palette_anchor = None
        self.theme_buttons = {}

    def _mark_page_dirty(self, name: str) -> None:
        self.page_dirty.add(name)

    def _mark_all_dirty(self) -> None:
        self.page_dirty = {"main", "settings"}
        self.header_dirty = True

    def render_collapsed(self) -> None:
        self.expanded = False
        self._clear()
        self._configure_root_bg(self.colors["accent"])
        self._apply_geometry(self._geometry(False))
        handle = tk.Frame(self.root, bg=self.colors["accent"], cursor="hand2")
        handle.pack(fill="both", expand=True)
        tk.Label(handle, text="COPY", bg=self.colors["accent"], fg=self.colors["accent_text"], font=(FONT_FAMILY, 9, "bold"), wraplength=14, cursor="hand2").pack(expand=True, fill="both")
        handle.bind("<Enter>", lambda _event: self.expand())
        self._bind_drag(handle)

    def expand(self) -> None:
        self.cancel_collapse()
        if self.expanded:
            return
        self.expanded = True
        self._clear()
        self._configure_root_bg(self.colors["bg"])
        self._apply_geometry(self._geometry(True))
        self._render_panel()

    def collapse(self) -> None:
        if self.settings.get("pinned"):
            return
        self.render_collapsed()

    def quit_app(self) -> None:
        self.cancel_collapse()
        self.root.destroy()

    def force_collapse(self) -> None:
        self.settings["pinned"] = False
        self.store.update_settings(pinned=False)
        self.render_collapsed()

    def schedule_collapse(self) -> None:
        if self.settings.get("pinned") or self.dragging or self.resizing:
            return
        self.cancel_collapse()
        self.collapse_after_id = self.root.after(COLLAPSE_DELAY_MS, self._collapse_if_pointer_outside)

    def cancel_collapse(self) -> None:
        if self.collapse_after_id:
            self.root.after_cancel(self.collapse_after_id)
            self.collapse_after_id = None

    def _collapse_if_pointer_outside(self) -> None:
        self.collapse_after_id = None
        x = self.root.winfo_pointerx()
        y = self.root.winfo_pointery()
        wx = self.root.winfo_rootx()
        wy = self.root.winfo_rooty()
        ww = self.root.winfo_width()
        wh = self.root.winfo_height()
        if not (wx <= x <= wx + ww and wy <= y <= wy + wh):
            self.collapse()

    def _render_panel(self) -> None:
        self._ensure_panel_shell()
        if self.header_host is None or self.content_host is None:
            return
        if self.header_dirty or not self.header_host.winfo_children():
            self._render_header(self.header_host)
            self.header_dirty = False
        self._sync_header()
        content = self._page(self.view)
        content.lift()
        self.content_panel = content

    def _page(self, name: str) -> tk.Frame:
        page = self.page_frames.get(name)
        if page is None or not page.winfo_exists():
            if self.content_host is None:
                raise RuntimeError("Panel content host is not ready.")
            page = tk.Frame(self.content_host, bg=self.colors["bg"])
            page.place(x=0, y=0, relwidth=1, relheight=1)
            self.page_frames[name] = page
            self.page_dirty.add(name)
        elif page.cget("bg") != self.colors["bg"]:
            page.configure(bg=self.colors["bg"])

        if name in self.page_dirty:
            for child in page.winfo_children():
                child.destroy()
            if name == "settings":
                self._render_settings(page)
            else:
                self._render_main(page)
            self.page_dirty.discard(name)
        return page

    def _ensure_panel_shell(self) -> None:
        if self.panel_shell is not None and self.panel_shell.winfo_exists():
            self.panel_shell.configure(bg=self.colors["bg"])
            if self.header_host is not None and self.header_host.winfo_exists():
                self.header_host.configure(bg=self.colors["bg"])
            if self.content_host is not None and self.content_host.winfo_exists():
                self.content_host.configure(bg=self.colors["bg"])
            return
        shell = tk.Frame(self.root, bg=self.colors["bg"], padx=22, pady=20)
        shell.place(x=0, y=0, relwidth=1, relheight=1)
        self.panel_shell = shell
        self.header_host = tk.Frame(shell, bg=self.colors["bg"])
        self.header_host.pack(fill="x")
        self.content_host = tk.Frame(shell, bg=self.colors["bg"])
        self.content_host.pack(fill="both", expand=True)

    def _render_header(self, parent: tk.Frame) -> None:
        for child in parent.winfo_children():
            child.destroy()
        self.main_toolbar = None
        self.settings_toolbar = None
        self.pin_buttons = []
        header = tk.Frame(parent, bg=self.colors["bg"], cursor="fleur")
        header.pack(fill="x", pady=(0, 14))
        self._bind_drag(header)

        top = tk.Frame(header, bg=self.colors["bg"], cursor="fleur")
        top.pack(fill="x")
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=0)
        self._bind_drag(top)

        title_box = tk.Frame(top, bg=self.colors["bg"], cursor="fleur")
        title_box.grid(row=0, column=0, sticky="nw", padx=(0, 14))
        self._bind_drag(title_box)
        title_label = tk.Label(title_box, text="CopyBoard", bg=self.colors["bg"], fg=self.colors["text"], font=(FONT_FAMILY, 22, "bold"), cursor="fleur")
        title_label.pack(anchor="w")
        self._bind_drag(title_label)
        self.status_label = tk.Label(title_box, text="", bg=self.colors["bg"], fg=self.colors["muted"], font=(FONT_FAMILY, 11), cursor="fleur")
        self.status_label.pack(anchor="w", pady=(3, 0))
        self._bind_drag(self.status_label)

        toolbar_host = tk.Frame(top, bg=self.colors["bg"])
        toolbar_host.grid(row=0, column=1, sticky="ne")
        self.main_toolbar = tk.Frame(toolbar_host, bg=self.colors["bg"])
        self.settings_toolbar = tk.Frame(toolbar_host, bg=self.colors["bg"])
        self.main_toolbar.grid(row=0, column=0, sticky="ne")
        self.settings_toolbar.grid(row=0, column=0, sticky="ne")
        shared_buttons = [
            ("", self.toggle_pin, "ghost", "pin"),
            ("收起", self.force_collapse, "ghost", ""),
            ("退出", self.quit_app, "danger", ""),
        ]
        self._render_toolbar(
            self.main_toolbar,
            [
                ("+ 新增文本", self.open_composer, "primary", ""),
                ("设置", self.show_settings, "ghost", ""),
                *shared_buttons,
            ],
        )
        self._render_toolbar(
            self.settings_toolbar,
            [
                ("返回列表", self.show_main, "ghost", ""),
                *shared_buttons,
            ],
        )
        self._sync_header()

    def _render_toolbar(self, toolbar: tk.Frame, buttons: list[tuple[str, Callable[[], None], str, str]]) -> None:
        max_cols = 5 if self._layout_width() >= 760 else 3
        for row_start in range(0, len(buttons), max_cols):
            row_frame = tk.Frame(toolbar, bg=self.colors["bg"])
            row_frame.pack(anchor="e", pady=(0, 8))
            for text, command, kind, role in buttons[row_start : row_start + max_cols]:
                button = self._button(row_frame, text, command, kind=kind)
                button.pack(side="left", padx=(8, 0))
                if role == "pin":
                    self.pin_buttons.append(button)

    def _sync_header(self) -> None:
        if hasattr(self, "status_label") and self.status_label.winfo_exists():
            subtitle = "所有设置都在这个面板里完成" if self.view == "settings" else "快速输入、点击复制、按条隐藏内容"
            self.status_label.configure(text=subtitle)
        pin_text = "取消固定" if self.settings.get("pinned") else "固定"
        for button in self.pin_buttons:
            if button.winfo_exists():
                button.configure(text=pin_text)
        if self.main_toolbar is not None and self.main_toolbar.winfo_exists():
            if self.view == "main":
                self.main_toolbar.grid()
                self.main_toolbar.lift()
            else:
                self.main_toolbar.grid_remove()
        if self.settings_toolbar is not None and self.settings_toolbar.winfo_exists():
            if self.view == "settings":
                self.settings_toolbar.grid()
                self.settings_toolbar.lift()
            else:
                self.settings_toolbar.grid_remove()

    def _sync_theme_buttons(self) -> None:
        current = self.settings.get("theme", "light")
        for value, button in self.theme_buttons.items():
            if button.winfo_exists():
                self._style_button(button, "primary" if value == current else "ghost")

    def _render_main(self, parent: tk.Frame) -> None:
        if self.composer_open or self.editing_item_id:
            self._render_composer(parent)
        self._render_list(parent)

    def _render_composer(self, parent: tk.Frame) -> None:
        card = self._card(parent, padx=16, pady=14)
        card.pack(fill="x", pady=(0, 14))
        heading = "编辑文本" if self.editing_item_id else "新增文本"
        tk.Label(card, text=heading, bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 14, "bold")).pack(anchor="w")

        input_style = {
            "wrap": "word",
            "bg": self.colors["surface_alt"],
            "fg": self.colors["text"],
            "insertbackground": self.colors["text"],
            "insertwidth": 2,
            "relief": "flat",
            "borderwidth": 0,
            "highlightthickness": 0,
            "padx": 12,
            "pady": 10,
            "font": (FONT_FAMILY, 13),
        }
        tk.Label(card, text="先写内容", bg=self.colors["surface"], fg=self.colors["muted"], font=(FONT_FAMILY, 10)).pack(anchor="w", pady=(12, 5))
        self.content_box = tk.Text(card, height=5, **input_style)
        self.content_box.pack(fill="x")
        self.content_box.bind("<Return>", self._content_return)

        tk.Label(card, text="标题，可不填", bg=self.colors["surface"], fg=self.colors["muted"], font=(FONT_FAMILY, 10)).pack(anchor="w", pady=(12, 5))
        self.title_box = tk.Text(card, height=1, **{**input_style, "wrap": "none"})
        self.title_box.pack(fill="x")
        self.title_box.bind("<Return>", lambda _event: self.save_composer() or "break")

        self.visible_var = tk.BooleanVar(value=bool(self.settings.get("show_content", True)))
        controls = tk.Frame(card, bg=self.colors["surface"])
        controls.pack(fill="x", pady=(14, 0))
        self._checkbox(controls, "保存后在卡片中显示内容", self.visible_var).pack(side="left")
        self._button(controls, "保存", self.save_composer, kind="primary").pack(side="right")
        self._button(controls, "取消新增" if not self.editing_item_id else "取消编辑", self.cancel_edit, kind="ghost").pack(side="right", padx=(0, 8))

        if self.editing_item_id:
            self._fill_editor_from_item()
        self.content_box.focus_set()

    def _content_return(self, event: tk.Event) -> str | None:
        if event.state & 0x0001:
            return None
        self.title_box.focus_set()
        return "break"

    def _render_list(self, parent: tk.Frame) -> None:
        list_shell = tk.Frame(parent, bg=self.colors["bg"])
        list_shell.pack(fill="both", expand=True)
        canvas = tk.Canvas(list_shell, bg=self.colors["bg"], highlightthickness=0, borderwidth=0)
        scroll_track = tk.Canvas(list_shell, width=SCROLLBAR_WIDTH, bg=self.colors["bg"], highlightthickness=0, borderwidth=0)
        scroll_thumb = scroll_track.create_rectangle(0, 0, SCROLLBAR_WIDTH, 40, fill=self.colors["border"], outline="")
        self.items_frame = tk.Frame(canvas, bg=self.colors["bg"])
        frame_id = canvas.create_window((0, 0), window=self.items_frame, anchor="nw")
        canvas.configure(yscrollcommand=lambda first, last: self._set_scroll_thumb(scroll_track, scroll_thumb, first, last))
        canvas.bind("<Configure>", lambda event: self._on_canvas_configure(canvas, frame_id, event.width))
        self.items_frame.bind("<Configure>", lambda _event: self._sync_scroll_region(canvas))
        canvas.bind_all("<MouseWheel>", lambda event: self._on_mousewheel(canvas, event))
        scroll_track.bind("<Configure>", lambda _event: self._set_scroll_thumb(scroll_track, scroll_thumb, *canvas.yview()))
        scroll_track.bind("<Button-1>", lambda event: self._scroll_track_to(canvas, event))
        scroll_track.bind("<B1-Motion>", lambda event: self._scroll_track_to(canvas, event))
        canvas.pack(side="left", fill="both", expand=True)
        scroll_track.pack(side="right", fill="y", padx=(8, 0))

        items = self.store.list_items()
        if not items:
            empty = self._card(self.items_frame, padx=18, pady=22)
            empty.pack(fill="x")
            tk.Label(empty, text="还没有文本", bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 15, "bold")).pack(anchor="w")
            tk.Label(empty, text="点击 + 新增文本，在面板里写内容。", bg=self.colors["surface"], fg=self.colors["muted"], font=(FONT_FAMILY, 11)).pack(anchor="w", pady=(8, 0))
            self._button(empty, "+ 新增文本", self.open_composer, kind="primary").pack(anchor="w", pady=(14, 0))
            return
        for item in items:
            self._item_card(self.items_frame, item)
        self.root.after_idle(lambda: canvas.yview_moveto(0.0))

    def _on_canvas_configure(self, canvas: tk.Canvas, frame_id: int, width: int) -> None:
        canvas.itemconfigure(frame_id, width=width)
        self._sync_scroll_region(canvas)

    def _sync_scroll_region(self, canvas: tk.Canvas) -> None:
        canvas.configure(scrollregion=canvas.bbox("all"))
        if canvas.bbox("all"):
            content_height = canvas.bbox("all")[3] - canvas.bbox("all")[1]
            if content_height <= canvas.winfo_height():
                canvas.yview_moveto(0.0)

    def _set_scroll_thumb(self, track: tk.Canvas, thumb_id: int, first: str | float, last: str | float) -> None:
        first_f = float(first)
        last_f = float(last)
        height = max(1, track.winfo_height())
        if last_f - first_f >= 0.999:
            track.itemconfigure(thumb_id, state="hidden")
            return
        track.itemconfigure(thumb_id, state="normal", fill=self.colors["accent"])
        y0 = int(first_f * height)
        y1 = max(y0 + 42, int(last_f * height))
        if y1 > height:
            y1 = height
            y0 = max(0, y1 - 42)
        track.coords(thumb_id, 0, y0, SCROLLBAR_WIDTH, y1)

    def _scroll_track_to(self, canvas: tk.Canvas, event: tk.Event) -> str:
        bbox = canvas.bbox("all")
        if not bbox or bbox[3] - bbox[1] <= canvas.winfo_height():
            canvas.yview_moveto(0.0)
            return "break"
        visible = canvas.winfo_height() / max(1, bbox[3] - bbox[1])
        ratio = event.y / max(1, event.widget.winfo_height())
        canvas.yview_moveto(max(0.0, min(1.0, ratio - visible / 2)))
        return "break"

    def _on_mousewheel(self, canvas: tk.Canvas, event: tk.Event) -> str:
        bbox = canvas.bbox("all")
        if not bbox or bbox[3] - bbox[1] <= canvas.winfo_height():
            canvas.yview_moveto(0.0)
            return "break"
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def _item_card(self, parent: tk.Frame, item: CopyItem) -> None:
        card = self._card(parent, padx=16, pady=14)
        card.pack(fill="x", pady=(0, 12))
        copy_action = lambda _event=None, item_id=item.id, title=item.title: self.copy_item(item_id, title)
        self._bind_copy_recursive(card, copy_action)
        top = tk.Frame(card, bg=self.colors["surface"])
        top.pack(fill="x")
        tk.Label(top, text=item.title, bg=self.colors["surface"], fg=self.colors["muted"], font=(FONT_FAMILY, 10, "bold"), anchor="w", cursor="hand2").pack(side="left", fill="x", expand=True)
        self._button(top, "隐藏内容" if item.visible else "显示内容", lambda item_id=item.id, visible=item.visible: self.toggle_item_visibility(item_id, visible), kind="ghost", small=True).pack(side="right", padx=(8, 0))
        self._button(top, "编辑", lambda item_id=item.id: self.start_edit(item_id), kind="ghost", small=True).pack(side="right", padx=(8, 0))
        self._button(top, "删除", lambda item_id=item.id: self.delete_item(item_id), kind="danger", small=True).pack(side="right")
        preview = self._preview_for(item) if item.visible else "内容已隐藏"
        preview_color = self.colors["text"] if item.visible else self.colors["muted"]
        body = tk.Label(card, text=preview, bg=self.colors["surface"], fg=preview_color, font=(FONT_FAMILY, 14), anchor="w", justify="left", wraplength=max(360, self._layout_width() - 86), cursor="hand2")
        body.pack(fill="x", pady=(9, 0))
        self._bind_copy_recursive(card, copy_action)

    def _bind_copy_recursive(self, widget: tk.Widget, callback: Callable[[], None]) -> None:
        if isinstance(widget, tk.Button) or getattr(widget, "_copyboard_button", False):
            return
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", lambda _event: callback())
        for child in widget.winfo_children():
            self._bind_copy_recursive(child, callback)

    def _render_settings(self, parent: tk.Frame) -> None:
        self.theme_buttons = {}
        scroll_shell = tk.Frame(parent, bg=self.colors["bg"])
        scroll_shell.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroll_shell, bg=self.colors["bg"], highlightthickness=0, borderwidth=0)
        scroll_track = tk.Canvas(scroll_shell, width=SCROLLBAR_WIDTH, bg=self.colors["bg"], highlightthickness=0, borderwidth=0)
        scroll_thumb = scroll_track.create_rectangle(0, 0, SCROLLBAR_WIDTH, 40, fill=self.colors["border"], outline="")
        settings = self._card(canvas, padx=18, pady=16)
        frame_id = canvas.create_window((0, 0), window=settings, anchor="nw")
        canvas.configure(yscrollcommand=lambda first, last: self._set_scroll_thumb(scroll_track, scroll_thumb, first, last))
        canvas.bind("<Configure>", lambda event: self._on_canvas_configure(canvas, frame_id, event.width))
        settings.bind("<Configure>", lambda _event: self._sync_scroll_region(canvas))
        canvas.bind_all("<MouseWheel>", lambda event: self._on_mousewheel(canvas, event))
        scroll_track.bind("<Configure>", lambda _event: self._set_scroll_thumb(scroll_track, scroll_thumb, *canvas.yview()))
        scroll_track.bind("<Button-1>", lambda event: self._scroll_track_to(canvas, event))
        scroll_track.bind("<B1-Motion>", lambda event: self._scroll_track_to(canvas, event))
        canvas.pack(side="left", fill="both", expand=True)
        scroll_track.pack(side="right", fill="y", padx=(8, 0))
        self._settings_section(settings, "外观")
        row = tk.Frame(settings, bg=self.colors["surface"])
        row.pack(fill="x", pady=(8, 16))
        for value, label in [("light", "浅色"), ("dark", "深色"), ("system", "跟随系统")]:
            button = self._choice(row, label, self.settings.get("theme") == value, lambda value=value: self.set_theme(value))
            button.pack(side="left", padx=(0, 8))
            self.theme_buttons[value] = button

        self._settings_section(settings, "配色方案")
        palette_row = tk.Frame(settings, bg=self.colors["surface"])
        palette_row.pack(fill="x", pady=(8, 8))
        self._palette_select(palette_row).pack(side="left", fill="x", expand=True)
        self.palette_area = tk.Frame(settings, bg=self.colors["surface"])

        self.palette_anchor = self._settings_section(settings, "停靠位置")
        self._refresh_palette_area()
        monitor_row = tk.Frame(settings, bg=self.colors["surface"])
        monitor_row.pack(fill="x", pady=(8, 12))
        for index, monitor in enumerate(self.monitors):
            selected = index == int(self.settings.get("monitor_index", 0) or 0)
            self._choice(monitor_row, f"屏幕 {index + 1}  {monitor.width}x{monitor.height}", selected, lambda index=index: self.set_monitor(index)).pack(side="left", padx=(0, 8))
        side_row = tk.Frame(settings, bg=self.colors["surface"])
        side_row.pack(fill="x", pady=(0, 12))
        self._choice(side_row, "贴左侧", self.settings.get("edge") == "left", lambda: self.set_edge("left")).pack(side="left", padx=(0, 8))
        self._choice(side_row, "贴右侧", self.settings.get("edge") == "right", lambda: self.set_edge("right")).pack(side="left", padx=(0, 8))
        y_row = tk.Frame(settings, bg=self.colors["surface"])
        y_row.pack(fill="x")
        for label, ratio in [("靠上", 0.12), ("居中", 0.45), ("靠下", 0.78)]:
            selected = abs(float(self.settings.get("y_ratio", 0.38)) - ratio) < 0.08
            self._choice(y_row, label, selected, lambda ratio=ratio: self.set_y_ratio(ratio)).pack(side="left", padx=(0, 8))

    def _palette_select(self, parent: tk.Widget) -> tk.Frame:
        frame = self._card(parent, padx=12, pady=9)
        callback = lambda _event=None: self.toggle_palette_options()
        frame.bind("<Button-1>", callback)
        label_row = tk.Frame(frame, bg=self.colors["surface"], cursor="hand2")
        label_row.pack(fill="x")
        self.palette_label = tk.Label(label_row, text=f"{self._current_palette_name()}  ▾", bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 11, "bold"), cursor="hand2")
        self.palette_label.pack(side="left")
        self._swatches(label_row, self.colors).pack(side="right")
        self._bind_click_recursive(label_row, callback)
        return frame

    def _palette_options(self, parent: tk.Frame) -> None:
        options = self._card(parent, padx=10, pady=10)
        options.pack(fill="x", pady=(0, 14))
        for index, (name, colors) in enumerate(PALETTES):
            option = self._palette_option(options, name, colors)
            option.grid(row=index // 2, column=index % 2, sticky="ew", padx=(0 if index % 2 == 0 else 8, 8 if index % 2 == 0 else 0), pady=5)
        custom_index = len(PALETTES)
        self._palette_custom_option(options).grid(
            row=custom_index // 2,
            column=custom_index % 2,
            sticky="ew",
            padx=(0 if custom_index % 2 == 0 else 8, 8 if custom_index % 2 == 0 else 0),
            pady=5,
        )
        options.columnconfigure(0, weight=1)
        options.columnconfigure(1, weight=1)

    def _palette_option(self, parent: tk.Widget, name: str, colors: dict[str, str]) -> tk.Frame:
        option = self._card(parent, padx=10, pady=8)
        callback = lambda _event=None, colors=colors: self.set_palette(colors)
        option.bind("<Button-1>", callback)
        tk.Label(option, text=name, bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 10, "bold"), cursor="hand2").pack(anchor="w")
        swatches = self._swatches(option, colors)
        swatches.pack(anchor="w", pady=(7, 0))
        option.configure(cursor="hand2")
        self._bind_click_recursive(option, callback)
        return option

    def _palette_custom_option(self, parent: tk.Widget) -> tk.Frame:
        option = self._card(parent, padx=10, pady=8)
        callback = lambda _event=None: self.open_custom_colors()
        option.bind("<Button-1>", callback)
        tk.Label(option, text="自定义", bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 10, "bold"), cursor="hand2").pack(anchor="w")
        tk.Label(option, text="选择要改的部位，再点色块", bg=self.colors["surface"], fg=self.colors["muted"], font=(FONT_FAMILY, 9), cursor="hand2").pack(anchor="w", pady=(6, 0))
        self._swatches(option, self.colors).pack(anchor="w", pady=(7, 0))
        option.configure(cursor="hand2")
        self._bind_click_recursive(option, callback)
        return option

    def _swatches(self, parent: tk.Widget, colors: dict[str, str]) -> tk.Frame:
        row = tk.Frame(parent, bg=self.colors["surface"])
        for key in ["bg", "surface", "accent", "text"]:
            block = tk.Frame(row, width=24, height=16, bg=colors[key], highlightbackground=self.colors["border"], highlightthickness=1, cursor="hand2")
            block.pack(side="left", padx=(0, 5))
            block.pack_propagate(False)
        return row

    def _bind_click_recursive(self, widget: tk.Widget, callback: Callable[[tk.Event | None], None]) -> None:
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", callback)
        for child in widget.winfo_children():
            self._bind_click_recursive(child, callback)

    def _custom_color_panel(self, parent: tk.Frame) -> None:
        panel = self._card(parent, padx=12, pady=12)
        panel.pack(fill="x", pady=(0, 14))
        top = tk.Frame(panel, bg=self.colors["surface"])
        top.pack(fill="x", pady=(0, 10))
        tk.Label(top, text="自定义颜色", bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 12, "bold")).pack(side="left")
        self._button(top, "收起", self.toggle_custom_colors, kind="ghost", small=True).pack(side="right")
        field_row = tk.Frame(panel, bg=self.colors["surface"])
        field_row.pack(fill="x")
        field_cols = 4 if self._layout_width() < 640 else 7
        for key, label in COLOR_FIELDS:
            index = next(i for i, field in enumerate(COLOR_FIELDS) if field[0] == key)
            self._choice(field_row, label, self.custom_field == key, lambda key=key: self.set_custom_field(key)).grid(
                row=index // field_cols,
                column=index % field_cols,
                sticky="ew",
                padx=(0, 6),
                pady=(0, 8),
            )
        for col in range(field_cols):
            field_row.columnconfigure(col, weight=1, uniform="color-fields")
        color_grid = tk.Frame(panel, bg=self.colors["surface"])
        color_grid.pack(fill="x")
        swatch_cols = 8 if self._layout_width() < 600 else 9
        for index, color in enumerate(CUSTOM_SWATCHES):
            block = tk.Frame(color_grid, width=34, height=26, bg=color, highlightbackground=self.colors["border"], highlightthickness=1, cursor="hand2")
            block.grid(row=index // swatch_cols, column=index % swatch_cols, padx=4, pady=4)
            block.bind("<Button-1>", lambda _event, color=color: self.apply_custom_color(color))

    def _refresh_palette_area(self) -> bool:
        if self.palette_area is None or not self.palette_area.winfo_exists():
            return False
        for child in self.palette_area.winfo_children():
            child.destroy()
        should_show = self.palette_open or self.custom_open
        if should_show:
            if not self.palette_area.winfo_manager():
                if self.palette_anchor is not None and self.palette_anchor.winfo_exists():
                    self.palette_area.pack(fill="x", before=self.palette_anchor)
                else:
                    self.palette_area.pack(fill="x")
            self.palette_area.pack_propagate(True)
        else:
            self.palette_area.pack_forget()
            return True
        if self.palette_open:
            self._palette_options(self.palette_area)
        if self.custom_open:
            self._custom_color_panel(self.palette_area)
        return True

    def _apply_colors_live(self, old_colors: dict[str, str]) -> None:
        self._configure_root_bg(self.colors["bg"] if self.expanded else self.colors["accent"])
        bg_map = {
            old_colors.get("bg"): self.colors["bg"],
            old_colors.get("surface"): self.colors["surface"],
            old_colors.get("surface_alt"): self.colors["surface_alt"],
            old_colors.get("accent"): self.colors["accent"],
            old_colors.get("accent_hover"): self.colors["accent_hover"],
            old_colors.get("border"): self.colors["border"],
        }
        fg_map = {
            old_colors.get("text"): self.colors["text"],
            old_colors.get("muted"): self.colors["muted"],
            old_colors.get("accent_text"): self.colors["accent_text"],
            old_colors.get("danger"): self.colors["danger"],
        }

        def mapped(value: str, mapping: dict[str | None, str]) -> str | None:
            return mapping.get(value)

        def recolor(widget: tk.Widget) -> None:
            for attr, mapping in [("_copyboard_bg", bg_map), ("_copyboard_active", bg_map)]:
                value = getattr(widget, attr, None)
                new_value = mapped(value, mapping) if isinstance(value, str) else None
                if new_value:
                    setattr(widget, attr, new_value)
            for option, mapping in [
                ("bg", bg_map),
                ("background", bg_map),
                ("fg", fg_map),
                ("foreground", fg_map),
                ("activebackground", bg_map),
                ("activeforeground", fg_map),
                ("insertbackground", fg_map),
                ("highlightbackground", bg_map),
                ("highlightcolor", bg_map),
            ]:
                try:
                    value = widget.cget(option)
                except tk.TclError:
                    continue
                new_value = mapped(value, mapping)
                if new_value:
                    try:
                        widget.configure(**{option: new_value})
                    except tk.TclError:
                        pass
            if isinstance(widget, tk.Canvas):
                for item_id in widget.find_all():
                    for option, mapping in [("fill", bg_map), ("outline", bg_map)]:
                        try:
                            value = widget.itemcget(item_id, option)
                        except tk.TclError:
                            continue
                        new_value = mapped(value, mapping)
                        if new_value:
                            widget.itemconfigure(item_id, **{option: new_value})
            for child in widget.winfo_children():
                recolor(child)

        recolor(self.root)
        if self.palette_label is not None and self.palette_label.winfo_exists():
            self.palette_label.configure(text=f"{self._current_palette_name()}  ▾")

    def _settings_section(self, parent: tk.Frame, text: str) -> tk.Label:
        label = tk.Label(parent, text=text, bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 14, "bold"))
        label.pack(anchor="w", pady=(4, 0))
        return label

    def _card(self, parent: tk.Widget, padx: int = 14, pady: int = 12) -> tk.Frame:
        return tk.Frame(parent, bg=self.colors["surface"], padx=padx, pady=pady, highlightbackground=self.colors["border"], highlightcolor=self.colors["border"], highlightthickness=1)

    def _button(self, parent: tk.Widget, text: str, command: Callable[[], None], kind: str = "normal", small: bool = False) -> tk.Label:
        bg, fg, active = self._button_colors(kind)
        button = tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            padx=10 if small else 14,
            pady=5 if small else 8,
            font=(FONT_FAMILY, 10 if small else 11, "bold" if kind == "primary" else "normal"),
            cursor="hand2",
            anchor="center",
        )
        button._copyboard_button = True  # type: ignore[attr-defined]
        button._copyboard_kind = kind  # type: ignore[attr-defined]
        button._copyboard_bg = bg  # type: ignore[attr-defined]
        button._copyboard_active = active  # type: ignore[attr-defined]

        def enter(_event: tk.Event) -> None:
            button.configure(bg=getattr(button, "_copyboard_active", active))

        def leave(_event: tk.Event) -> None:
            button.configure(bg=getattr(button, "_copyboard_bg", bg))

        def click(_event: tk.Event) -> str:
            command()
            return "break"

        button.bind("<Enter>", enter)
        button.bind("<Leave>", leave)
        button.bind("<Button-1>", click)
        return button

    def _button_colors(self, kind: str) -> tuple[str, str, str]:
        bg = self.colors["surface_alt"]
        fg = self.colors["text"]
        active = self.colors["border"]
        if kind == "primary":
            bg = self.colors["accent"]
            fg = self.colors["accent_text"]
            active = self.colors["accent_hover"]
        elif kind == "danger":
            fg = self.colors["danger"]
        return bg, fg, active

    def _style_button(self, button: tk.Label, kind: str) -> None:
        bg, fg, active = self._button_colors(kind)
        button._copyboard_kind = kind  # type: ignore[attr-defined]
        button._copyboard_bg = bg  # type: ignore[attr-defined]
        button._copyboard_active = active  # type: ignore[attr-defined]
        if button.winfo_exists():
            button.configure(bg=bg, fg=fg)

    def _choice(self, parent: tk.Widget, text: str, selected: bool, command: Callable[[], None]) -> tk.Label:
        return self._button(parent, text, command, kind="primary" if selected else "ghost")

    def _checkbox(self, parent: tk.Widget, text: str, variable: tk.BooleanVar) -> tk.Frame:
        box = tk.Frame(parent, bg=self.colors["surface"], cursor="hand2")
        mark = tk.Label(box, text="✓" if variable.get() else "", width=2, bg=self.colors["accent"] if variable.get() else self.colors["surface_alt"], fg=self.colors["accent_text"] if variable.get() else self.colors["text"], font=(FONT_FAMILY, 11, "bold"), cursor="hand2")
        mark.pack(side="left")
        label = tk.Label(box, text=text, bg=self.colors["surface"], fg=self.colors["text"], font=(FONT_FAMILY, 11), cursor="hand2")
        label.pack(side="left", padx=(8, 0))
        def toggle(_event=None) -> None:
            variable.set(not variable.get())
            mark.configure(text="✓" if variable.get() else "", bg=self.colors["accent"] if variable.get() else self.colors["surface_alt"], fg=self.colors["accent_text"] if variable.get() else self.colors["text"])
        box.bind("<Button-1>", toggle)
        mark.bind("<Button-1>", toggle)
        label.bind("<Button-1>", toggle)
        return box

    def _bind_drag(self, widget: tk.Widget) -> None:
        widget.bind("<ButtonPress-1>", self._start_drag, add="+")
        widget.bind("<B1-Motion>", self._drag_window, add="+")
        widget.bind("<ButtonRelease-1>", self._end_drag, add="+")

    def _resize_edges_at(self, event: tk.Event) -> str:
        if not self.expanded:
            return ""
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        edges = ""
        if event.x <= RESIZE_MARGIN:
            edges += "w"
        elif event.x >= width - RESIZE_MARGIN:
            edges += "e"
        if event.y <= RESIZE_MARGIN:
            edges += "n"
        elif event.y >= height - RESIZE_MARGIN:
            edges += "s"
        return edges

    def _cursor_for_edges(self, edges: str) -> str:
        if edges in {"nw", "se", "wn", "es"}:
            return "size_nw_se"
        if edges in {"ne", "sw", "en", "ws"}:
            return "size_ne_sw"
        if "e" in edges or "w" in edges:
            return "size_we"
        if "n" in edges or "s" in edges:
            return "size_ns"
        return ""

    def _update_resize_cursor(self, event: tk.Event) -> None:
        if self.dragging or self.resizing:
            return
        self.root.configure(cursor=self._cursor_for_edges(self._resize_edges_at(event)))

    def _start_resize(self, event: tk.Event) -> None:
        edges = self._resize_edges_at(event)
        if not edges:
            return
        self.resizing = True
        self.resize_edges = edges
        self.resize_start_x = event.x_root
        self.resize_start_y = event.y_root
        self.resize_start_width = self.root.winfo_width()
        self.resize_start_height = self.root.winfo_height()
        self.resize_start_root_x = self.root.winfo_rootx()
        self.resize_start_root_y = self.root.winfo_rooty()
        self.cancel_collapse()

    def _resize_window(self, event: tk.Event) -> str | None:
        if not self.resizing:
            return None
        dx = event.x_root - self.resize_start_x
        dy = event.y_root - self.resize_start_y
        raw_width = self.resize_start_width
        raw_height = self.resize_start_height
        x = self.resize_start_root_x
        y = self.resize_start_root_y
        if "e" in self.resize_edges:
            raw_width += dx
        if "w" in self.resize_edges:
            raw_width -= dx
        if "s" in self.resize_edges:
            raw_height += dy
        if "n" in self.resize_edges:
            raw_height -= dy
        width = max(MIN_PANEL_WIDTH, min(MAX_PANEL_WIDTH, raw_width))
        height = max(MIN_PANEL_HEIGHT, min(MAX_PANEL_HEIGHT, raw_height))
        if "w" in self.resize_edges:
            x = self.resize_start_root_x + (self.resize_start_width - width)
        if "n" in self.resize_edges:
            y = self.resize_start_root_y + (self.resize_start_height - height)
        self._queue_resize_geometry(f"{width}x{height}+{x}+{y}")
        return "break"

    def _queue_resize_geometry(self, geometry: str) -> None:
        self.pending_resize_geometry = geometry
        if self.resize_after_id is None:
            self.resize_after_id = self.root.after(16, self._flush_resize_geometry)

    def _flush_resize_geometry(self) -> None:
        self.resize_after_id = None
        if not self.pending_resize_geometry:
            return
        geometry = self.pending_resize_geometry
        self.pending_resize_geometry = None
        self._apply_geometry(geometry)

    def _end_resize(self, _event: tk.Event) -> None:
        if not self.resizing:
            return
        if self.resize_after_id is not None:
            self.root.after_cancel(self.resize_after_id)
            self.resize_after_id = None
        self._flush_resize_geometry()
        self.resizing = False
        self.settings["panel_width"] = self.root.winfo_width()
        self.settings["panel_height"] = self.root.winfo_height()
        self.store.update_settings(**self.settings)
        self.root.configure(cursor="")
        self._mark_all_dirty()
        self.refresh_panel()

    def _start_drag(self, event: tk.Event) -> None:
        if self.resizing or self._resize_edges_at(event):
            return
        self.dragging = True
        self.cancel_collapse()
        self.drag_offset_x = event.x_root - self.root.winfo_rootx()
        self.drag_offset_y = event.y_root - self.root.winfo_rooty()

    def _drag_window(self, event: tk.Event) -> None:
        if self.resizing or not self.dragging:
            return
        x = event.x_root - self.drag_offset_x
        y = event.y_root - self.drag_offset_y
        self.root.geometry(f"{self.root.winfo_width()}x{self.root.winfo_height()}+{x}+{y}")

    def _end_drag(self, _event: tk.Event) -> None:
        if self.resizing or not self.dragging:
            return
        self.dragging = False
        center_x = self.root.winfo_rootx() + self.root.winfo_width() // 2
        center_y = self.root.winfo_rooty() + self.root.winfo_height() // 2
        index, monitor = self._nearest_monitor(center_x, center_y)
        edge = "left" if center_x < monitor.left + monitor.width / 2 else "right"
        top = self.root.winfo_rooty()
        available = max(1, monitor.height - self.root.winfo_height())
        ratio = min(1.0, max(0.0, (top - monitor.top) / available))
        self.settings.update({"monitor_index": index, "edge": edge, "y_ratio": ratio, "placement_configured": True})
        self.store.update_settings(**self.settings)
        self.root.geometry(self._geometry(self.expanded))

    def _nearest_monitor(self, x: int, y: int) -> tuple[int, Monitor]:
        best_index = 0
        best_score = float("inf")
        for index, monitor in enumerate(self.monitors):
            clamped_x = min(max(x, monitor.left), monitor.right)
            clamped_y = min(max(y, monitor.top), monitor.bottom)
            score = (x - clamped_x) ** 2 + (y - clamped_y) ** 2
            if score < best_score:
                best_index = index
                best_score = score
        return best_index, self.monitors[best_index]

    def _preview_for(self, item: CopyItem) -> str:
        try:
            return readable_preview(self.store.get_secret(item.id))
        except DataProtectionError:
            return "无法读取内容"

    def save_composer(self) -> None:
        content = self.content_box.get("1.0", "end-1c").strip()
        title = self.title_box.get("1.0", "end-1c").strip()
        if not content:
            self._flash_status("先写内容，再保存。")
            return
        visible = bool(self.visible_var.get())
        if self.editing_item_id:
            self.store.update_item(self.editing_item_id, title, content, visible)
            self._flash_status("已更新。")
        else:
            self.store.add_item(title, content, visible)
            self._flash_status("已保存。")
        self.editing_item_id = None
        self.composer_open = False
        self._mark_page_dirty("main")
        self.refresh_panel()

    def cancel_edit(self) -> None:
        self.editing_item_id = None
        self.composer_open = False
        self._mark_page_dirty("main")
        self.refresh_panel()

    def start_edit(self, item_id: str) -> None:
        self.editing_item_id = item_id
        self.composer_open = True
        self.view = "main"
        self._mark_page_dirty("main")
        self.refresh_panel()

    def open_composer(self) -> None:
        self.editing_item_id = None
        self.composer_open = True
        self.view = "main"
        self._mark_page_dirty("main")
        self.refresh_panel()

    def _fill_editor_from_item(self) -> None:
        raw = next((item for item in self.store.data["items"] if item.get("id") == self.editing_item_id), None)
        if not raw:
            return
        self.title_box.insert("1.0", raw.get("title", ""))
        self.visible_var.set(bool(raw.get("visible", True)))
        try:
            self.content_box.delete("1.0", "end")
            self.content_box.insert("1.0", self.store.get_secret(raw["id"]))
        except DataProtectionError:
            self._flash_status("这条内容暂时无法解密。")

    def copy_item(self, item_id: str, title: str) -> None:
        try:
            text = self.store.get_secret(item_id)
        except (KeyError, DataProtectionError):
            self._flash_status("这条内容暂时无法复制。")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self._flash_status(f"已复制：{title}")

    def delete_item(self, item_id: str) -> None:
        self.store.delete_item(item_id)
        if self.editing_item_id == item_id:
            self.editing_item_id = None
        self._mark_page_dirty("main")
        self.refresh_panel()

    def toggle_item_visibility(self, item_id: str, currently_visible: bool) -> None:
        self.store.set_item_visible(item_id, not currently_visible)
        self._mark_page_dirty("main")
        self.refresh_panel()

    def toggle_pin(self) -> None:
        self.settings["pinned"] = not bool(self.settings.get("pinned"))
        self.store.update_settings(pinned=self.settings["pinned"])
        self.refresh_panel()

    def show_settings(self) -> None:
        self.view = "settings"
        if self.palette_open or self.custom_open:
            self._mark_page_dirty("settings")
        self.palette_open = False
        self.custom_open = False
        self.refresh_panel()

    def show_main(self) -> None:
        self.view = "main"
        self.refresh_panel()

    def set_theme(self, theme: str) -> None:
        old_colors = dict(self.colors)
        self.settings["theme"] = theme
        self.settings["theme_configured"] = True
        self.store.update_settings(**self.settings)
        self.colors = self._colors()
        self._apply_colors_live(old_colors)
        self._sync_theme_buttons()
        self._refresh_palette_area()
        self._mark_page_dirty("main")

    def set_palette(self, colors: dict[str, str]) -> None:
        old_colors = dict(self.colors)
        self.settings["theme"] = "custom"
        self.settings["theme_configured"] = True
        self.settings["custom_colors"] = dict(colors)
        self.palette_open = False
        self.store.update_settings(**self.settings)
        self.colors = self._colors()
        self._apply_colors_live(old_colors)
        self._sync_theme_buttons()
        self._refresh_palette_area()
        self._mark_page_dirty("main")

    def toggle_palette_options(self) -> None:
        self.palette_open = not self.palette_open
        self.custom_open = False
        if not self._refresh_palette_area():
            self._mark_page_dirty("settings")
            self.refresh_panel()

    def toggle_custom_colors(self) -> None:
        self.custom_open = not self.custom_open
        self.palette_open = False
        if not self._refresh_palette_area():
            self._mark_page_dirty("settings")
            self.refresh_panel()

    def open_custom_colors(self) -> None:
        old_colors = dict(self.colors)
        self.custom_open = True
        self.palette_open = False
        self.settings["theme"] = "custom"
        self.settings["theme_configured"] = True
        if not self.settings.get("custom_colors"):
            self.settings["custom_colors"] = dict(self.colors)
            self.store.update_settings(**self.settings)
        self.colors = self._colors()
        self._apply_colors_live(old_colors)
        self._sync_theme_buttons()
        self._refresh_palette_area()
        self._mark_page_dirty("main")

    def set_custom_field(self, key: str) -> None:
        self.custom_field = key
        if not self._refresh_palette_area():
            self._mark_page_dirty("settings")
            self.refresh_panel()

    def apply_custom_color(self, color: str) -> None:
        old_colors = dict(self.colors)
        custom = dict(THEMES["light"])
        custom.update(self.settings.get("custom_colors", {}))
        custom[self.custom_field] = color
        self.settings["theme"] = "custom"
        self.settings["theme_configured"] = True
        self.settings["custom_colors"] = custom
        self.store.update_settings(**self.settings)
        self.colors = self._colors()
        self._apply_colors_live(old_colors)
        self._sync_theme_buttons()
        self._refresh_palette_area()
        self._mark_page_dirty("main")

    def _current_palette_name(self) -> str:
        if self.settings.get("theme") != "custom":
            theme = self.settings.get("theme", "light")
            if theme == "light":
                return "浅色"
            if theme == "dark":
                return "深色"
            return "跟随系统"
        current = self.settings.get("custom_colors", {})
        for name, colors in PALETTES:
            if all(current.get(key) == value for key, value in colors.items()):
                return name
        return "自定义"

    def set_monitor(self, index: int) -> None:
        self.settings["monitor_index"] = index
        self.settings["placement_configured"] = True
        self.store.update_settings(**self.settings)
        self._mark_page_dirty("settings")
        self.refresh_panel()

    def set_edge(self, edge: str) -> None:
        self.settings["edge"] = edge
        self.settings["placement_configured"] = True
        self.store.update_settings(**self.settings)
        self._mark_page_dirty("settings")
        self.refresh_panel()

    def set_y_ratio(self, ratio: float) -> None:
        self.settings["y_ratio"] = ratio
        self.settings["placement_configured"] = True
        self.store.update_settings(**self.settings)
        self._mark_page_dirty("settings")
        self.refresh_panel()

    def _flash_status(self, text: str) -> None:
        if hasattr(self, "status_label") and self.status_label.winfo_exists():
            self.status_label.configure(text=text)

    def refresh_panel(self) -> None:
        self.colors = self._colors()
        if self.expanded:
            self._configure_root_bg(self.colors["bg"])
            self._apply_geometry(self._geometry(True))
            self._render_panel()
        else:
            self.render_collapsed()

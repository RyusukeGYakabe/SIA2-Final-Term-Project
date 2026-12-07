import tkinter as tk
from tkinter import ttk, messagebox
import database
import threading
import vlc
from api import search_internet_archive, get_direct_video_stream, search_jamendo_tracks
from games import catalog_games, GameStageController

class MediaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SIA 2 Media Dashboard - Video Hub")
        self.root.geometry("1000x650")

        # Initialize VLC instance and player
        self.vlc_instance = vlc.Instance(["--quiet"])
        self.media_player = self.vlc_instance.media_player_new()

        self.media_mode = "video"
        self.is_seeking = False
        self.seek_var = tk.DoubleVar(value = 0.0)
        self.volume_var = tk.DoubleVar(value = 80.0)
        self._is_muted = False
        self._last_volume = 80
        self.selected_index = None
        self._result_rows = []
        self.current_items = []

        database.init_db()
        self.current_user_id = None
        self.current_username = None

        self.setup_ui()
        self.media_player.audio_set_volume(int(self.volume_var.get()))
        self.game_controller = GameStageController(self.stage_container, self.colors)
        self.root.withdraw()
        self.root.after(500, self._update_seek_ui)
        self.root.after(100, lambda : self.open_account_window(require_login = True))

    def _setup_theme(self):
        self.colors = {
            "bg_main" : "#050505",
            "bg_surface" : "#141414",
            "bg_elevated" : "#222222",
            "fg_primary" : "#FFFFFF",
            "fg_muted" : "#A3A3A3",
            "accent_red" : "#E50914",
            "border" : "#262626"
        }

        self.root.configure(bg = self.colors["bg_main"])

        style = ttk.Style(self.root)

        if "clam" in style.theme_names():
            style.theme_use("clam")

        # Base frames & labels
        style.configure("App.TFrame", background = self.colors["bg_main"])
        style.configure("Surface.TFrame", background = self.colors["bg_surface"])

        style.configure(
            "Title.TLabel",
            background = self.colors["bg_main"],
            foreground = self.colors["fg_primary"],
            font = ("Segoe UI", 16, "bold")
        )

        style.configure(
            "Muted.TLabel",
            background = self.colors["bg_main"],
            foreground = self.colors["fg_muted"],
            font = ("Segoe UI", 9)
        )

        style.configure(
            "Body.TLabel",
            background = self.colors["bg_surface"],
            foreground = self.colors["fg_primary"],
            font = ("Segoe UI", 10)
        )

        style.configure(
            "SurfaceMuted.TLabel",
            background = self.colors["bg_surface"],
            foreground = self.colors["fg_muted"],
            font = ("Segoe UI", 9)
        )

        # Search entry & buttons
        style.configure(
            "Dark.TEntry",
            fieldbackground = self.colors["bg_elevated"],
            foreground = self.colors["fg_primary"],
            insertcolor = self.colors["fg_primary"],
            bordercolor = self.colors["border"],
            lightcolor = self.colors["border"],
            darkcolor = self.colors["border"],
            padding = 6
        )

        style.configure(
            "Accent.TButton",
            background = self.colors["fg_primary"],
            foreground = self.colors["bg_main"],
            borderwidth = 0,
            padding = (14, 6),
            font = ("Segoe UI", 9, "bold")
        )

        style.map("Accent.TButton", background = [("active", "#E6E6E6")])

        style.configure(
            "Ghost.TButton",
            background = self.colors["bg_elevated"],
            foreground = self.colors["fg_primary"],
            borderwidth = 0,
            padding = (12, 6),
            font = ("Segoe UI", 9)
        )

        style.map("Ghost.TButton", background = [("active", "#2E2E2E")])

        # Seek slider (clam theme)
        style.configure(
            "Horizontal.TScale",
            background = self.colors["bg_surface"],
            troughcolor = self.colors["bg_elevated"],
            bordercolor = self.colors["border"],
            lightcolor = self.colors["accent_red"],
            darkcolor = self.colors["accent_red"],
            sliderlength = 16
        )

        style.map(
            "Horizontal.TScale",
            background = [("active", self.colors["fg_primary"])],
            troughcolor = [("active", self.colors["bg_elevated"])]
        )

        style.configure(
            "Vertical.TScrollbar",
            background = self.colors["bg_elevated"],
            troughcolor = self.colors["bg_surface"],
            bordercolor = self.colors["border"],
            arrowcolor = self.colors["fg_muted"],
            relief = "flat"
        )

        style.map("Vertical.TScrollbar", background = [("active", "#2E2E2E")])

        style.configure(
            "Icon.TButton",
            background = self.colors["bg_elevated"],
            foreground = self.colors["fg_primary"],
            borderwidth = 0,
            padding = (4, 4),
            font = ("Segoe UI", 10, "bold")
        )

        style.map("Icon.TButton", background = [("active", "#2E2E2E")])

        style.configure(
            "IconAccent.TButton",
            background = self.colors["fg_primary"],
            foreground = self.colors["bg_main"],
            borderwidth = 0,
            padding = (4, 4),
            font = ("Segoe UI", 10, "bold")
        )

        style.map("IconAccent.TButton", background = [("active", "#E6E6E6")])

        style.configure(
            "Fav.TButton",
            background = self.colors["bg_elevated"],
            foreground = self.colors["fg_primary"],
            borderwidth = 0,
            padding = (4, 3),
            font = ("Segoe UI", 12, "bold")
        )

        style.map("Fav.TButton", background = [("active", "#2E2E2E")])

        style.configure(
            "FavActive.TButton",
            background = self.colors["bg_elevated"],
            foreground = self.colors["accent_red"],
            borderwidth = 0,
            padding = (4, 3),
            font = ("Segoe UI", 12, "bold")
        )

        style.map("FavActive.TButton", background = [("active", "#2E2E2E")])

        style.configure(
            "ModeIcon.TButton",
            background = self.colors["bg_elevated"],
            foreground = self.colors["fg_primary"],
            borderwidth = 0,
            padding = (4, 3),
            font = ("Segoe UI", 11)
        )

        style.map("ModeIcon.TButton", background = [("active", "#2E2E2E")])

        style.configure(
            "ModeIconActive.TButton",
            background = self.colors["fg_primary"],
            foreground = self.colors["bg_main"],
            borderwidth = 0,
            padding = (4, 3),
            font = ("Segoe UI", 11)
        )

        style.map("ModeIconActive.TButton", background = [("active", "#E6E6E6")])

    def setup_ui(self):
        self._setup_theme()

        # Top Header & Search Bar
        top_bar = ttk.Frame(self.root, style = "App.TFrame")
        top_bar.pack(fill = "x", padx = 16, pady = (14, 8))

        brand_box = ttk.Frame(
            top_bar,
            style = "App.TFrame",
            width = 155,
            height = 58
        )
        brand_box.pack(side = "left")
        brand_box.pack_propagate(False)

        mode_box = ttk.Frame(top_bar, style = "App.TFrame")
        mode_box.pack(side = "left", padx = (28, 0))

        self.video_mode_btn = self._create_rounded_button(
            mode_box,
            text = "🎥",
            command = lambda : self.switch_media_mode("video"),
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_main"],
            font_spec = ("Segoe UI", 11)
        )
        self.video_mode_btn.pack(side = "left", padx = (0, 6))

        self.music_mode_btn = self._create_rounded_button(
            mode_box,
            text = "🎧",
            command = lambda : self.switch_media_mode("music"),
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_main"],
            font_spec = ("Segoe UI", 11)
        )
        self.music_mode_btn.pack(side = "left")

        self.games_mode_btn = self._create_rounded_button(
            mode_box,
            text = "🎮",
            command = lambda : self.switch_media_mode("games"),
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_main"],
            font_spec = ("Segoe UI", 11)
        )
        self.games_mode_btn.pack(side = "left", padx = (6, 0))

        ttk.Label(brand_box, text = "EchoGray", style = "Title.TLabel").pack(anchor = "w")

        self.hub_subtitle_label = ttk.Label(brand_box, text = "SIA 2 Video Hub", style = "Muted.TLabel")
        self.hub_subtitle_label.pack(anchor = "w")

        self.account_btn = self._create_rounded_button(
            top_bar,
            text = "Account",
            command = self.open_account_window,
            width = 145,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_main"],
            font_spec = ("Segoe UI", 9)
        )
        self.account_btn.pack(side = "right", padx = (8, 0))

        search_box = ttk.Frame(top_bar, style = "App.TFrame")
        search_box.pack(side = "left", padx = (13, 0))

        search_wrap, self.search_entry = self._create_rounded_entry(
            search_box,
            width = 240,
            height = 30,
            radius = 5,
            fill_color = self.colors["bg_elevated"],
            border_color = self.colors["border"],
            bg_color = self.colors["bg_main"],
            fg_color = self.colors["fg_primary"],
            font_spec = ("Segoe UI", 10)
        )
        search_wrap.pack(side = "left", padx = (0, 6))
        self.search_entry.insert(0, "silent film")
        self.search_entry.bind("<Return>", lambda _e : self.perform_search())

        search_btn = self._create_rounded_button(
            search_box,
            text = "🔎",
            command = self.perform_search,
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_main"],
            font_spec = ("Segoe UI", 11)
        )
        search_btn.pack(side = "left")

        # Main Content Split (Left: Results List, Right: Media Stage)
        content_frame = ttk.Frame(self.root, style = "App.TFrame")
        content_frame.pack(fill = "both", expand = True, padx = 16, pady = (4, 14))

        # Left Side: Results Listbox
        list_panel = ttk.Frame(content_frame, style = "Surface.TFrame", padding = 10)
        list_panel.pack(side = "left", fill = "y", padx = (0, 12))

        self.results_header_label = ttk.Label(list_panel, text = "Video Results", style = "Body.TLabel")
        self.results_header_label.pack(anchor = "w", pady = (0, 8))

        listbox_wrap = ttk.Frame(list_panel, style = "Surface.TFrame")
        listbox_wrap.pack(fill = "both", expand = True)

        list_scroll = ttk.Scrollbar(listbox_wrap, orient = "vertical", style = "Vertical.TScrollbar")
        list_scroll.pack(side = "right", fill = "y")

        self.results_canvas = tk.Canvas(
            listbox_wrap,
            width = 260,
            bg = self.colors["bg_surface"],
            highlightthickness = 1,
            highlightbackground = self.colors["border"],
            bd = 0,
            yscrollcommand = list_scroll.set
        )
        self.results_canvas.pack(side = "left", fill = "both", expand = True)
        list_scroll.config(command = self.results_canvas.yview)

        self.results_inner = ttk.Frame(self.results_canvas, style = "Surface.TFrame")
        self._results_window_id = self.results_canvas.create_window((0, 0), window = self.results_inner, anchor = "nw")

        self.results_inner.bind("<Configure>", self._on_results_configure)
        self.results_canvas.bind("<Configure>", self._on_results_canvas_configure)
        self.results_canvas.bind("<MouseWheel>", self._on_results_mousewheel)

        self.current_items = []

        # Right Side: VLC Video Player & Stage Frame
        player_panel = ttk.Frame(content_frame, style = "Surface.TFrame", padding = 10)
        player_panel.pack(side = "right", fill = "both", expand = True)

        self.now_playing_label = ttk.Label(player_panel, text = "Now Playing", style = "Body.TLabel")

        self.stage_container = ttk.Frame(player_panel, style = "App.TFrame")
        self.stage_container.pack(fill = "both", expand = True)

        self.video_canvas = tk.Canvas(
            self.stage_container,
            bg = self.colors["bg_main"],
            highlightthickness = 0,
            bd = 0
        )
        self.video_canvas.pack(fill = "both", expand = True)

        self.music_card = tk.Frame(
            self.stage_container,
            bg = self.colors["bg_surface"],
            highlightthickness = 1,
            highlightbackground = self.colors["border"]
        )

        music_inner = tk.Frame(
            self.music_card,
            bg = self.colors["bg_surface"],
            padx = 24,
            pady = 28
        )
        music_inner.pack(fill = "x", anchor = "n")

        tk.Label(
            music_inner,
            text = "MUSIC STREAM",
            bg = self.colors["bg_surface"],
            fg = self.colors["accent_red"],
            font = ("Segoe UI", 9, "bold")
        ).pack(anchor = "w", pady = (0, 8))

        self.music_title_label = tk.Label(
            music_inner,
            text = "Select a track from the left to play",
            bg = self.colors["bg_surface"],
            fg = self.colors["fg_primary"],
            font = ("Segoe UI", 16, "bold"),
            wraplength = 480,
            justify = "left",
            anchor = "w"
        )
        self.music_title_label.pack(fill = "x", pady = (0, 6))

        self.music_artist_label = tk.Label(
            music_inner,
            text = "Jamendo Audio Hub",
            bg = self.colors["bg_surface"],
            fg = self.colors["fg_muted"],
            font = ("Segoe UI", 11),
            wraplength = 480,
            justify = "left",
            anchor = "w"
        )
        self.music_artist_label.pack(fill = "x", pady = (0, 4))

        self.music_album_label = tk.Label(
            music_inner,
            text = "",
            bg = self.colors["bg_surface"],
            fg = self.colors["fg_muted"],
            font = ("Segoe UI", 9),
            wraplength = 480,
            justify = "left",
            anchor = "w"
        )
        self.music_album_label.pack()

        # Seek Bar Row
        self.seek_row = ttk.Frame(player_panel, style = "Surface.TFrame")
        self.seek_row.pack(fill = "x", padx = 4, pady = (10, 4))

        self.seek_canvas = tk.Canvas(
            self.seek_row,
            height = 22,
            bg = self.colors["bg_surface"],
            highlightthickness = 0,
            bd = 0,
            cursor = "hand2"
        )
        self.seek_canvas.pack(side = "left", fill = "x", expand = True, padx = (0, 10))

        self.time_label = ttk.Label(self.seek_row, text = "00:00 / 00:00", style = "Body.TLabel")
        self.time_label.pack(side = "right")

        self.seek_var.trace_add("write", lambda *_args : self._draw_seek_bar())
        self.seek_canvas.bind("<Configure>", lambda _e : self._draw_seek_bar())
        self.seek_canvas.bind("<ButtonPress-1>", self._on_seek_press)
        self.seek_canvas.bind("<B1-Motion>", self._on_seek_drag)
        self.seek_canvas.bind("<ButtonRelease-1>", self._on_seek_release)

        # Bottom Control Bar (Play, Pause, Stop, Favorite)
        self.control_frame = ttk.Frame(player_panel, style = "Surface.TFrame")
        self.control_frame.pack(fill = "x", pady = (6, 0))

        play_btn = self._create_rounded_button(
            self.control_frame,
            text = "▶",
            command = self.play_video,
            width = 34,
            height = 30,
            radius = 5,
            fill_color = self.colors["fg_primary"],
            hover_color = "#E6E6E6",
            fg_color = self.colors["bg_main"],
            bg_color = self.colors["bg_surface"],
            font_spec = ("Segoe UI", 10, "bold")
        )
        play_btn.pack(side = "left", padx = (0, 6))

        pause_btn = self._create_rounded_button(
            self.control_frame,
            text = "||",
            command = self.pause_video,
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_surface"],
            font_spec = ("Segoe UI", 10, "bold")
        )
        pause_btn.pack(side = "left", padx = (0, 6))

        stop_btn = self._create_rounded_button(
            self.control_frame,
            text = "■",
            command = self.stop_video,
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_surface"],
            font_spec = ("Segoe UI", 10, "bold")
        )
        stop_btn.pack(side = "left")

        self.favorite_btn = self._create_rounded_button(
            self.control_frame,
            text = "♡",
            command = self.toggle_favorite,
            width = 34,
            height = 30,
            radius = 5,
            active_fill = self.colors["bg_elevated"],
            active_hover = "#2E2E2E",
            active_fg = self.colors["accent_red"],
            bg_color = self.colors["bg_surface"],
            font_spec = ("Segoe UI", 13, "bold")
        )
        self.favorite_btn.pack(side = "left", padx = (6, 0))

        self.video_mode_btn.set_active(True)

        vol_box = ttk.Frame(self.control_frame, style = "Surface.TFrame")
        vol_box.pack(side = "right")

        self.mute_btn = self._create_rounded_button(
            vol_box,
            text = "🔊",
            command = self.toggle_mute,
            width = 34,
            height = 30,
            radius = 5,
            bg_color = self.colors["bg_surface"],
            font_spec = ("Segoe UI", 10)
        )
        self.mute_btn.pack(side = "left", padx = (0, 8))

        self.volume_canvas = tk.Canvas(
            vol_box,
            width = 110,
            height = 22,
            bg = self.colors["bg_surface"],
            highlightthickness = 0,
            bd = 0,
            cursor = "hand2"
        )
        self.volume_canvas.pack(side = "left", padx = (0, 8))

        self.volume_label = ttk.Label(
            vol_box,
            text = "80%",
            style = "Body.TLabel",
            width = 4,
            anchor = "e"
        )
        self.volume_label.pack(side = "left")

        self.volume_canvas.bind("<Configure>", lambda _e : self._draw_volume_bar())
        self.volume_canvas.bind("<ButtonPress-1>", self._on_volume_press)
        self.volume_canvas.bind("<B1-Motion>", self._on_volume_drag)

    def _on_results_configure(self, _event):
        self.results_canvas.configure(scrollregion = self.results_canvas.bbox("all"))

    def _on_results_canvas_configure(self, event):
        inner_width = max(event.width - 2, 120)
        self.results_canvas.itemconfigure(self._results_window_id, width = inner_width)
        wrap_px = max(inner_width - 16, 100)

        for row_widget in self._result_rows:
            if "wraplength" in row_widget.keys():
                row_widget.configure(wraplength = wrap_px)

    def _on_results_mousewheel(self, event):
        if self.results_canvas.bbox("all"):
            self.results_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _highlight_result(self, index):
        self.selected_index = index

        for idx, widget in enumerate(self._result_rows):
            is_selected = idx == index

            if isinstance(widget, tk.Frame):
                bg = self.colors["accent_red"] if is_selected else self.colors["bg_surface"]
                widget.configure(bg = bg)
                for child_idx, child in enumerate(widget.winfo_children()):
                    if isinstance(child, tk.Label):
                        child_fg = (
                            self.colors["fg_primary"]
                            if (is_selected or child_idx == 0)
                            else self.colors["fg_muted"]
                        )
                        child.configure(bg = bg, fg = child_fg)
            else:
                bg = self.colors["bg_elevated"] if is_selected else self.colors["bg_surface"]
                widget.configure(bg = bg, fg = self.colors["fg_primary"])

        self._refresh_favorite_button()

    def _render_results(self):
        for widget in self.results_inner.winfo_children():
            widget.destroy()
        self._result_rows.clear()
        self.selected_index = None

        canvas_w = self.results_canvas.winfo_width()
        wrap_px = max((canvas_w - 18) if canvas_w > 1 else 240, 100)

        for idx, item in enumerate(self.current_items):
            lbl = tk.Label(
                self.results_inner,
                text = item["title"],
                bg = self.colors["bg_surface"],
                fg = self.colors["fg_primary"],
                font = ("Segoe UI", 10),
                justify = "left",
                anchor = "w",
                padx = 8,
                pady = 7,
                wraplength = wrap_px,
                cursor = "hand2"
            )

            lbl.pack(fill = "x", padx = 2, pady = (0, 2))
            lbl.bind("<Button-1>", lambda _e, i = idx : self._on_row_click(i))
            lbl.bind("<Enter>", lambda _e, i = idx, w = lbl : w.configure(bg = self.colors["bg_elevated"]) if i != self.selected_index else None)
            lbl.bind("<Leave>", lambda _e, i = idx, w = lbl : w.configure(bg = self.colors["bg_surface"]) if i != self.selected_index else None)
            lbl.bind("<MouseWheel>", self._on_results_mousewheel)
            self._result_rows.append(lbl)

        self.results_canvas.yview_moveto(0.0)
        self.results_canvas.configure(scrollregion = self.results_canvas.bbox("all"))
        self._refresh_favorite_button()

    def _on_row_click(self, index):
        self._highlight_result(index)
        self.on_media_select()

    def perform_search(self):
        query = self.search_entry.get().strip()

        if not query:
            return

        if self.media_mode == "video":
            self.current_items = search_internet_archive(query, rows = 10)
        else:
            self.current_items = search_jamendo_tracks(query, limit = 10)

        self._render_results()

    def on_media_select(self, event = None):
        if self.selected_index is None or not (0 <= self.selected_index < len(self.current_items)):
            return

        selected_item = self.current_items[self.selected_index]
        print(f"Loading stream for: {selected_item['title']}...")

        is_music = selected_item.get("media_type") == "music" or self.media_mode == "music"

        if is_music:
            self._set_music_card_info(
                selected_item.get("track_name", selected_item.get("title", "Untitled Track")),
                selected_item.get("artist", "Unknown Artist"),
                selected_item.get("album", "")
            )
            self._set_now_playing(True)
        else:
            self._set_now_playing(True, selected_item.get("title", "Untitled Video"))

        threading.Thread(
            target = self._load_and_play_stream,
            args = (selected_item,),
            daemon = True
        ).start()

    def _load_and_play_stream(self, item):
        is_music = item.get("media_type") == "music" or self.media_mode == "music"

        if is_music:
            stream_url = item.get("stream_url")
        else:
            stream_url = get_direct_video_stream(item.get("video_id"))

        if not stream_url:
            print("Error: Could not locate a playable stream URL for this item.")
            return

        media = self.vlc_instance.media_new(stream_url)
        media.add_option(":network-caching=3000")
        self.media_player.set_media(media)

        if not is_music:
            self.root.update_idletasks()
            self.media_player.set_hwnd(self.video_canvas.winfo_id())

        self.play_video()

    def _format_ms(self, ms : int) -> str:
        if not ms or ms < 0:
            return "00:00"
        total_seconds = ms // 1000
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def play_video(self):
        if self.media_player.get_media() is None:
            if self.selected_index is not None and 0 <= self.selected_index < len(self.current_items):
                self.on_media_select()
            return

        self.media_player.play()

        if self.selected_index is not None and 0 <= self.selected_index < len(self.current_items):
            selected_item = self.current_items[self.selected_index]
            is_music = selected_item.get("media_type") == "music" or self.media_mode == "music"
            if is_music:
                self._set_now_playing(True)
            else:
                self._set_now_playing(True, selected_item.get("title", "Untitled Video"))

    def pause_video(self):
        self.media_player.pause()

    def stop_video(self):
        self.media_player.stop()
        self.seek_var.set(0.0)
        self.time_label.config(text = "00:00 / 00:00")
        self._set_now_playing(False)

    def _pct_from_x(self, x : float) -> float:
        w = max(self.seek_canvas.winfo_width(), 1)
        pad = 8
        usable_w = max(w - pad * 2, 1)
        clamped_x = max(pad, min(w - pad, x))
        return ((clamped_x - pad) / usable_w) * 100.0

    def _draw_seek_bar(self):
        if not hasattr(self, "seek_canvas"):
            return

        w = self.seek_canvas.winfo_width()
        h = self.seek_canvas.winfo_height()
        if w <= 1 or h <= 1:
            return

        pad = 8
        track_y = h / 2.0
        usable_w = max(w - pad * 2, 1)
        pct = max(0.0, min(100.0, float(self.seek_var.get())))
        knob_x = pad + (pct / 100.0) * usable_w
        radius = 6

        self.seek_canvas.delete("all")

        # Background Track
        self.seek_canvas.create_line(
            pad,
            track_y,
            w - pad,
            track_y,
            fill = self.colors["bg_elevated"],
            width = 4,
            capstyle = "round"
        )

        # Active Progress Fill
        if knob_x > pad:
            self.seek_canvas.create_line(
                pad,
                track_y,
                knob_x,
                track_y,
                fill = self.colors["accent_red"],
                width = 4,
                capstyle = "round"
            )

        # Playhead Dot
        self.seek_canvas.create_oval(
            knob_x - radius,
            track_y - radius,
            knob_x + radius,
            track_y + radius,
            fill = self.colors["fg_primary"],
            outline = self.colors["accent_red"],
            width = 2
        )

    def _on_seek_press(self, event):
        self.is_seeking = True
        self.seek_var.set(self._pct_from_x(event.x))
        self._on_seek_drag(event)

    def _on_seek_drag(self, event):
        pct = self._pct_from_x(event.x)
        self.seek_var.set(pct)
        length_ms = self.media_player.get_length()
        if length_ms > 0:
            preview_ms = int((pct / 100.0) * length_ms)
            total_str = self._format_ms(length_ms)
            self.time_label.config(text = f"{self._format_ms(preview_ms)} / {total_str}")

    def _on_seek_release(self, event):
        pct = self._pct_from_x(event.x)
        self.seek_var.set(pct)
        length_ms = self.media_player.get_length()
        if length_ms > 0:
            self.media_player.set_position(pct / 100.0)
        self.is_seeking = False

    def _update_seek_ui(self):
        if not self.is_seeking and self.media_player is not None:
            length_ms = self.media_player.get_length()
            current_ms = self.media_player.get_time()
            pos = self.media_player.get_position()

            if length_ms > 0 and current_ms >= 0 and pos >= 0:
                self.seek_var.set(pos * 100.0)
                self.time_label.config(text = f"{self._format_ms(current_ms)} / {self._format_ms(length_ms)}")
            elif length_ms <= 0:
                self.seek_var.set(0.0)
                self.time_label.config(text = "00:00 / 00:00")

        self.root.after(500, self._update_seek_ui)

    def switch_media_mode(self, mode : str):
        self.stop_video()
        if hasattr(self, "game_controller"):
            self.game_controller.hide()

        self.media_mode = mode
        self.video_mode_btn.set_active(mode == "video")
        self.music_mode_btn.set_active(mode == "music")
        self.games_mode_btn.set_active(mode == "games")

        if mode == "video":
            self.hub_subtitle_label.config(text = "SIA 2 Video Hub")
            self.results_header_label.config(text = "Video Results")
            self.music_card.pack_forget()
            self.video_canvas.pack(fill = "both", expand = True)
            if not self.seek_row.winfo_manager():
                self.seek_row.pack(fill = "x", padx = 4, pady = (10, 4))
            if not self.control_frame.winfo_manager():
                self.control_frame.pack(fill = "x", pady = (6, 0))
            self.perform_search()

        elif mode == "music":
            self.hub_subtitle_label.config(text = "Jamendo Audio Hub")
            self.results_header_label.config(text = "Music Results")
            self.video_canvas.pack_forget()
            self.music_card.pack(fill = "both", expand = True)
            if not self.seek_row.winfo_manager():
                self.seek_row.pack(fill = "x", padx = 4, pady = (10, 4))
            if not self.control_frame.winfo_manager():
                self.control_frame.pack(fill = "x", pady = (6, 0))
            self.perform_search()

        elif mode == "games":
            self.hub_subtitle_label.config(text = "EchoGray Arcade Hub")
            self.results_header_label.config(text = "Available Games")
            self.video_canvas.pack_forget()
            self.music_card.pack_forget()
            self.seek_row.pack_forget()
            self.control_frame.pack_forget()

            self.current_items = [dict(g) for g in catalog_games]
            self.selected_index = 0 if self.current_items else None
            self._render_game_results()

            if self.current_items:
                self.game_controller.load_game(self.current_items[0])

        self._refresh_favorite_button()

    def _set_now_playing(self, active : bool, title : str = ""):
        if not active:
            self.now_playing_label.pack_forget()
            self.now_playing_label.config(text = "Now Playing")
            return

        if self.media_mode == "video" and title:
            self.now_playing_label.config(text = f"Now Playing — {title}")
        else:
            self.now_playing_label.config(text = "Now Playing")

        if not self.now_playing_label.winfo_manager():
            self.now_playing_label.pack(anchor = "w", pady = (0, 8), before = self.stage_container)

    def _set_music_card_info(self, title, artist, album = ""):
        self.music_title_label.config(text = title)
        self.music_artist_label.config(text = artist)
        self.music_album_label.config(text = f"Album: {album}" if album else "")

    def _refresh_account_button(self):
        if hasattr(self, "account_btn"):
            if getattr(self, "current_username", None):
                self.account_btn.set_text(f"Account ({self.current_username})")
            else:
                self.account_btn.set_text("Account")

    def open_account_window(self, require_login : bool = False):
        win = tk.Toplevel(self.root)
        win.title("EchoGray — Account")
        win.geometry("440x480")
        win.configure(bg = self.colors["bg_main"])
        win.grab_set()

        if not require_login:
            win.transient(self.root)

        def on_close():
            if self.current_user_id is None and not self.root.winfo_viewable():
                self.root.destroy()
            else:
                win.destroy()

        win.protocol("WM_DELETE_WINDOW", on_close)

        outer = tk.Frame(
            win,
            bg = self.colors["bg_surface"],
            highlightthickness = 1,
            highlightbackground = self.colors["border"],
            padx = 20,
            pady = 18
        )
        outer.pack(
            fill = "both",
            expand = True,
            padx = 16,
            pady = 16
        )

        def refresh_view(initial_status : str = ""):
            for widget in outer.winfo_children():
                widget.destroy()

            status_var = tk.StringVar(value = initial_status)

            if self.current_user_id is not None:
                # Logged-In View & Saved Favorites
                tk.Label(
                    outer,
                    text = "SIGNED IN",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["accent_red"],
                    font = ("Segoe UI", 9, "bold")
                ).pack(anchor = "w")

                tk.Label(
                    outer,
                    text = self.current_username,
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_primary"],
                    font = ("Segoe UI", 16, "bold")
                ).pack(anchor = "w", pady = (2, 10))

                def handle_logout():
                    self.stop_video()
                    self.current_user_id = None
                    self.current_username = None
                    self._refresh_account_button()
                    self._refresh_favorite_button()
                    self.root.withdraw()
                    refresh_view("Logged out.")
                    win.deiconify()
                    win.lift()
                    win.focus_force()

                logout_btn = self._create_rounded_button(
                    outer,
                    text = "Log Out",
                    command = handle_logout,
                    width = 100,
                    height = 32,
                    radius = 5,
                    bg_color = self.colors["bg_surface"],
                    font_spec = ("Segoe UI", 9)
                )
                logout_btn.pack(anchor = "w", pady = (0, 14))

                tk.Label(
                    outer,
                    text = "Saved Favorites",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_primary"],
                    font = ("Segoe UI", 11, "bold")
                ).pack(anchor = "w", pady = (0, 6))

                fav_listbox = tk.Listbox(
                    outer,
                    bg = self.colors["bg_main"],
                    fg = self.colors["fg_primary"],
                    selectbackground = self.colors["accent_red"],
                    highlightthickness = 1,
                    highlightbackground = self.colors["border"],
                    bd = 0,
                    height = 8
                )
                fav_listbox.pack(fill = "both", expand = True, pady = (0, 8))

                favs = database.get_favorites(self.current_user_id)
                for fav in favs:
                    label = fav.get("title") or fav.get("video_id") or "Untitled"
                    if fav.get("channel"):
                        label += f" — {fav['channel']}"
                    fav_listbox.insert(tk.END, label)

                def launch_selected_fav(_event = None):
                    sel = fav_listbox.curselection()
                    if not sel:
                        return
                    target = favs[sel[0]]
                    self.play_favorite_item(target, modal_win = win)

                fav_listbox.bind("<Double-Button-1>", launch_selected_fav)
                fav_listbox.bind("<Return>", launch_selected_fav)

                def remove_selected_fav():
                    sel = fav_listbox.curselection()
                    if not sel:
                        return
                    target = favs[sel[0]]
                    if database.remove_favorite(self.current_user_id, target["video_id"]):
                        self._refresh_favorite_button()
                        refresh_view("Removed from favorites.")

                remove_fav_btn = self._create_rounded_button(
                    outer,
                    text = "Remove Selected Favorite",
                    command = remove_selected_fav,
                    width = 190,
                    height = 32,
                    radius = 5,
                    bg_color = self.colors["bg_surface"],
                    font_spec = ("Segoe UI", 9)
                )
                remove_fav_btn.pack(anchor = "w")

            else:
                # Login & Sign Up Form
                mode_var = tk.StringVar(value = "login")

                tk.Label(
                    outer,
                    text = "ACCOUNT ACCESS",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["accent_red"],
                    font = ("Segoe UI", 9, "bold")
                ).pack(anchor = "w")

                heading_lbl = tk.Label(
                    outer,
                    text = "Log In",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_primary"],
                    font = ("Segoe UI", 16, "bold")
                )
                heading_lbl.pack(anchor = "w", pady = (2, 12))

                tk.Label(
                    outer,
                    text = "Username",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_muted"],
                    font = ("Segoe UI", 10)
                ).pack(anchor = "w")

                user_wrap, user_entry = self._create_rounded_entry(
                    outer,
                    width = 366,
                    height = 34,
                    radius = 5,
                    fill_color = self.colors["bg_elevated"],
                    border_color = self.colors["border"],
                    bg_color = self.colors["bg_surface"],
                    fg_color = self.colors["fg_primary"],
                    font_spec = ("Segoe UI", 10)
                )
                user_wrap.pack(anchor = "w", pady = (4, 10))
                user_entry.focus_set()

                tk.Label(
                    outer,
                    text = "Password",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_muted"],
                    font = ("Segoe UI", 10)
                ).pack(anchor = "w")

                pass_wrap, pass_entry = self._create_rounded_entry(
                    outer,
                    width = 366,
                    height = 34,
                    radius = 5,
                    fill_color = self.colors["bg_elevated"],
                    border_color = self.colors["border"],
                    bg_color = self.colors["bg_surface"],
                    fg_color = self.colors["fg_primary"],
                    font_spec = ("Segoe UI", 10)
                )
                pass_entry.config(show = "*")
                pass_wrap.pack(anchor = "w", pady = (4, 14))

                msg_lbl = tk.Label(
                    outer,
                    textvariable = status_var,
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_muted"],
                    font = ("Segoe UI", 9),
                    wraplength = 360,
                    justify = "left"
                )
                msg_lbl.pack(anchor = "w", pady = (0, 10))

                def submit_auth():
                    username = user_entry.get().strip()
                    password = pass_entry.get()
                    if mode_var.get() == "login":
                        ok, msg, uid = database.login(username, password)
                        status_var.set(msg)
                        if ok:
                            self.current_user_id = uid
                            self.current_username = username
                            self._refresh_account_button()
                            self._refresh_favorite_button()
                            self.root.deiconify()
                            win.destroy()
                    else:
                        ok, msg = database.signup(username, password)
                        status_var.set(msg)
                        if ok:
                            mode_var.set("login")
                            heading_lbl.config(text = "Log In")
                            submit_btn.set_text("Log In")
                            switch_btn.set_text("Create Account")
                            pass_entry.delete(0, tk.END)

                btn_row = tk.Frame(outer, bg = self.colors["bg_surface"])
                btn_row.pack(fill = "x")

                submit_btn = self._create_rounded_button(
                    btn_row,
                    text = "Log In",
                    command = submit_auth,
                    width = 110,
                    height = 34,
                    radius = 5,
                    fill_color = self.colors["fg_primary"],
                    hover_color = "#E6E6E6",
                    fg_color = self.colors["bg_main"],
                    bg_color = self.colors["bg_surface"],
                    font_spec = ("Segoe UI", 10, "bold")
                )
                submit_btn.pack(side = "left", padx = (0, 10))

                def toggle_mode():
                    status_var.set("")
                    if mode_var.get() == "login":
                        mode_var.set("signup")
                        heading_lbl.config(text = "Create Account")
                        submit_btn.set_text("Sign Up")
                        switch_btn.set_text("Back to Log In")
                    else:
                        mode_var.set("login")
                        heading_lbl.config(text = "Log In")
                        submit_btn.set_text("Log In")
                        switch_btn.set_text("Create Account")

                switch_btn = self._create_rounded_button(
                    btn_row,
                    text = "Create Account",
                    command = toggle_mode,
                    width = 145,
                    height = 34,
                    radius = 5,
                    bg_color = self.colors["bg_surface"],
                    font_spec = ("Segoe UI", 10)
                )
                switch_btn.pack(side = "left")

                pass_entry.bind("<Return>", lambda _e : submit_auth())

        refresh_view()

    def toggle_favorite(self):
        if self.current_user_id is None:
            messagebox.showinfo("Account Required", "Log in first to save favorites.")
            return

        if self.selected_index is None or not (0 <= self.selected_index < len(self.current_items)):
            messagebox.showinfo("No Selection", "Select a video or track first.")
            return

        item = self.current_items[self.selected_index]
        payload = self._build_favorite_payload(item)
        vid = payload["video_id"]
        is_fav = database.is_favorite(self.current_user_id, vid)

        if is_fav:
            database.remove_favorite(self.current_user_id, vid)
            self._refresh_favorite_button()
            messagebox.showinfo("Favorites", "Removed from your saved favorites.")
        else:
            _, msg = database.add_favorite(self.current_user_id, payload)
            self._refresh_favorite_button()
            messagebox.showinfo("Favorites", msg)

    def _build_favorite_payload(self, item : dict) -> dict:
        is_music = item.get("media_type") == "music" or self.media_mode == "music"
        title = item.get("track_name") or item.get("title") or "Untitled"
        channel = (
            item.get("artist")
            if is_music
            else (item.get("channel") or item.get("creator") or "Internet Archive")
        )
        raw_id = (
            item.get("video_id")
            or item.get("id")
            or item.get("identifier")
            or title
        )
        prefix = "music" if is_music else "video"
        return {
            "video_id" : f"{prefix}:{raw_id}",
            "title" : title,
            "channel" : channel,
            "thumbnail_url" : item.get("thumbnail_url") or item.get("thumbnail") or ""
        }

    def _clear_results_inner(self):
        for widget in self.results_inner.winfo_children():
            widget.destroy()
        self._result_rows.clear()

    def _select_game_at(self, index : int):
        if not (0 <= index < len(self.current_items)):
            return
        self._highlight_result(index)
        self.game_controller.load_game(self.current_items[index])

    def _render_game_results(self):
        self._clear_results_inner()
        for idx, game in enumerate(self.current_items):
            is_sel = idx == self.selected_index
            bg = self.colors["accent_red"] if is_sel else self.colors["bg_surface"]

            row = tk.Frame(
                self.results_inner,
                bg = bg,
                padx = 10,
                pady = 8,
                cursor = "hand2"
            )
            row.pack(fill = "x", pady = (0, 6))

            title_lbl = tk.Label(
                row,
                text = game.get("title", "Game"),
                bg = bg,
                fg = self.colors["fg_primary"],
                font = ("Segoe UI", 10, "bold"),
                anchor = "w",
                justify = "left"
            )
            title_lbl.pack(fill = "x")

            meta_lbl = tk.Label(
                row,
                text = game.get("genre", "Arcade"),
                bg = bg,
                fg = self.colors["fg_primary"] if is_sel else self.colors["fg_muted"],
                font = ("Segoe UI", 8),
                anchor = "w",
                justify = "left"
            )
            meta_lbl.pack(fill = "x")

            for widget in (row, title_lbl, meta_lbl):
                widget.bind("<Button-1>", lambda _e, i = idx : self._select_game_at(i))

            self._result_rows.append(row)

    def _refresh_favorite_button(self):
        if not hasattr(self, "favorite_btn"):
            return

        if (
            self.current_user_id is None
            or self.selected_index is None
            or not (0 <= self.selected_index < len(self.current_items))
        ):
            self.favorite_btn.set_text("♡")
            self.favorite_btn.set_active(False)
            return

        item = self.current_items[self.selected_index]
        payload = self._build_favorite_payload(item)
        vid = payload.get("video_id")
        is_fav = bool(vid and database.is_favorite(self.current_user_id, vid))

        self.favorite_btn.set_text("♥" if is_fav else "♡")
        self.favorite_btn.set_active(is_fav)

    def _make_rounded_rect_image(self, width, height, radius, fill_color, outline_color = None, bg_color = None):
        if bg_color is None:
            bg_color = self.colors["bg_main"]

        img = tk.PhotoImage(width = width, height = height)
        img.put(bg_color, to = (0, 0, width, height))

        r = max(1, min(radius, width // 2, height // 2))
        x0, y0, x1, y1 = 0, 0, width - 1, height - 1

        img.put(fill_color, to = (r, y0, x1 - r + 1, y1 + 1))
        img.put(fill_color, to = (x0, r, x1 + 1, y1 - r + 1))

        corners = [
            (x0 + r, y0 + r, -1, -1),
            (x1 - r, y0 + r,  1, -1),
            (x0 + r, y1 - r, -1,  1),
            (x1 - r, y1 - r,  1,  1),
        ]
        for cx, cy, sx, sy in corners:
            for dx in range(r + 1):
                for dy in range(r + 1):
                    dist = (dx * dx + dy * dy) ** 0.5
                    px = cx + sx * dx
                    py = cy + sy * dy
                    if 0 <= px < width and 0 <= py < height:
                        if dist <= r - 0.5:
                            img.put(fill_color, to = (px, py))
                        elif outline_color and abs(dist - r) <= 0.8:
                            img.put(outline_color, to = (px, py))

        return img

    def _apply_rounded_style(self, btn, width, height, fill_color, hover_color, fg_color, bg_color, font_spec, radius = 5):
        normal_img = self._make_rounded_rect_image(
            width,
            height,
            radius,
            fill_color,
            bg_color = bg_color
        )
        hover_img = self._make_rounded_rect_image(
            width,
            height,
            radius,
            hover_color,
            bg_color = bg_color
        )
        self._btn_images.extend([normal_img, hover_img])

        style_name = f"Rounded_{id(btn)}.TButton"
        style = ttk.Style(self.root)
        style.configure(
            style_name,
            image = normal_img,
            foreground = fg_color,
            borderwidth = 0,
            focusthickness = 0,
            padding = 0,
            compound = "center",
            font = font_spec
        )
        style.map(style_name, image = [("active", hover_img), ("pressed", hover_img)])
        btn.configure(style = style_name)

    def _register_mode_button_styles(self, btn, width, height, bg_color, radius = 5):
        inactive_normal = self._make_rounded_rect_image(
            width,
            height,
            radius,
            self.colors["bg_elevated"],
            bg_color = bg_color
        )
        inactive_hover = self._make_rounded_rect_image(
            width,
            height,
            radius,
            "#2E2E2E",
            bg_color = bg_color
        )
        active_normal = self._make_rounded_rect_image(
            width,
            height,
            radius,
            self.colors["fg_primary"],
            bg_color = bg_color
        )
        active_hover = self._make_rounded_rect_image(
            width,
            height,
            radius,
            "#E6E6E6",
            bg_color = bg_color
        )
        self._btn_images.extend([inactive_normal,
            inactive_hover,
            active_normal,
            active_hover
        ])

        style = ttk.Style(self.root)
        inactive_style = f"ModeInactive_{id(btn)}.TButton"
        active_style = f"ModeActive_{id(btn)}.TButton"

        style.configure(
            inactive_style,
            image = inactive_normal,
            foreground = self.colors["fg_primary"],
            borderwidth = 0,
            focusthickness = 0,
            padding = 0,
            compound = "center",
            font = ("Segoe UI", 11)
        )
        style.map(inactive_style, image = [("active", inactive_hover), ("pressed", inactive_hover)])

        style.configure(
            active_style,
            image = active_normal,
            foreground = self.colors["bg_main"],
            borderwidth = 0,
            focusthickness = 0,
            padding = 0,
            compound = "center",
            font = ("Segoe UI", 11)
        )
        style.map(active_style, image = [("active", active_hover), ("pressed", active_hover)])

        return {"inactive": inactive_style, "active": active_style}

    def _set_mode_button_states(self, active_mode):
        mapping = {
            "video": self.video_mode_btn.set_active(active_mode == "video"),
            "music": self.music_mode_btn.set_active(active_mode == "music"),
            "games": self.games_mode_btn.set_active(active_mode == "games"),
        }
        for mode_name, btn in mapping.items():
            if hasattr(self, "_mode_btn_styles") and mode_name in self._mode_btn_styles:
                styles = self._mode_btn_styles[mode_name]
                btn.config(style = styles["active"] if mode_name == active_mode else styles["inactive"])

    def _create_rounded_button(
        self,
        parent,
        text,
        command,
        width = 34,
        height = 30,
        radius = 5,
        fill_color = None,
        hover_color = "#2E2E2E",
        active_fill = None,
        active_hover = "#E6E6E6",
        fg_color = None,
        active_fg = None,
        bg_color = None,
        font_spec = ("Segoe UI", 11),
        is_toggle = False):

        fill_color = fill_color or self.colors["bg_elevated"]
        active_fill = active_fill or self.colors["fg_primary"]
        fg_color = fg_color or self.colors["fg_primary"]
        active_fg = active_fg or self.colors["bg_main"]
        bg_color = bg_color or self.colors["bg_main"]

        canvas = tk.Canvas(
            parent,
            width = width,
            height = height,
            bg = bg_color,
            highlightthickness = 0,
            bd = 0,
            cursor = "hand2"
        )

        state = {"active": False, "hover": False, "text": text}

        def draw():
            canvas.delete("all")
            if state["active"]:
                cur_fill = active_hover if state["hover"] else active_fill
                cur_fg = active_fg
            else:
                cur_fill = hover_color if state["hover"] else fill_color
                cur_fg = fg_color

            r = max(1, min(radius, width // 2, height // 2))
            x0, y0, x1, y1 = 0, 0, width, height

            canvas.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start = 90, extent = 90, fill = cur_fill, outline = cur_fill)
            canvas.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start = 0, extent = 90, fill = cur_fill, outline = cur_fill)
            canvas.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start = 180, extent = 90, fill = cur_fill, outline = cur_fill)
            canvas.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start = 270, extent = 90, fill = cur_fill, outline = cur_fill)

            canvas.create_rectangle(x0 + r, y0, x1 - r, y1, fill = cur_fill, outline = cur_fill)
            canvas.create_rectangle(x0, y0 + r, x1, y1 - r, fill = cur_fill, outline = cur_fill)

            canvas.create_text(
                width // 2,
                height // 2,
                text = state["text"],
                fill = cur_fg,
                font = font_spec
            )

        def on_enter(_e):
            state["hover"] = True
            draw()

        def on_leave(_e):
            state["hover"] = False
            draw()

        def on_click(_e):
            if command:
                command()

        def set_active(val: bool):
            state["active"] = bool(val)
            draw()

        def set_text(new_text: str):
            state["text"] = str(new_text)
            draw()

        canvas.bind("<Enter>", on_enter)
        canvas.bind("<Leave>", on_leave)
        canvas.bind("<Button-1>", on_click)

        canvas.set_active = set_active
        canvas.set_text = set_text
        draw()
        return canvas

    def _create_rounded_entry(
        self,
        parent,
        width = 240,
        height = 30,
        radius = 5,
        fill_color = None,
        border_color = None,
        bg_color = None,
        fg_color = None,
        font_spec = ("Segoe UI", 10)):

        fill_color = fill_color or self.colors["bg_elevated"]
        border_color = border_color or self.colors["border"]
        bg_color = bg_color or self.colors["bg_main"]
        fg_color = fg_color or self.colors["fg_primary"]

        canvas = tk.Canvas(
            parent,
            width = width,
            height = height,
            bg = bg_color,
            highlightthickness = 0,
            bd = 0
        )

        r = max(1, min(radius, width // 2, height // 2))
        x0, y0, x1, y1 = 0, 0, width, height

        canvas.create_arc(x0, y0, x0 + 2 * r, y0 + 2 * r, start = 90, extent = 90, fill = border_color, outline = border_color)
        canvas.create_arc(x1 - 2 * r, y0, x1, y0 + 2 * r, start = 0, extent = 90, fill = border_color, outline = border_color)
        canvas.create_arc(x0, y1 - 2 * r, x0 + 2 * r, y1, start = 180, extent = 90, fill = border_color, outline = border_color)
        canvas.create_arc(x1 - 2 * r, y1 - 2 * r, x1, y1, start = 270, extent = 90, fill = border_color, outline = border_color)
        canvas.create_rectangle(x0 + r, y0, x1 - r, y1, fill = border_color, outline = border_color)
        canvas.create_rectangle(x0, y0 + r, x1, y1 - r, fill = border_color, outline = border_color)

        ix0, iy0, ix1, iy1 = 1, 1, width - 1, height - 1
        ir = max(1, r - 1)
        canvas.create_arc(ix0, iy0, ix0 + 2 * ir, iy0 + 2 * ir, start = 90, extent = 90, fill = fill_color, outline = fill_color)
        canvas.create_arc(ix1 - 2 * ir, iy0, ix1, iy0 + 2 * ir, start = 0, extent = 90, fill = fill_color, outline = fill_color)
        canvas.create_arc(ix0, iy1 - 2 * ir, ix0 + 2 * ir, iy1, start = 180, extent = 90, fill = fill_color, outline = fill_color)
        canvas.create_arc(ix1 - 2 * ir, iy1 - 2 * ir, ix1, iy1, start = 270, extent = 90, fill = fill_color, outline = fill_color)
        canvas.create_rectangle(ix0 + ir, iy0, ix1 - ir, iy1, fill = fill_color, outline = fill_color)
        canvas.create_rectangle(ix0, iy0 + ir, ix1, iy1 - ir, fill = fill_color, outline = fill_color)

        entry = tk.Entry(
            canvas,
            bg = fill_color,
            fg = fg_color,
            insertbackground = fg_color,
            relief = "flat",
            bd = 0,
            highlightthickness = 0,
            font = font_spec
        )

        pad_x = r + 4
        entry_w = max(40, width - pad_x * 2)
        entry_h = max(16, height - 8)
        canvas.create_window(
            pad_x,
            height // 2,
            window = entry,
            width = entry_w,
            height = entry_h,
            anchor = "w"
        )

        return canvas, entry

    def _activate_mode_stage(self, mode : str):
        self.stop_video()
        if hasattr(self, "game_controller"):
            self.game_controller.hide()

        self.media_mode = mode
        self.video_mode_btn.set_active(mode == "video")
        self.music_mode_btn.set_active(mode == "music")
        self.games_mode_btn.set_active(mode == "games")

        if mode == "video":
            self.hub_subtitle_label.config(text = "SIA 2 Video Hub")
            self.results_header_label.config(text = "Video Results")
            self.music_card.pack_forget()
            self.video_canvas.pack(fill = "both", expand = True)
            if not self.seek_row.winfo_manager():
                self.seek_row.pack(fill = "x", padx = 4, pady = (10, 4))
            if not self.control_frame.winfo_manager():
                self.control_frame.pack(fill = "x", pady = (6, 0))
        elif mode == "music":
            self.hub_subtitle_label.config(text = "Jamendo Audio Hub")
            self.results_header_label.config(text = "Music Results")
            self.video_canvas.pack_forget()
            self.music_card.pack(fill = "both", expand = True)
            if not self.seek_row.winfo_manager():
                self.seek_row.pack(fill = "x", padx = 4, pady = (10, 4))
            if not self.control_frame.winfo_manager():
                self.control_frame.pack(fill = "x", pady = (6, 0))

    def play_favorite_item(self, fav : dict, modal_win = None):
        raw_full_id = str(fav.get("video_id") or "")
        if raw_full_id.startswith("music:"):
            mode = "music"
            raw_id = raw_full_id.split(":", 1)[1]
        elif raw_full_id.startswith("video:"):
            mode = "video"
            raw_id = raw_full_id.split(":", 1)[1]
        else:
            mode = "music" if fav.get("media_type") == "music" else "video"
            raw_id = raw_full_id

        title = fav.get("title") or "Untitled"
        channel = fav.get("channel") or ("Unknown Artist" if mode == "music" else "Internet Archive")

        item = {
            "title" : title,
            "track_name" : title,
            "artist" : channel,
            "channel" : channel,
            "video_id" : raw_id,
            "id" : raw_id,
            "media_type" : mode,
            "stream_url" : fav.get("stream_url", "")
        }

        self._activate_mode_stage(mode)
        self.current_items = [item]
        self._render_results()
        self._highlight_result(0)
        self.root.deiconify()

        if modal_win is not None and modal_win.winfo_exists():
            modal_win.destroy()

        if mode == "music" and not item.get("stream_url"):
            self._set_music_card_info(title, channel, "")
            self._set_now_playing(True)

            def resolve_and_play():
                tracks = search_jamendo_tracks(title, limit = 10) or []
                matched = next(
                    (t for t in tracks if str(t.get("id", "")) == raw_id or str(t.get("video_id", "")) == raw_id),
                    tracks[0] if tracks else None
                )
                if matched:
                    item.update({
                        "stream_url" : matched.get("stream_url", ""),
                        "track_name" : matched.get("track_name") or title,
                        "artist" : matched.get("artist") or channel,
                        "album" : matched.get("album", "")
                    })
                    self.root.after(0, lambda : self._set_music_card_info(
                        item["track_name"],
                        item["artist"],
                        item.get("album", "")
                    ))
                self._load_and_play_stream(item)

            threading.Thread(target = resolve_and_play, daemon = True).start()
        else:
            self.on_media_select()

    def _vol_pct_from_x(self, x : float) -> float:
        w = max(self.volume_canvas.winfo_width(), 1)
        pad = 7
        usable_w = max(w - pad * 2, 1)
        clamped_x = max(pad, min(w - pad, x))
        return ((clamped_x - pad) / usable_w) * 100.0

    def _draw_volume_bar(self):
        if not hasattr(self, "volume_canvas"):
            return

        w = self.volume_canvas.winfo_width()
        h = self.volume_canvas.winfo_height()
        if w <= 1 or h <= 1:
            return

        pad = 7
        track_y = h / 2.0
        usable_w = max(w - pad * 2, 1)
        pct = max(0.0, min(100.0, float(self.volume_var.get())))
        knob_x = pad + (pct / 100.0) * usable_w
        radius = 5

        self.volume_canvas.delete("all")

        # Background Track
        self.volume_canvas.create_line(
            pad,
            track_y,
            w - pad,
            track_y,
            fill = self.colors["bg_elevated"],
            width = 4,
            capstyle = "round"
        )

        # Active Volume Fill
        if knob_x > pad:
            self.volume_canvas.create_line(
                pad,
                track_y,
                knob_x,
                track_y,
                fill = self.colors["fg_muted"] if self._is_muted else self.colors["accent_red"],
                width = 4,
                capstyle = "round"
            )

        # Playhead Dot
        self.volume_canvas.create_oval(
            knob_x - radius,
            track_y - radius,
            knob_x + radius,
            track_y + radius,
            fill = self.colors["fg_primary"],
            outline = self.colors["fg_muted"] if self._is_muted else self.colors["accent_red"],
            width = 2
        )

    def _apply_volume(self, pct : float):
        clamped = max(0.0, min(100.0, float(pct)))
        self.volume_var.set(clamped)
        vol_int = int(round(clamped))

        if vol_int > 0 and self._is_muted:
            self._is_muted = False

        self.media_player.audio_set_volume(vol_int)
        if hasattr(self, "mute_btn"):
            self.mute_btn.set_text("🔇" if (self._is_muted or vol_int == 0) else "🔊")
        if hasattr(self, "volume_label"):
            self.volume_label.config(text = f"{vol_int}%")
        self._draw_volume_bar()

    def _on_volume_press(self, event):
        self._apply_volume(self._vol_pct_from_x(event.x))

    def _on_volume_drag(self, event):
        self._apply_volume(self._vol_pct_from_x(event.x))

    def toggle_mute(self):
        current = int(round(float(self.volume_var.get())))
        if not self._is_muted and current > 0:
            self._last_volume = current
            self._is_muted = True
            self._apply_volume(0)
        else:
            self._is_muted = False
            restore_to = self._last_volume if self._last_volume > 0 else 80
            self._apply_volume(restore_to)

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaApp(root)
    root.mainloop()
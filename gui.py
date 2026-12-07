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
        self.selected_index = None
        self._result_rows = []
        self.current_items = []

        database.init_db()
        self.current_user_id = None
        self.current_username = None

        self.setup_ui()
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

        self.video_mode_btn = ttk.Button(
            mode_box,
            text = "🎥",
            width = 3,
            style = "ModeIconActive.TButton",
            command = lambda : self.switch_media_mode("video")
        )
        self.video_mode_btn.pack(side = "left", padx = (0, 6))

        self.music_mode_btn = ttk.Button(
            mode_box,
            text = "🎧",
            width = 3,
            style = "ModeIcon.TButton",
            command = lambda : self.switch_media_mode("music")
        )
        self.music_mode_btn.pack(side = "left")

        self.games_mode_btn = ttk.Button(
            mode_box,
            text = "🎮",
            width = 3,
            style = "ModeIcon.TButton",
            command = lambda : self.switch_media_mode("games")
        )
        self.games_mode_btn.pack(side = "left", padx = (6, 0))

        ttk.Label(brand_box, text = "EchoGray", style = "Title.TLabel").pack(anchor = "w")

        self.hub_subtitle_label = ttk.Label(brand_box, text = "SIA 2 Video Hub", style = "Muted.TLabel")
        self.hub_subtitle_label.pack(anchor = "w")

        self.account_btn = ttk.Button(
            top_bar,
            text = "Account",
            style = "Ghost.TButton",
            command = self.open_account_window
        )
        self.account_btn.pack(side = "right", padx = (8, 0))

        search_box = ttk.Frame(top_bar, style = "App.TFrame")
        search_box.pack(side = "right", padx = (12, 0))

        self.search_entry = ttk.Entry(search_box, width = 36, style = "Dark.TEntry")
        self.search_entry.pack(side = "left", padx = (0, 8))
        self.search_entry.insert(0, "silent film")
        self.search_entry.bind("<Return>", lambda _e : self.perform_search())

        search_btn = ttk.Button(
            search_box,
            text = "Search",
            style = "Accent.TButton",
            command = self.perform_search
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
        seek_row = ttk.Frame(player_panel, style = "Surface.TFrame")
        seek_row.pack(fill = "x", padx = 4, pady = (10, 4))

        self.seek_canvas = tk.Canvas(
            seek_row,
            height = 22,
            bg = self.colors["bg_surface"],
            highlightthickness = 0,
            bd = 0,
            cursor = "hand2"
        )
        self.seek_canvas.pack(side = "left", fill = "x", expand = True, padx = (0, 10))

        self.time_label = ttk.Label(seek_row, text = "00:00 / 00:00", style = "Body.TLabel")
        self.time_label.pack(side = "right")

        self.seek_var.trace_add("write", lambda *_args : self._draw_seek_bar())
        self.seek_canvas.bind("<Configure>", lambda _e : self._draw_seek_bar())
        self.seek_canvas.bind("<ButtonPress-1>", self._on_seek_press)
        self.seek_canvas.bind("<B1-Motion>", self._on_seek_drag)
        self.seek_canvas.bind("<ButtonRelease-1>", self._on_seek_release)

        # Bottom Control Bar (Play, Pause, Stop, Favorite)
        control_frame = ttk.Frame(player_panel, style = "Surface.TFrame")
        control_frame.pack(fill = "x", pady = (6, 0))

        play_btn = ttk.Button(
            control_frame,
            text = "▶",
            width = 3,
            style = "IconAccent.TButton",
            command = self.play_video
        )
        play_btn.pack(side = "left", padx = (0, 6))

        pause_btn = ttk.Button(
            control_frame,
            text = "||",
            width = 3,
            style = "Icon.TButton",
            command = self.pause_video
        )
        pause_btn.pack(side = "left", padx = (0, 6))

        stop_btn = ttk.Button(
            control_frame,
            text = "■",
            width = 3,
            style = "Icon.TButton",
            command = self.stop_video
        )
        stop_btn.pack(side = "left")

        self.favorite_btn = tk.Button(
            control_frame,
            text = "♡",
            width = 3,
            bg = self.colors["bg_elevated"],
            fg = self.colors["fg_primary"],
            activebackground = "#2E2E2E",
            activeforeground = self.colors["accent_red"],
            relief = "flat",
            bd = 0,
            highlightthickness = 0,
            font = ("Segoe UI", 13, "bold"),
            cursor = "hand2",
            command = self.toggle_favorite
        )
        self.favorite_btn.pack(side = "left", padx = (6, 0))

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

        if mode == "video":
            self.video_mode_btn.config(style = "ModeIconActive.TButton")
            self.music_mode_btn.config(style = "ModeIcon.TButton")
            if hasattr(self, "games_mode_btn"):
                self.games_mode_btn.config(style = "ModeIcon.TButton")

            self.hub_subtitle_label.config(text = "SIA 2 Video Hub")
            self.results_header_label.config(text = "Video Results")
            self.music_card.pack_forget()
            self.video_canvas.pack(fill = "both", expand = True)
            self.perform_search()

        elif mode == "music":
            self.video_mode_btn.config(style = "ModeIcon.TButton")
            self.music_mode_btn.config(style = "ModeIconActive.TButton")
            if hasattr(self, "games_mode_btn"):
                self.games_mode_btn.config(style = "ModeIcon.TButton")

            self.hub_subtitle_label.config(text = "Jamendo Audio Hub")
            self.results_header_label.config(text = "Music Results")
            self.video_canvas.pack_forget()
            self.music_card.pack(fill = "both", expand = True)
            self.perform_search()

        elif mode == "games":
            self.video_mode_btn.config(style = "ModeIcon.TButton")
            self.music_mode_btn.config(style = "ModeIcon.TButton")
            if hasattr(self, "games_mode_btn"):
                self.games_mode_btn.config(style = "ModeIconActive.TButton")

            self.hub_subtitle_label.config(text = "EchoGray Arcade Hub")
            self.results_header_label.config(text = "Available Games")
            self.video_canvas.pack_forget()
            self.music_card.pack_forget()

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
        if self.current_username:
            self.account_btn.config(text = f"Account ({self.current_username})")
        else:
            self.account_btn.config(text = "Account")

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

                ttk.Button(
                    outer,
                    text = "Log Out",
                    style = "Ghost.TButton",
                    command = handle_logout
                ).pack(anchor = "w", pady = (0, 14))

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

                def remove_selected_fav():
                    sel = fav_listbox.curselection()
                    if not sel:
                        return
                    target = favs[sel[0]]
                    if database.remove_favorite(self.current_user_id, target["video_id"]):
                        self._refresh_favorite_button()
                        refresh_view("Removed from favorites.")

                ttk.Button(
                    outer,
                    text = "Remove Selected Favorite",
                    style = "Ghost.TButton",
                    command = remove_selected_fav
                ).pack(anchor = "w")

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

                user_entry = ttk.Entry(outer, style = "Dark.TEntry")
                user_entry.pack(fill = "x", pady = (4, 10))
                user_entry.focus_set()

                tk.Label(
                    outer,
                    text = "Password",
                    bg = self.colors["bg_surface"],
                    fg = self.colors["fg_muted"],
                    font = ("Segoe UI", 10)
                ).pack(anchor = "w")

                pass_entry = ttk.Entry(outer, show = "*", style = "Dark.TEntry")
                pass_entry.pack(fill = "x", pady = (4, 14))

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
                            submit_btn.config(text = "Log In")
                            switch_btn.config(text = "Create Account")
                            pass_entry.delete(0, tk.END)

                btn_row = tk.Frame(outer, bg = self.colors["bg_surface"])
                btn_row.pack(fill = "x")

                submit_btn = ttk.Button(
                    btn_row,
                    text = "Log In",
                    style = "Accent.TButton",
                    command = submit_auth
                )
                submit_btn.pack(side = "left", padx = (0, 8))

                def toggle_mode():
                    status_var.set("")
                    if mode_var.get() == "login":
                        mode_var.set("signup")
                        heading_lbl.config(text = "Create Account")
                        submit_btn.config(text = "Sign Up")
                        switch_btn.config(text = "Back to Log In")
                    else:
                        mode_var.set("login")
                        heading_lbl.config(text = "Log In")
                        submit_btn.config(text = "Log In")
                        switch_btn.config(text = "Create Account")

                switch_btn = ttk.Button(
                    btn_row,
                    text = "Create Account",
                    style = "Ghost.TButton",
                    command = toggle_mode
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
            self.favorite_btn.config(text = "♡", fg = self.colors["fg_primary"])
            return

        item = self.current_items[self.selected_index]
        payload = self._build_favorite_payload(item)
        vid = payload.get("video_id")

        if vid and database.is_favorite(self.current_user_id, vid):
            self.favorite_btn.config(text = "♥", fg = self.colors["accent_red"])
        else:
            self.favorite_btn.config(text = "♡", fg = self.colors["fg_primary"])

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaApp(root)
    root.mainloop()
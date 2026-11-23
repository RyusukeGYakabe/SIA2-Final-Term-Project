import tkinter as tk
from tkinter import ttk, messagebox
import threading
import vlc
from api import search_internet_archive, get_direct_video_stream
from api import search_internet_archive, get_direct_video_stream, search_jamendo_tracks

class MediaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SIA 2 Media Dashboard - Video Hub")
        self.root.geometry("1000x650")

        # Initialize VLC instance and player
        self.vlc_instance = vlc.Instance()
        self.media_player = self.vlc_instance.media_player_new()

        self.media_mode = "video"
        self.is_seeking = False
        self.seek_var = tk.DoubleVar(value = 0.0)
        self.selected_index = None
        self._result_rows = []
        self.current_items = []

        self.setup_ui()
        self.root.after(500, self._update_seek_ui)

    def _setup_theme(self):
        self.colors = {
            "bg_main": "#050505",
            "bg_surface": "#141414",
            "bg_elevated": "#222222",
            "fg_primary": "#FFFFFF",
            "fg_muted": "#A3A3A3",
            "accent_red": "#E50914",
            "border": "#262626"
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

        style.map("Horizontal.TScale", background = [("active", self.colors["fg_primary"])], troughcolor = [("active", self.colors["bg_elevated"])])

        style.configure(
            "Vertical.TScrollbar",
            background = self.colors["bg_elevated"],
            troughcolor = self.colors["bg_surface"],
            bordercolor = self.colors["border"],
            arrowcolor = self.colors["fg_muted"],
            relief = "flat"
        )

        style.map("Vertical.TScrollbar", background = [("active", "#2E2E2E")])

    def setup_ui(self):

        self._setup_theme()

        # Top Header & Search Bar
        top_bar = ttk.Frame(self.root, style = "App.TFrame")
        top_bar.pack(fill = "x", padx = 16, pady = (14, 8))

        brand_box = ttk.Frame(top_bar, style = "App.TFrame")
        brand_box.pack(side = "left")

        mode_box = ttk.Frame(top_bar, style = "App.TFrame")
        mode_box.pack(side = "left", padx = (22, 0))

        self.video_mode_btn = ttk.Button(
            mode_box,
            text = "Video",
            style = "Accent.TButton",
            command = lambda: self.switch_media_mode("video")
            )

        self.video_mode_btn.pack(side = "left", padx = (0, 6))

        self.music_mode_btn = ttk.Button(
            mode_box,
            text = "Music",
            style = "Ghost.TButton",
            command = lambda: self.switch_media_mode("music")
            )

        self.music_mode_btn.pack(side = "left")

        ttk.Label(brand_box, text = "EchoGray", style = "Title.TLabel").pack(anchor="w")

        self.hub_subtitle_label = ttk.Label(brand_box, text = "SIA 2 Video Hub", style = "Muted.TLabel")
        self.hub_subtitle_label.pack(anchor = "w")

        # Right side placeholder for upcoming Account / Auth window
        account_btn = ttk.Button(top_bar, text = "Account", style = "Ghost.TButton")
        account_btn.pack(side = "right", padx = (8, 0))

        search_box = ttk.Frame(top_bar, style = "App.TFrame")
        search_box.pack(side = "right", padx = (12, 0))

        self.search_entry = ttk.Entry(search_box, width = 36, style = "Dark.TEntry")
        self.search_entry.pack(side = "left", padx = (0, 8))
        self.search_entry.insert(0, "silent film")
        self.search_entry.bind("<Return>", lambda _e: self.perform_search())

        search_btn = ttk.Button(
            search_box,
            text = "Search",
            style = "Accent.TButton",
            command = self.perform_search
        )

        search_btn.pack(side = "left")

        # Main Content Split (Left: Results List, Right: Video Player)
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

        # Store fetched item dictionaries globally in the class
        self.current_items = []

        # Right Side: VLC Video Player Canvas Frame
        player_panel = ttk.Frame(content_frame, style = "Surface.TFrame", padding = 10)
        player_panel.pack(side = "right", fill = "both", expand = True)

        ttk.Label(player_panel, text = "Now Playing", style = "Body.TLabel").pack(anchor = "w", pady = (0, 8))

        # Acts as the video rendering surface for VLC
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

        self.music_artist_label.pack(fill ="x", pady = (0, 4))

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

        self.seek_scale = ttk.Scale(
            seek_row,
            from_ = 0.0,
            to = 100.0,
            orient = "horizontal",
            variable = self.seek_var
        )

        self.seek_scale.pack(side = "left", fill = "x", expand = True, padx = (0, 10))

        self.time_label = ttk.Label(seek_row, text = "00:00 / 00:00", style = "Body.TLabel")
        self.time_label.pack(side = "right")

        self.seek_scale.bind("<ButtonPress-1>", self._on_seek_press)
        self.seek_scale.bind("<B1-Motion>", self._on_seek_drag)
        self.seek_scale.bind("<ButtonRelease-1>", self._on_seek_release)

        # Bottom Control Bar (Play, Pause, Stop)
        control_frame = ttk.Frame(player_panel, style = "Surface.TFrame")
        control_frame.pack(fill = "x", pady = (6, 0))

        play_btn = ttk.Button(control_frame, text = "Play", style = "Accent.TButton", command = self.play_video)
        play_btn.pack(side = "left", padx = (0, 8))

        pause_btn = ttk.Button(control_frame, text = "Pause", style = "Ghost.TButton", command = self.pause_video)
        pause_btn.pack(side = "left", padx = (0, 8))

        stop_btn = ttk.Button(control_frame, text = "Stop", style = "Ghost.TButton", command = self.stop_video)
        stop_btn.pack(side = "left")

    def _on_results_configure(self, _event):
        self.results_canvas.configure(scrollregion = self.results_canvas.bbox("all"))

    def _on_results_canvas_configure(self, event):
        inner_width = max(event.width - 2, 120)
        self.results_canvas.itemconfigure(self._results_window_id, width = inner_width)
        wrap_px = max(inner_width - 16, 100)
        
        for row_lbl in self._result_rows:
            row_lbl.configure(wraplength = wrap_px)

    def _on_results_mousewheel(self, event):
        if self.results_canvas.bbox("all"):
            self.results_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
    
    def _highlight_result(self, index):
        self.selected_index = index

        for idx, lbl in enumerate(self._result_rows):
            is_selected = idx == index
            lbl.configure(bg = self.colors["bg_elevated"] if is_selected else self.colors["bg_surface"], fg = self.colors["fg_primary"])
    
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
            lbl.bind("<Button-1>", lambda _e, i = idx: self._on_row_click(i))
            lbl.bind("<Enter>", lambda _e, i = idx, w = lbl: w.configure(bg = self.colors["bg_elevated"]) if i != self.selected_index else None)
            lbl.bind("<Leave>", lambda _e, i = idx, w = lbl: w.configure(bg = self.colors["bg_surface"]) if i != self.selected_index else None)
            lbl.bind("<MouseWheel>", self._on_results_mousewheel)
            self._result_rows.append(lbl)

        self.results_canvas.yview_moveto(0.0)
        self.results_canvas.configure(scrollregion = self.results_canvas.bbox("all"))
    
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

        if selected_item.get("media_type") == "music" or self.media_mode == "music":
            self._set_music_card_info(
                selected_item.get("track_name", selected_item.get("title", "Untitled Track")),
                selected_item.get("artist", "Unknown Artist"),
                selected_item.get("album", "")
            )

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

    def _format_ms(self, ms: int) -> str:
        if not ms or ms < 0:
            return "00:00"
        total_seconds = ms // 1000
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def play_video(self):
        self.media_player.play()

    def pause_video(self):
        self.media_player.pause()

    def stop_video(self):
        self.media_player.stop()
        self.seek_var.set(0.0)
        self.time_label.config(text = "00:00 / 00:00")

    def _on_seek_press(self, event):
        self.is_seeking = True
        self._on_seek_drag(event)

    def _on_seek_drag(self, event):
        length_ms = self.media_player.get_length()
        if length_ms > 0:
            pct = max(0.0, min(100.0, float(self.seek_var.get())))
            preview_ms = int((pct / 100.0) * length_ms)
            total_str = self._format_ms(length_ms)
            self.time_label.config(text = f"{self._format_ms(preview_ms)} / {total_str}")

    def _on_seek_release(self, event):
        length_ms = self.media_player.get_length()
        if length_ms > 0:
            pct = max(0.0, min(100.0, float(self.seek_var.get())))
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
                self.time_label.config(text="00:00 / 00:00")

        self.root.after(500, self._update_seek_ui)

    def switch_media_mode(self, mode):
        if mode == self.media_mode:
            return

        self.stop_video()
        self.media_mode = mode
        self.current_items = []
        self._render_results()

        if mode == "video":
            self.root.title("SIA 2 Media Dashboard - Video Hub")
            self.hub_subtitle_label.config(text = "SIA 2 Video Hub")
            self.results_header_label.config(text = "Video Results")
            self.video_mode_btn.configure(style = "Accent.TButton")
            self.music_mode_btn.configure(style = "Ghost.TButton")
            self.music_card.pack_forget()
            self.video_canvas.pack(fill = "both", expand = True)
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, "silent film")
        else:
            self.root.title("SIA 2 Media Dashboard - Music Hub")
            self.hub_subtitle_label.config(text = "SIA 2 Music Hub")
            self.results_header_label.config(text = "Music Results")
            self.video_mode_btn.configure(style = "Ghost.TButton")
            self.music_mode_btn.configure(style = "Accent.TButton")
            self.video_canvas.pack_forget()
            self.music_card.pack(fill = "x", anchor = "n")
            self._set_music_card_info("Select a track from the left to play", "Jamendo Audio Hub", "")
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, "ambient")

    def _set_music_card_info(self, title, artist, album = ""):
        self.music_title_label.config(text = title)
        self.music_artist_label.config(text = artist)
        self.music_album_label.config(text = f"Album: {album}" if album else "")

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaApp(root)
    root.mainloop()
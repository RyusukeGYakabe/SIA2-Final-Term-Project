import tkinter as tk
from tkinter import ttk, messagebox
import threading
import vlc
from api import search_internet_archive, get_direct_video_stream

class MediaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SIA 2 Media Dashboard - Video Hub")
        self.root.geometry("1000x650")

        # Initialize VLC instance and player
        self.vlc_instance = vlc.Instance()
        self.media_player = self.vlc_instance.media_player_new()

        self.is_seeking = False
        self.seek_var = tk.DoubleVar(value=0.0)

        self.setup_ui()
        self.root.after(500, self._update_seek_ui)

    def setup_ui(self):
        # --- Top Search Frame ---
        search_frame = ttk.LabelFrame(self.root, text="Search Internet Archive Videos", padding=10)
        search_frame.pack(fill="x", padx=10, pady=10)

        self.search_entry = ttk.Entry(search_frame, width=50)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.insert(0, "silent film")  # default placeholder

        search_btn = ttk.Button(search_frame, text="Search", command=self.perform_search)
        search_btn.pack(side="left", padx=5)

        # --- Main Content Split (Left: Results List, Right: Video Player) ---
        content_frame = ttk.Frame(self.root)
        content_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Left Side: Results Listbox
        list_frame = ttk.LabelFrame(content_frame, text="Results", padding=5)
        list_frame.pack(side="left", fill="both", expand=False, padx=5)

        self.results_listbox = tk.Listbox(list_frame, width=40, height=25)
        self.results_listbox.pack(side="left", fill="both", expand=True)
        self.results_listbox.bind("<<ListboxSelect>>", self.on_video_select)

        # Store fetched item dictionaries globally in the class
        self.current_items = []

        # Right Side: VLC Video Player Canvas Frame
        player_frame = ttk.LabelFrame(content_frame, text="Native Player", padding=5)
        player_frame.pack(side="right", fill="both", expand=True, padx=5)

        # This canvas acts as the video rendering surface for VLC
        self.video_canvas = tk.Canvas(player_frame, bg="black")
        self.video_canvas.pack(fill="both", expand=True)

        # Seek Bar Row
        seek_row = ttk.Frame(player_frame)
        seek_row.pack(fill="x", padx=8, pady=(4, 2))

        self.seek_scale = ttk.Scale(
            seek_row,
            from_=0.0,
            to=100.0,
            orient="horizontal",
            variable=self.seek_var
        )

        self.seek_scale.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.time_label = ttk.Label(seek_row, text="00:00 / 00:00")
        self.time_label.pack(side="right")

        self.seek_scale.bind("<ButtonPress-1>", self._on_seek_press)
        self.seek_scale.bind("<B1-Motion>", self._on_seek_drag)
        self.seek_scale.bind("<ButtonRelease-1>", self._on_seek_release)

        # --- Bottom Control Bar (Play, Pause, Stop) ---
        control_frame = ttk.Frame(player_frame)
        control_frame.pack(fill="x", pady=5)

        play_btn = ttk.Button(control_frame, text="Play", command=self.play_video)
        play_btn.pack(side="left", padx=5)

        pause_btn = ttk.Button(control_frame, text="Pause", command=self.pause_video)
        pause_btn.pack(side="left", padx=5)

        stop_btn = ttk.Button(control_frame, text="Stop", command=self.stop_video)
        stop_btn.pack(side="left", padx=5)

    def perform_search(self):
        query = self.search_entry.get().strip()
        if not query:
            return

        self.results_listbox.delete(0, tk.END)
        self.current_items = search_internet_archive(query, rows=10)

        for item in self.current_items:
            self.results_listbox.insert(tk.END, item["title"])

    def on_video_select(self, event):
        selection = self.results_listbox.curselection()
        if not selection:
            return

        index = selection[0]
        selected_item = self.current_items[index]
        identifier = selected_item["video_id"]

        print(f"Loading stream for: {selected_item['title']}...")

        # Run the network request and player loading in a background thread so the Tkinter UI remains completely responsive
        threading.Thread(target=self._load_and_play_stream, args=(identifier,), daemon=True).start()

    def _load_and_play_stream(self, identifier):
        # This executes safely in the background
        stream_url = get_direct_video_stream(identifier)
        
        if not stream_url:
            print("Error: Could not locate a direct .mp4 file for this item.")
            return

        # Load media into VLC player
        media = self.vlc_instance.media_new(stream_url)
        
        # Add a 3-second network cache buffer to stabilize remote HTTP stream drops
        media.add_option(":network-caching=3000")
        
        self.media_player.set_media(media)

        # Bind VLC output to our Tkinter canvas window ID
        self.media_player.set_hwnd(self.video_canvas.winfo_id())

        # Auto-play on load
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
        self.time_label.config(text="00:00 / 00:00")

    def _on_seek_press(self, event):
        self.is_seeking = True
        self._on_seek_drag(event)

    def _on_seek_drag(self, event):
        length_ms = self.media_player.get_length()
        if length_ms > 0:
            pct = max(0.0, min(100.0, float(self.seek_var.get())))
            preview_ms = int((pct / 100.0) * length_ms)
            total_str = self._format_ms(length_ms)
            self.time_label.config(text=f"{self._format_ms(preview_ms)} / {total_str}")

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
                self.time_label.config(text=f"{self._format_ms(current_ms)} / {self._format_ms(length_ms)}")
            elif length_ms <= 0:
                self.seek_var.set(0.0)
                self.time_label.config(text="00:00 / 00:00")

        self.root.after(500, self._update_seek_ui)

if __name__ == "__main__":
    root = tk.Tk()
    app = MediaApp(root)
    root.mainloop()
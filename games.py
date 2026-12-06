import random
import tkinter as tk

catalog_games = [
    {
        "id" : "snake",
        "title" : "Neon Snake",
        "creator" : "EchoGray Arcade",
        "media_type" : "game",
        "genre" : "Arcade • Classic",
        "controls" : "Arrow Keys / WASD to steer • P to Pause • R to Restart",
        "thumbnail_url" : ""
    },
    {
        "id" : "pong",
        "title" : "EchoGray Pong",
        "creator" : "EchoGray Arcade",
        "media_type" : "game",
        "genre" : "Arcade • Sports",
        "controls" : "Up/Down or W/S to move • P to Pause • R to Restart",
        "thumbnail_url" : ""
    },
    {
        "id" : "breaker",
        "title" : "EchoGray Breaker",
        "creator" : "EchoGray Arcade",
        "media_type" : "game",
        "genre" : "Arcade • Action",
        "controls" : "Left/Right or A/D to move • P to Pause • R to Restart",
        "thumbnail_url" : ""
    }
]


class GameStageController:

    def __init__(self, parent : tk.Widget, colors : dict):
        self.parent = parent
        self.colors = colors
        self.active_game_id : str | None = None
        self._after_id : str | None = None
        self._bound_root : tk.Misc | None = None

        self.frame = tk.Frame(
            parent,
            bg = self.colors["bg_surface"],
            highlightthickness = 1,
            highlightbackground = self.colors["border"]
        )

        top_bar = tk.Frame(self.frame, bg = self.colors["bg_surface"], padx = 14, pady = 10)
        top_bar.pack(fill = "x")

        self.title_lbl = tk.Label(
            top_bar,
            text = "Select a game to play",
            bg = self.colors["bg_surface"],
            fg = self.colors["fg_primary"],
            font = ("Segoe UI", 13, "bold")
        )
        self.title_lbl.pack(side = "left")

        self.score_lbl = tk.Label(
            top_bar,
            text = "",
            bg = self.colors["bg_surface"],
            fg = self.colors["accent_red"],
            font = ("Segoe UI", 11, "bold")
        )
        self.score_lbl.pack(side = "right")

        self.canvas = tk.Canvas(
            self.frame,
            width = 620,
            height = 360,
            bg = self.colors["bg_main"],
            highlightthickness = 1,
            highlightbackground = self.colors["border"],
            bd = 0
        )
        self.canvas.pack(
            fill = "both",
            expand = True,
            padx = 14,
            pady = (0, 8)
        )

        self.help_lbl = tk.Label(
            self.frame,
            text = "",
            bg = self.colors["bg_surface"],
            fg = self.colors["fg_muted"],
            font = ("Segoe UI", 9)
        )
        self.help_lbl.pack(anchor = "w", padx = 14, pady = (0, 10))

        # Game State
        self._snake = []
        self._snake_dir = (1, 0)
        self._next_dir = (1, 0)
        self._food = (0, 0)
        self._score = 0
        self._paused = False
        self._game_over = False

        self._paddle_y = 140
        self._ai_y = 140
        self._ai_target_offset = 0.0
        self._ball = [310.0, 180.0, 4.5, 3.0]
        self._p_score = 0
        self._ai_score = 0

        self._breaker_paddle_x = 260.0
        self._breaker_ball = [310.0, 240.0, 3.8, -3.8]
        self._bricks = []
        self._breaker_score = 0

    def show(self):
        self._bind_keys()
        self.frame.pack(fill = "both", expand = True)
        try:
            self.parent.winfo_toplevel().focus_set()
        except tk.TclError:
            pass

    def hide(self):
        self.stop_loop()
        self._unbind_keys()
        self.active_game_id = None
        self.frame.pack_forget()

    def stop_loop(self):
        if self._after_id is not None:
            try:
                self.parent.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None

    def _bind_keys(self):
        root = self.parent.winfo_toplevel()
        if self._bound_root is root:
            return
        self._unbind_keys()
        self._bound_root = root
        root.bind("<KeyPress>", self._on_key_press)

    def _unbind_keys(self):
        if self._bound_root is not None:
            try:
                self._bound_root.unbind("<KeyPress>")
            except tk.TclError:
                pass
            self._bound_root = None

    def load_game(self, game_item : dict):
        self.stop_loop()
        game_id = game_item.get("id") or game_item.get("video_id") or "snake"
        self.active_game_id = game_id
        self.title_lbl.config(text = game_item.get("title", "Mini-Game"))
        self.help_lbl.config(text = game_item.get("controls", ""))
        self.show()

        if game_id == "pong":
            self._init_pong()
            self._tick_pong()
        elif game_id == "breaker":
            self._init_breaker()
            self._tick_breaker()
        else:
            self._init_snake()
            self._tick_snake()

    def _on_key_press(self, event):
        if self.active_game_id is None:
            return
        key = event.keysym.lower()

        if self.active_game_id == "snake":
            if key in ("up", "w") and self._snake_dir != (0, 1):
                self._next_dir = (0, -1)
            elif key in ("down", "s") and self._snake_dir != (0, -1):
                self._next_dir = (0, 1)
            elif key in ("left", "a") and self._snake_dir != (1, 0):
                self._next_dir = (-1, 0)
            elif key in ("right", "d") and self._snake_dir != (-1, 0):
                self._next_dir = (1, 0)
            elif key == "p" and not self._game_over:
                self._paused = not self._paused
            elif key == "r":
                self._init_snake()
                self._tick_snake()
        elif self.active_game_id == "pong":
            step = 30
            _, h = self._pong_dims()
            if not self._paused and not self._game_over:
                if key in ("up", "w"):
                    self._paddle_y = max(10, self._paddle_y - step)
                elif key in ("down", "s"):
                    self._paddle_y = min(h - 82, self._paddle_y + step)
            if key == "p" and not self._game_over:
                self._paused = not self._paused
            elif key == "r":
                self._init_pong()
                self._tick_pong()
        elif self.active_game_id == "breaker":
            step = 32
            w, _ = self._pong_dims()
            if not self._paused and not self._game_over:
                if key in ("left", "a"):
                    self._breaker_paddle_x = max(12, self._breaker_paddle_x - step)
                elif key in ("right", "d"):
                    self._breaker_paddle_x = min(w - 102, self._breaker_paddle_x + step)
            if key == "p" and not self._game_over:
                self._paused = not self._paused
            elif key == "r":
                self._init_breaker()
                self._tick_breaker()

    # Snake
    def _init_snake(self):
        self.stop_loop()
        self._snake = [(10, 8), (9, 8), (8, 8)]
        self._snake_dir = (1, 0)
        self._next_dir = (1, 0)
        self._score = 0
        self._paused = False
        self._game_over = False
        self._spawn_food()
        self.score_lbl.config(text = "Score: 0")

    def _spawn_food(self):
        cols = max((self.canvas.winfo_width() or 600) // 20, 15)
        rows = max((self.canvas.winfo_height() or 340) // 20, 10)
        occupied = set(self._snake)
        while True:
            pos = (random.randint(0, cols - 1), random.randint(0, rows - 1))
            if pos not in occupied:
                self._food = pos
                return

    def _tick_snake(self):
        if self.active_game_id != "snake":
            return

        self._after_id = None

        w = max(self.canvas.winfo_width(), 200)
        h = max(self.canvas.winfo_height(), 160)
        cell = 20
        cols = max(w // cell, 10)
        rows = max(h // cell, 8)

        if not self._paused and not self._game_over:
            self._snake_dir = self._next_dir
            hx, hy = self._snake[0]
            dx, dy = self._snake_dir
            nx, ny = hx + dx, hy + dy

            if nx < 0 or ny < 0 or nx >= cols or ny >= rows or (nx, ny) in self._snake:
                self._game_over = True
            else:
                self._snake.insert(0, (nx, ny))
                if (nx, ny) == self._food:
                    self._score += 10
                    self.score_lbl.config(text = f"Score: {self._score}")
                    self._spawn_food()
                else:
                    self._snake.pop()

        self._draw_snake(cell)
        if self.active_game_id == "snake":
            self._after_id = self.parent.after(120, self._tick_snake)

    def _draw_snake(self, cell : int):
        self.canvas.delete("all")
        fx, fy = self._food
        self.canvas.create_oval(
            fx * cell + 3,
            fy * cell + 3,
            (fx + 1) * cell - 3,
            (fy + 1) * cell - 3,
            fill = self.colors["accent_red"],
            outline = ""
        )
        for idx, (sx, sy) in enumerate(self._snake):
            color = self.colors["fg_primary"] if idx == 0 else "#9CA3AF"
            self.canvas.create_rectangle(
                sx * cell + 1,
                sy * cell + 1,
                (sx + 1) * cell - 1,
                (sy + 1) * cell - 1,
                fill = color,
                outline = ""
            )

        if self._paused or self._game_over:
            msg = "PAUSED — Press P" if self._paused else f"GAME OVER (Score: {self._score}) — Press R"
            w = self.canvas.winfo_width() or 600
            h = self.canvas.winfo_height() or 340
            self.canvas.create_text(
                w // 2,
                h // 2,
                text = msg,
                fill = self.colors["fg_primary"],
                font = ("Segoe UI", 14, "bold")
            )

    # Pong
    def _pong_dims(self):
        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()
        w = cw if cw and cw > 50 else 600
        h = ch if ch and ch > 50 else 340
        return w, h

    def _init_pong(self):
        self.stop_loop()
        w, h = self._pong_dims()
        paddle_h = 72
        self._paddle_y = max(10, (h - paddle_h) // 2)
        self._ai_y = max(10, (h - paddle_h) // 2)
        self._ai_target_offset = 0.0
        self._ball = [w / 2.0, h / 2.0, 4.5, 3.0]
        self._p_score = 0
        self._ai_score = 0
        self._paused = False
        self._game_over = False
        self.score_lbl.config(text = "You 0 - 0 CPU")
        self._draw_pong(w, h, 10, paddle_h, 7)

    def _tick_pong(self):
        if self.active_game_id != "pong":
            return

        self._after_id = None
        w, h = self._pong_dims()
        paddle_h = 72
        paddle_w = 10
        ball_r = 7

        self._paddle_y = max(10, min(h - paddle_h - 10, self._paddle_y))
        self._ai_y = max(10, min(h - paddle_h - 10, self._ai_y))

        if not self._paused and not self._game_over:
            bx, by, vx, vy = self._ball
            prev_vx = vx
            bx += vx
            by += vy

            if by - ball_r <= 0:
                by = ball_r
                vy = abs(vy)
            elif by + ball_r >= h:
                by = h - ball_r
                vy = -abs(vy)

            # Player Paddle (Left)
            if bx - ball_r <= 24 + paddle_w and self._paddle_y - 4 <= by <= self._paddle_y + paddle_h + 4:
                bx = 24 + paddle_w + ball_r
                offset_ratio = (by - (self._paddle_y + paddle_h / 2.0)) / (paddle_h / 2.0)
                vx = min(abs(vx) * 1.04, 7.5)
                vy = max(-6.5, min(6.5, vy + offset_ratio * 2.2))

            # AI Paddle (Right)
            ai_x = w - 24 - paddle_w
            if bx + ball_r >= ai_x and self._ai_y - 4 <= by <= self._ai_y + paddle_h + 4:
                bx = ai_x - ball_r
                offset_ratio = (by - (self._ai_y + paddle_h / 2.0)) / (paddle_h / 2.0)
                vx = -min(abs(vx) * 1.04, 7.5)
                vy = max(-6.5, min(6.5, vy + offset_ratio * 2.0))

            # Pick a slight target offset whenever the ball starts heading toward CPU
            if prev_vx <= 0 and vx > 0:
                self._ai_target_offset = random.uniform(-22.0, 22.0)

            if vx > 0:
                desired_y = by + self._ai_target_offset
                ai_center = self._ai_y + paddle_h / 2.0
                ai_speed = 2.8
                if ai_center < desired_y - 12:
                    self._ai_y = min(h - paddle_h - 10, self._ai_y + ai_speed)
                elif ai_center > desired_y + 12:
                    self._ai_y = max(10, self._ai_y - ai_speed)

            # Scoring
            if bx < 0:
                self._ai_score += 1
                self.score_lbl.config(text = f"You {self._p_score} - {self._ai_score} CPU")
                bx, by, vx, vy = w / 2.0, h / 2.0, 4.5, random.choice([-3.0, 3.0])
            elif bx > w:
                self._p_score += 1
                self.score_lbl.config(text = f"You {self._p_score} - {self._ai_score} CPU")
                bx, by, vx, vy = w / 2.0, h / 2.0, -4.5, random.choice([-3.0, 3.0])

            if self._p_score >= 7 or self._ai_score >= 7:
                self._game_over = True

            self._ball = [bx, by, vx, vy]

        self._draw_pong(w, h, paddle_w, paddle_h, ball_r)
        if self.active_game_id == "pong":
            self._after_id = self.parent.after(16, self._tick_pong)

    def _draw_pong(self, w : int, h : int, paddle_w : int, paddle_h : int, ball_r : int):
        self.canvas.delete("all")
        self.canvas.create_line(w // 2, 10, w // 2, h - 10, fill = self.colors["border"], dash = (4, 4))

        # Left & Right Paddles
        self.canvas.create_rectangle(
            24,
            self._paddle_y,
            24 + paddle_w,
            self._paddle_y + paddle_h,
            fill = self.colors["fg_primary"],
            outline = ""
        )
        ai_x = w - 24 - paddle_w
        self.canvas.create_rectangle(
            ai_x,
            self._ai_y,
            ai_x + paddle_w,
            self._ai_y + paddle_h,
            fill = self.colors["accent_red"],
            outline = ""
        )

        bx, by, _, _ = self._ball
        self.canvas.create_oval(
            bx - ball_r,
            by - ball_r,
            bx + ball_r,
            by + ball_r,
            fill = self.colors["fg_primary"],
            outline = ""
        )

        if self._paused or self._game_over:
            msg = "PAUSED — Press P" if self._paused else f"{'YOU WIN!' if self._p_score >= 7 else 'CPU WINS!'} — Press R to Play Again"
            self.canvas.create_text(
                w // 2,
                h // 2,
                text = msg,
                fill = self.colors["fg_primary"],
                font = ("Segoe UI", 14, "bold")
            )
    
    # Breaker
    def _init_breaker(self):
        self.stop_loop()
        w, h = self._pong_dims()
        paddle_w = 90
        self._breaker_paddle_x = (w - paddle_w) / 2.0
        self._breaker_ball = [w / 2.0, h - 60.0, 3.8, -3.8]
        self._breaker_score = 0
        self._paused = False
        self._game_over = False
        self.score_lbl.config(text = "Score: 0")

        cols = 8
        rows = 4
        margin_x = 24
        gap = 8
        top_y = 24
        brick_h = 18
        usable_w = max(w - margin_x * 2 - gap * (cols - 1), 160)
        brick_w = usable_w / cols

        row_colors = [
            self.colors["accent_red"],
            "#F97316",
            "#EAB308",
            self.colors["fg_primary"]
        ]

        self._bricks = []
        for r in range(rows):
            color = row_colors[r % len(row_colors)]
            for c in range(cols):
                x1 = margin_x + c * (brick_w + gap)
                y1 = top_y + r * (brick_h + gap)
                self._bricks.append([x1, y1, x1 + brick_w, y1 + brick_h, color])

        self._draw_breaker(w, h, paddle_w, 12, 7)

    def _tick_breaker(self):
        if self.active_game_id != "breaker":
            return

        self._after_id = None
        w, h = self._pong_dims()
        paddle_w = 90
        paddle_h = 12
        paddle_y = h - 32
        ball_r = 7

        self._breaker_paddle_x = max(12.0, min(w - paddle_w - 12.0, float(self._breaker_paddle_x)))

        if not self._paused and not self._game_over:
            bx, by, vx, vy = self._breaker_ball
            bx += vx
            by += vy

            if bx - ball_r <= 0:
                bx = ball_r
                vx = abs(vx)
            elif bx + ball_r >= w:
                bx = w - ball_r
                vx = -abs(vx)

            if by - ball_r <= 0:
                by = ball_r
                vy = abs(vy)

            # Paddle collision
            if (
                vy > 0
                and paddle_y <= by + ball_r <= paddle_y + paddle_h + abs(vy)
                and self._breaker_paddle_x - 4 <= bx <= self._breaker_paddle_x + paddle_w + 4
            ):
                by = paddle_y - ball_r
                offset_ratio = (bx - (self._breaker_paddle_x + paddle_w / 2.0)) / (paddle_w / 2.0)
                vx = max(-6.5, min(6.5, vx + offset_ratio * 2.2))
                vy = -abs(vy)

            # Brick collisions
            remaining = []
            hit_brick = False
            for brick in self._bricks:
                x1, y1, x2, y2, color = brick
                if not hit_brick and (bx + ball_r >= x1 and bx - ball_r <= x2 and by + ball_r >= y1 and by - ball_r <= y2):
                    hit_brick = True
                    self._breaker_score += 10
                    self.score_lbl.config(text = f"Score: {self._breaker_score}")
                    if abs(by - y1) <= abs(vy) + ball_r or abs(by - y2) <= abs(vy) + ball_r:
                        vy = -vy
                    else:
                        vx = -vx
                else:
                    remaining.append(brick)
            self._bricks = remaining

            if not self._bricks:
                self._game_over = True
            elif by - ball_r > h:
                self._game_over = True

            self._breaker_ball = [bx, by, vx, vy]

        self._draw_breaker(w, h, paddle_w, paddle_h, ball_r)
        if self.active_game_id == "breaker":
            self._after_id = self.parent.after(16, self._tick_breaker)

    def _draw_breaker(self, w : int, h : int, paddle_w : int, paddle_h : int, ball_r : int):
        self.canvas.delete("all")
        paddle_y = h - 32

        for x1, y1, x2, y2, color in self._bricks:
            self.canvas.create_rectangle(x1, y1, x2, y2, fill = color, outline = "")

        self.canvas.create_rectangle(
            self._breaker_paddle_x,
            paddle_y,
            self._breaker_paddle_x + paddle_w,
            paddle_y + paddle_h,
            fill = self.colors["fg_primary"],
            outline = ""
        )

        bx, by, _, _ = self._breaker_ball
        self.canvas.create_oval(
            bx - ball_r,
            by - ball_r,
            bx + ball_r,
            by + ball_r,
            fill = self.colors["fg_primary"],
            outline = ""
        )

        if self._paused or self._game_over:
            if self._paused:
                msg = "PAUSED — Press P"
            elif not self._bricks:
                msg = f"YOU CLEARED ALL BRICKS! (Score: {self._breaker_score}) — Press R"
            else:
                msg = f"GAME OVER (Score: {self._breaker_score}) — Press R"

            self.canvas.create_text(
                w // 2,
                h // 2 + 20,
                text = msg,
                fill = self.colors["fg_primary"],
                font = ("Segoe UI", 14, "bold")
            )
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Гонки на машинах (Tkinter + PIL)
- 6 видов машин
- 3 вида трасс
- 2 режима с ботами: Соревновательный (3 круга) и Обычный (1 круг)
- Процедурная графика (без внешних файлов картинок)
Управление: W/A/S/D или Стрелки
"""

import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageDraw, ImageTk
import math
import time

# ---------------------- Константы ----------------------
WIDTH, HEIGHT = 1100, 800
FPS = 60

# 6 видов машин
CAR_DESIGNS = [
    {"name": "Красный спорткар", "color": (231, 76, 60),   "accent": (192, 57, 43)},
    {"name": "Синий спорткар",   "color": (52, 152, 219),  "accent": (41, 128, 185)},
    {"name": "Зелёный спорткар", "color": (46, 204, 113),  "accent": (39, 174, 96)},
    {"name": "Жёлтый спорткар",  "color": (241, 196, 15),  "accent": (243, 156, 18)},
    {"name": "Фиолетовый спорткар","color": (155, 89, 182),"accent": (142, 68, 173)},
    {"name": "Оранжевый спорткар","color": (230, 126, 34), "accent": (211, 84, 0)},
]

# 3 трассы: трава, дорога, ширина маски, очки сцепления вне дороги, waypoints
TRACK_DESIGNS = [
    {
        "name": "Асфальтовый автодром",
        "grass": (58, 125, 68),
        "road": (74, 74, 74),
        "border": (255, 255, 255),
        "finish": (255, 215, 0),
        "offroad_grip": 0.65,
        "waypoints": [
            (560, 110), (680, 110), (820, 190), (920, 320), (920, 460),
            (860, 560), (700, 600), (540, 600), (400, 540), (300, 420),
            (300, 280), (400, 190),
        ],
    },
    {
        "name": "Грунтовая трасса",
        "grass": (139, 106, 74),
        "road": (160, 112, 64),
        "border": (210, 200, 180),
        "finish": (255, 215, 0),
        "offroad_grip": 0.45,
        "waypoints": [
            (520, 130), (700, 130), (860, 230), (940, 380), (910, 540),
            (740, 610), (540, 620), (340, 600), (220, 500), (180, 360),
            (240, 220), (380, 140),
        ],
    },
    {
        "name": "Ледяная трасса",
        "grass": (224, 240, 255),
        "road": (204, 230, 255),
        "border": (170, 200, 220),
        "finish": (255, 255, 255),
        "offroad_grip": 0.25,
        "waypoints": [
            (560, 200), (680, 200), (800, 280), (820, 400), (760, 510),
            (620, 540), (480, 510), (420, 400), (440, 280),
        ],
    },
]


def dist(p1, p2):
    return math.hypot(p1[0] - p2[0], p1[1] - p2[1])


# ---------------------- Графика машин ----------------------
def make_car_base(color, accent, size=(52, 90)):
    """Рисует спрайт машины (смотрит вверх) в PIL Image."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w, h = size

    # Кузов
    d.polygon(
        [
            (int(w * 0.18), int(h * 0.14)),
            (int(w * 0.82), int(h * 0.14)),
            (int(w * 0.90), int(h * 0.82)),
            (int(w * 0.10), int(h * 0.82)),
        ],
        fill=color,
        outline=accent,
        width=3,
    )
    # Кабина
    d.polygon(
        [
            (int(w * 0.30), int(h * 0.24)),
            (int(w * 0.70), int(h * 0.24)),
            (int(w * 0.74), int(h * 0.58)),
            (int(w * 0.26), int(h * 0.58)),
        ],
        fill=(190, 205, 215, 255),
        outline=accent,
        width=2,
    )
    # Колёса
    d.ellipse(
        [int(w * 0.06), int(h * 0.18), int(w * 0.26), int(h * 0.90)],
        fill=(30, 30, 30, 255),
        outline=(70, 70, 70, 255),
    )
    d.ellipse(
        [int(w * 0.74), int(h * 0.18), int(w * 0.94), int(h * 0.90)],
        fill=(30, 30, 30, 255),
        outline=(70, 70, 70, 255),
    )
    # Фары
    d.ellipse([int(w * 0.80), int(h * 0.30), int(w * 0.92), int(h * 0.40)],
              fill=(255, 255, 200, 255))
    d.ellipse([int(w * 0.08), int(h * 0.30), int(w * 0.20), int(h * 0.40)],
              fill=(255, 255, 200, 255))
    return img


def generate_car_sprites(color, accent, frames=36):
    """Генерирует спрайты машины под разными углами."""
    base = make_car_base(color, accent)
    sprites = []
    for i in range(frames):
        ang = i * (360.0 / frames)
        # rotate без expand, чтобы центр оставался на месте (anchor=CENTER в Tkinter)
        rot = base.rotate(-ang, resample=Image.BICUBIC)
        sprites.append(ImageTk.PhotoImage(rot))
    return sprites


# ---------------------- Графика трассы ----------------------
def make_track_image(kind, w, h):
    """Возвращает (изображение трассы, маска дорожного полотна)."""
    img = Image.new("RGB", (w, h), kind["grass"])
    mask = Image.new("L", (w, h), 0)  # 0 = трава, 255 = дорога
    d = ImageDraw.Draw(img)
    dm = ImageDraw.Draw(mask)

    pts = kind["waypoints"]
    for i in range(len(pts)):
        p1 = pts[i]
        p2 = pts[(i + 1) % len(pts)]
        # asphalt
        d.line([p1, p2], fill=kind["road"], width=62, joint="curve")
        d.line([p1, p2], fill=kind["border"], width=8, joint="curve")
        # маска slightly уже, чтобы за border не считалось за дорогу
        dm.line([p1, p2], fill=255, width=48, joint="curve")

    # Финишная черта (между последней и первой точкой)
    p1 = pts[-1]
    p2 = pts[0]
    mx = (p1[0] + p2[0]) / 2
    my = (p1[1] + p2[1]) / 2
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    if length > 0:
        px = -dy / length * 40
        py = dx / length * 40
        d.line([(mx + px, my + py), (mx - px, my - py)],
               fill=kind["finish"], width=12)
    return img, mask


# ---------------------- Игровая машина ----------------------
class Car:
    def __init__(self, x, y, sprites, name, player=False, bot=False,
                 aggression=1.0):
        self.x = float(x)
        self.y = float(y)
        # 0 градусов = смотреть вверх (North). По часовой стрелке увеличивается.
        self.angle = 90.0
        self.speed = 0.0
        self.sprites = sprites
        self.name = name
        self.player = player
        self.bot = bot
        self.aggression = aggression

        self.max_speed = 10.0
        self.accel = 0.18
        self.turn_speed = 3.6
        self.friction = 0.97

        self.lap = 1
        self.current_wp = 0
        self.total_laps = 3
        self.finished = False
        self.finish_time = None
        self.rank = 0

    def sprite_for_angle(self):
        idx = int((self.angle / 360.0) * len(self.sprites)) % len(self.sprites)
        return self.sprites[idx]

    def update(self, keys, track_mask, offroad_grip, waypoints):
        if self.finished:
            self.speed *= 0.92
            self._move()
            return

        if self.player:
            self._player_input(keys)
        else:
            self._bot_ai(waypoints)

        # Тормоз/задний ход только у игрока
        if (("down" in keys) or ("s" in keys)) and not self.bot:
            self.speed = max(self.speed - self.accel * 1.5, -self.max_speed * 0.5)

        # Рулевое управление зависит от скорости
        steer_factor = max(0.2, min(1.0, abs(self.speed) / self.max_speed))
        if (("left" in keys) or ("a" in keys)) and not self.bot:
            self.angle += self.turn_speed * steer_factor
        if (("right" in keys) or ("d" in keys)) and not self.bot:
            self.angle -= self.turn_speed * steer_factor

        # Трение
        self.speed *= self.friction

        # Сцепление вне дороги
        if not self._on_road(track_mask):
            self.speed *= offroad_grip

        self._move()
        self._update_waypoints(waypoints)

    def _player_input(self, keys):
        if ("up" in keys) or ("w" in keys):
            self.speed = min(self.speed + self.accel, self.max_speed)

    def _bot_ai(self, waypoints):
        tx, ty = waypoints[self.current_wp]
        target_angle = (math.degrees(math.atan2(tx - self.x, -(ty - self.y))) + 360) % 360
        diff = (target_angle - self.angle + 180) % 360 - 180

        if abs(diff) > 12:
            steer_dir = 1 if diff > 0 else -1
            self.angle += steer_dir * self.turn_speed * 0.75 * self.aggression
            self.speed *= 0.95
        else:
            self.speed = min(self.speed + self.accel * self.aggression,
                             self.max_speed * self.aggression)

    def _on_road(self, mask):
        pts = [
            (self.x, self.y),
            (self.x + 10, self.y),
            (self.x - 10, self.y),
            (self.x, self.y + 12),
            (self.x, self.y - 12),
        ]
        hits = 0
        for px, py in pts:
            try:
                if mask.getpixel((int(px), int(py))) > 128:
                    hits += 1
            except Exception:
                pass
        return hits >= 2

    def _move(self):
        rad = math.radians(self.angle)
        self.x += math.sin(rad) * self.speed
        self.y -= math.cos(rad) * self.speed

    def _update_waypoints(self, waypoints):
        if self.finished:
            return
        tx, ty = waypoints[self.current_wp]
        if dist((self.x, self.y), (tx, ty)) < 45:
            self.current_wp += 1
            if self.current_wp >= len(waypoints):
                self.current_wp = 0
                self.lap += 1
                if self.lap > self.total_laps:
                    self.finished = True
                    self.lap = self.total_laps
                    self.finish_time = time.time()


# ---------------------- Основная игра ----------------------
class RacingGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Гонки на машинах — Tkinter")
        self.root.geometry(f"{WIDTH}x{HEIGHT}")
        self.root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT,
                                highlightthickness=0, bg="#111111")
        self.canvas.pack()

        # Ресурсы
        self.car_sprites_list = [
            generate_car_sprites(c["color"], c["accent"]) for c in CAR_DESIGNS
        ]
        self.track_photos = {}
        self.track_masks = {}

        self.keys = set()
        self.root.bind("<KeyPress>", lambda e: self.keys.add(e.keysym.lower()))
        self.root.bind("<KeyRelease>", lambda e: self.keys.discard(e.keysym.lower()))

        self.state = "menu"
        self.selected_car = 0
        self.selected_track = 0
        self.mode = "competitive"  # competitive / regular

        self.build_menu()
        self.loop()

    # ---------- UI ----------
    def clear_ui(self):
        self.canvas.pack_forget()
        for widget in self.root.winfo_children():
            if widget is not self.canvas:
                widget.destroy()

    def build_menu(self):
        self.clear_ui()
        self.menu_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.menu_frame.place(relx=0.5, rely=0.45, anchor="center")

        tk.Label(self.menu_frame, text="ГОНКИ НА МАШИНАХ",
                 font=("Segoe UI", 28, "bold"), fg="#ffffff", bg="#1e1e1e").pack(pady=(0, 25))

        tk.Button(self.menu_frame, text="1. Соревновательный (3 круга)",
                  width=32, font=("Segoe UI", 12),
                  command=lambda: self.set_mode("competitive")).pack(pady=7)
        tk.Button(self.menu_frame, text="2. Обычный (1 круг)",
                  width=32, font=("Segoe UI", 12),
                  command=lambda: self.set_mode("regular")).pack(pady=7)
        tk.Button(self.menu_frame, text="Выход",
                  width=32, font=("Segoe UI", 12), command=self.root.quit).pack(pady=7)

        tk.Label(self.menu_frame, text="Управление: W/A/S/D или Стрелки",
                 font=("Segoe UI", 10), fg="#aaaaaa", bg="#1e1e1e").pack(pady=(30, 0))

    def set_mode(self, mode):
        self.mode = mode
        self.show_car_select()

    def show_car_select(self):
        self.clear_ui()
        self.menu_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.menu_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(self.menu_frame, text="Выберите машину",
                 font=("Segoe UI", 22, "bold"), fg="#fff", bg="#1e1e1e").pack(pady=12)

        btn_frame = tk.Frame(self.menu_frame, bg="#1e1e1e")
        btn_frame.pack()
        for i, cd in enumerate(CAR_DESIGNS):
            b = tk.Button(btn_frame, text=cd["name"], width=22,
                          font=("Segoe UI", 11),
                          command=lambda idx=i: self.select_car(idx))
            b.grid(row=i // 3, column=i % 3, padx=7, pady=7)

        tk.Button(self.menu_frame, text="Далее — трасса", width=24,
                  command=self.show_track_select).pack(pady=18)
        tk.Button(self.menu_frame, text="Назад", width=24,
                  command=self.build_menu).pack(pady=5)

    def select_car(self, idx):
        self.selected_car = idx
        messagebox.showinfo("Машина выбрана",
                            f"Выбрана: {CAR_DESIGNS[idx]['name']}")

    def show_track_select(self):
        self.clear_ui()
        self.menu_frame = tk.Frame(self.root, bg="#1e1e1e")
        self.menu_frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(self.menu_frame, text="Выберите трассу",
                 font=("Segoe UI", 22, "bold"), fg="#fff", bg="#1e1e1e").pack(pady=12)

        for i, td in enumerate(TRACK_DESIGNS):
            tk.Button(self.menu_frame, text=td["name"], width=34,
                      font=("Segoe UI", 11),
                      command=lambda idx=i: self.start_race(idx)).pack(pady=7)

        tk.Button(self.menu_frame, text="Назад", width=34,
                  command=self.show_car_select).pack(pady=14)

    # ---------- Гонка ----------
    def start_race(self, track_idx):
        self.selected_track = track_idx
        self.clear_ui()
        self.canvas.pack()
        self.state = "race"
        self.init_race()

    def init_race(self):
        td = TRACK_DESIGNS[self.selected_track]
        waypoints = td["waypoints"]

        # Стартовая позиция — первая точка, повёрнутая ко второй
        x1, y1 = waypoints[0]
        x2, y2 = waypoints[1]
        start_angle = (math.degrees(math.atan2(x2 - x1, -(y2 - y1))) + 360) % 360

        self.cars = []

        # Игрок
        p = Car(x1 - 40, y1 + 20,
                self.car_sprites_list[self.selected_car],
                "Игрок", player=True)
        p.angle = start_angle
        p.total_laps = 3 if self.mode == "competitive" else 1
        self.cars.append(p)

        # Боты
        aggression = 1.0 if self.mode == "competitive" else 0.65
        max_spd = 10.5 if self.mode == "competitive" else 8.0
        bot_names = ["Бот А", "Бот Б", "Бот В", "Бот Г", "Бот Д"]
        other_colors = [i for i in range(6) if i != self.selected_car]
        for i in range(5):
            ci = other_colors[i % len(other_colors)]
            bx = x1 - 60 - i * 24
            by = y1 + 40 + i * 16
            b = Car(bx, by, self.car_sprites_list[ci],
                    bot_names[i], bot=True, aggression=aggression)
            b.angle = start_angle
            b.max_speed = max_spd
            b.total_laps = p.total_laps
            self.cars.append(b)

        # Ресурсы трассы
        img, mask = make_track_image(td, WIDTH, HEIGHT)
        self.track_img = img
        self.track_photo = ImageTk.PhotoImage(img)
        self.track_mask = mask
        self.offroad_grip = td["offroad_grip"]
        self.waypoints = waypoints
        self.track_name = td["name"]
        self.race_start_time = time.time()

    # ---------- Игровой цикл ----------
    def loop(self):
        if self.state == "race":
            self.update_race()
            self.draw_race()
        elif self.state == "results":
            self.draw_results()
        self.root.after(max(10, 1000 // FPS), self.loop)

    def update_race(self):
        for car in self.cars:
            car.update(self.keys, self.track_mask, self.offroad_grip, self.waypoints)

        if all(c.finished for c in self.cars):
            self.finish_race()

    def finish_race(self):
        # Сортировка по времени финиша
        sorted_cars = sorted(self.cars, key=lambda c: c.finish_time or 9999)
        for pos, c in enumerate(sorted_cars, 1):
            c.rank = pos
        self.state = "results"
        self.canvas.pack()

    def draw_race(self):
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.track_photo, anchor=tk.NW)

        # Название трассы
        self.canvas.create_text(WIDTH // 2, 24, text=self.track_name,
                                fill="#ffffff", font=("Segoe UI", 16, "bold"))

        # Финишная метка
        pts = TRACK_DESIGNS[self.selected_track]["waypoints"]
        p1, p2 = pts[-1], pts[0]
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        self.canvas.create_text(mx, my - 26, text="ФИНИШ",
                                fill="#ffd700", font=("Segoe UI", 14, "bold"))

        # Машины (от дальних к ближним)
        for car in sorted(self.cars, key=lambda c: c.y):
            # Тень
            self.canvas.create_oval(car.x - 16, car.y + 14,
                                    car.x + 16, car.y + 24,
                                    fill="#000000", outline="")
            self.canvas.create_image(car.x, car.y, image=car.sprite_for_angle(),
                                     anchor=tk.CENTER)
            self.canvas.create_text(car.x, car.y - 42, text=car.name,
                                    fill="#fff", font=("Segoe UI", 10, "bold"))

        # HUD игрока
        pl = self.cars[0]
        if not pl.finished:
            speed_txt = f"Скорость: {abs(pl.speed):.1f}"
            lap_txt = f"Круг: {pl.lap}/{pl.total_laps}"
        else:
            speed_txt = "Скорость: 0.0"
            lap_txt = f"Круг: {pl.total_laps}/{pl.total_laps} — ФИНИШ!"
        self.canvas.create_text(25, 28, anchor=tk.NW, text=speed_txt,
                                fill="#00ff00", font=("Segoe UI", 14, "bold"))
        self.canvas.create_text(25, 54, anchor=tk.NW, text=lap_txt,
                                fill="#00ff00", font=("Segoe UI", 14, "bold"))

        mode_txt = "Соревнование" if self.mode == "competitive" else "Обычная гонка"
        self.canvas.create_text(WIDTH - 25, 28, anchor=tk.NE, text=mode_txt,
                                fill="#ffcc00", font=("Segoe UI", 12, "bold"))

    def draw_results(self):
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, image=self.track_photo, anchor=tk.NW)
        self.canvas.create_text(WIDTH // 2, 70, text="ГОНКА ЗАВЕРШЕНА",
                                fill="#fff", font=("Segoe UI", 28, "bold"))

        sorted_cars = sorted(self.cars, key=lambda c: c.finish_time or 9999)
        self.canvas.create_text(WIDTH // 2, 130, text="Итоговое положение:",
                                fill="#ffcc00", font=("Segoe UI", 16))

        y = 180
        medals = {1: "#ffd700", 2: "#c0c0c0", 3: "#cd7f32"}
        for pos, c in enumerate(sorted_cars, 1):
            color = medals.get(pos, "#ffffff")
            self.canvas.create_text(WIDTH // 2, y,
                                    text=f"{pos}-е место: {c.name}",
                                    fill=color, font=("Segoe UI", 16, "bold"))
            y += 42

        self.canvas.create_text(WIDTH // 2, y + 24,
                                text="Нажмите R для возврата в меню",
                                fill="#aaaaaa", font=("Segoe UI", 12))
        self.root.bind("<KeyPress-r>", lambda e: self.return_to_menu())
        self.root.bind("<KeyPress-R>", lambda e: self.return_to_menu())

    def return_to_menu(self):
        self.root.unbind("<KeyPress-r>")
        self.root.unbind("<KeyPress-R>")
        self.state = "menu"
        self.canvas.pack_forget()
        self.build_menu()


if __name__ == "__main__":
    root = tk.Tk()
    app = RacingGame(root)
    root.mainloop()

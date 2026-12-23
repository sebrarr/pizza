import json
import math
import random
import sys
from pathlib import Path
import pygame

# =====================================================================
# AYARLAR VE RENK PALETİ
# =====================================================================
BASE_DIR = Path(__file__).resolve().parent
SAVE_FILE = BASE_DIR / "save_data.json"

WIDTH = 1280
HEIGHT = 720
FPS = 60
TITLE = "İyi Pizza, Güzel Pizza"
ORDERS_PER_DAY = 3

CREAM = (255, 240, 213)         # #FFF0D5
WOOD = (112, 69, 47)            # #70452F
WOOD_DARK = (74, 44, 29)
WOOD_LIGHT = (146, 95, 66)
TOMATO = (217, 92, 69)          # #D95C45
MOZZARELLA = (245, 215, 122)    # #F5D77A
SAGE = (145, 168, 135)          # #91A887
OLIVE = (82, 102, 75)           # #52664B
PASTEL_ORANGE = (233, 166, 111) # #E9A66F
DARK_BROWN = (56, 37, 31)       # #38251F
WARM_WHITE = (255, 249, 238)
PROFIT_GREEN = (62, 148, 72)
LOSS_RED = (204, 62, 54)

PIZZA_CENTER = (640, 355)
PIZZA_RADIUS = 195

TOPPING_KEYS = ["sucuk", "mantar", "zeytin", "biber", "feslegen"]

INGREDIENT_COSTS = {
    "sos": 4,
    "peynir": 6,
    "sucuk": 8,
    "mantar": 5,
    "zeytin": 4,
    "biber": 4,
    "feslegen": 3,
}

INGREDIENT_NAMES = {
    "sos": "Domates Sosu",
    "peynir": "Mozzarella",
    "sucuk": "Sucuk",
    "mantar": "Mantar",
    "zeytin": "Siyah Zeytin",
    "biber": "Yeşil Biber",
    "feslegen": "Fesleğen",
}

INGREDIENT_GENITIVE = {
    "sucuk": "sucuklu",
    "mantar": "mantarlı",
    "zeytin": "zeytinli",
    "biber": "yeşil biberli",
    "feslegen": "fesleğenli",
}

INGREDIENT_WITHOUT = {
    "sucuk": "sucuksuz",
    "mantar": "mantarsız",
    "zeytin": "zeytinsiz",
    "biber": "bibersiz",
    "feslegen": "fesleğensiz",
}

FONT_CANDIDATES = ["Segoe UI", "Arial", "Calibri", "DejaVu Sans", "Tahoma"]

DEFAULT_SAVE = {
    "day": 1,
    "money": 120,
    "reputation": 100,
    "served_total": 0,
    "level": 1,
    "sound_volume": 0.6,
}


# =====================================================================
# KAYIT SİSTEMİ
# =====================================================================
def load_game() -> dict:
    if not SAVE_FILE.exists():
        return DEFAULT_SAVE.copy()
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = DEFAULT_SAVE.copy()
        merged.update(data)
        return merged
    except Exception:
        return DEFAULT_SAVE.copy()


def save_game(data: dict) -> None:
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# =====================================================================
# UI ELEMANLARI
# =====================================================================
def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in FONT_CANDIDATES:
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Button:
    def __init__(self, rect, text, bg_color=WOOD, hover_color=PASTEL_ORANGE, text_color=CREAM, font_size=26):
        self.base_rect = pygame.Rect(rect)
        self.text = text
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.font = get_font(font_size, bold=True)
        self.hover_progress = 0.0
        self.pressed = False

    def update(self, dt: float, mouse_pos: tuple):
        hovered = self.base_rect.collidepoint(mouse_pos)
        target = 1.0 if hovered else 0.0
        self.hover_progress += (target - self.hover_progress) * min(1.0, dt * 12)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.base_rect.collidepoint(event.pos):
                self.pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            was_pressed = self.pressed
            self.pressed = False
            if was_pressed and self.base_rect.collidepoint(event.pos):
                return True
        return False

    def draw(self, surface: pygame.Surface):
        lift = int(self.hover_progress * 3) - (2 if self.pressed else 0)
        rect = self.base_rect.move(0, -lift)

        shadow_rect = self.base_rect.move(0, 5)
        shadow_surf = pygame.Surface(shadow_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(shadow_surf, (40, 22, 14, 95), shadow_surf.get_rect(), border_radius=16)
        surface.blit(shadow_surf, shadow_rect.topleft)

        r = int(self.bg_color[0] + (self.hover_color[0] - self.bg_color[0]) * self.hover_progress)
        g = int(self.bg_color[1] + (self.hover_color[1] - self.bg_color[1]) * self.hover_progress)
        b = int(self.bg_color[2] + (self.hover_color[2] - self.bg_color[2]) * self.hover_progress)
        pygame.draw.rect(surface, (r, g, b), rect, border_radius=16)
        pygame.draw.rect(surface, WARM_WHITE, rect, width=2, border_radius=16)

        txt = self.font.render(self.text, True, self.text_color)
        surface.blit(txt, txt.get_rect(center=rect.center))


# =====================================================================
# PARÇACIK VE ANİMASYON SİSTEMİ
# =====================================================================
class Particle:
    def __init__(self, x, y, vx, vy, radius, color, life, fade=True, grow=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color
        self.life = life
        self.max_life = life
        self.fade = fade
        self.grow = grow

    def update(self, dt: float) -> bool:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.radius += self.grow * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface):
        ratio = max(0.0, self.life / self.max_life)
        alpha = int(255 * ratio) if self.fade else 255
        if len(self.color) == 4:
            alpha = int(self.color[3] * ratio)
        r = max(1, int(self.radius))
        s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (self.color[0], self.color[1], self.color[2], alpha), (r + 1, r + 1), r)
        surface.blit(s, (int(self.x - r), int(self.y - r)))


class FloatingText:
    def __init__(self, x, y, text, color, font, life=1.4):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.font = font
        self.life = life
        self.max_life = life

    def update(self, dt: float) -> bool:
        self.y -= 42 * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface: pygame.Surface):
        ratio = max(0.0, self.life / self.max_life)
        surf = self.font.render(self.text, True, self.color)
        surf.set_alpha(int(255 * ratio))
        surface.blit(surf, surf.get_rect(center=(int(self.x), int(self.y))))


class ParticleSystem:
    def __init__(self):
        self.particles = []
        self.texts = []

    def spawn_steam(self, x, y):
        self.particles.append(
            Particle(
                x + random.uniform(-14, 14),
                y,
                random.uniform(-12, 12),
                random.uniform(-55, -28),
                random.uniform(8, 16),
                (255, 248, 236, 120),
                random.uniform(1.4, 2.3),
                grow=10,
            )
        )

    def spawn_burst(self, x, y, color, count=10):
        for _ in range(count):
            angle = random.uniform(0, 6.28)
            speed = random.uniform(40, 140)
            vec = pygame.math.Vector2(1, 0).rotate_rad(angle)
            self.particles.append(
                Particle(
                    x, y, speed * vec.x, speed * vec.y,
                    random.uniform(3, 6), color, random.uniform(0.35, 0.75)
                )
            )

    def spawn_text(self, x, y, text, color, font):
        self.texts.append(FloatingText(x, y, text, color, font))

    def update(self, dt: float):
        self.particles = [p for p in self.particles if p.update(dt)]
        self.texts = [t for t in self.texts if t.update(dt)]

    def draw(self, surface: pygame.Surface):
        for p in self.particles:
            p.draw(surface)
        for t in self.texts:
            t.draw(surface)


# =====================================================================
# PROSEDÜREL ARKA PLAN VE MALZEME GÖRSELLERİ
# =====================================================================
def create_restaurant_bg() -> pygame.Surface:
    surf = pygame.Surface((WIDTH, HEIGHT))
    for y in range(HEIGHT):
        t = y / HEIGHT
        r = int(248 - 30 * t)
        g = int(226 - 48 * t)
        b = int(190 - 52 * t)
        pygame.draw.line(surf, (r, g, b), (0, y), (WIDTH, y))

    # Pencere (sağ üst - ortadaki başlık alanından uzak)
    win = pygame.Rect(910, 75, 290, 240)
    pygame.draw.rect(surf, (130, 178, 210), win, border_radius=12)
    pygame.draw.rect(surf, (255, 224, 170), (win.x, win.y + 140, win.w, 100), border_radius=8)
    pygame.draw.rect(surf, WOOD_DARK, win, width=10, border_radius=12)
    pygame.draw.line(surf, WOOD_DARK, (win.centerx, win.top), (win.centerx, win.bottom), 6)
    pygame.draw.line(surf, WOOD_DARK, (win.left, win.centery), (win.right, win.centery), 6)

    # Duvar rafları (sol - başlık kartıyla çakışmaz)
    pygame.draw.rect(surf, WOOD, (60, 175, 260, 18), border_radius=6)
    pygame.draw.rect(surf, WOOD_DARK, (60, 189, 260, 6), border_radius=3)
    for i, col in enumerate([TOMATO, OLIVE, PASTEL_ORANGE, MOZZARELLA]):
        pygame.draw.rect(surf, col, (86 + i * 56, 123, 32, 52), border_radius=8)
        pygame.draw.rect(surf, DARK_BROWN, (86 + i * 56, 123, 32, 52), 2, border_radius=8)

    # Dekoratif pizza tablosu (sağ alt duvar, raflardan ve başlıktan ayrı)
    frame = pygame.Rect(68, 255, 165, 125)
    pygame.draw.rect(surf, WOOD_DARK, frame, border_radius=10)
    pygame.draw.rect(surf, CREAM, frame.inflate(-14, -14), border_radius=6)
    pygame.draw.circle(surf, PASTEL_ORANGE, frame.center, 40)
    pygame.draw.circle(surf, TOMATO, frame.center, 32)
    pygame.draw.circle(surf, MOZZARELLA, frame.center, 27)
    for dx, dy in [(-10, -7), (10, -8), (0, 10)]:
        pygame.draw.circle(surf, TOMATO, (frame.centerx + dx, frame.centery + dy), 6)

    # Alt ahşap tezgâh
    pygame.draw.rect(surf, WOOD_LIGHT, (0, 440, WIDTH, 40))
    pygame.draw.rect(surf, WOOD, (0, 480, WIDTH, HEIGHT - 480))
    for x in range(0, WIDTH, 90):
        pygame.draw.line(surf, WOOD_DARK, (x, 480), (x, HEIGHT), 2)

    # Saksı bitkisi
    pygame.draw.rect(surf, TOMATO, (1140, 385, 64, 58), border_radius=10)
    for dx, dy in [(-16, -24), (0, -34), (18, -22)]:
        pygame.draw.ellipse(surf, SAGE, (1154 + dx, 345 + dy, 36, 48))
        pygame.draw.ellipse(surf, OLIVE, (1158 + dx, 350 + dy, 28, 38), 2)

    return surf


def create_kitchen_bg() -> pygame.Surface:
    surf = pygame.Surface((WIDTH, HEIGHT))
    surf.fill((236, 214, 182))
    for y in range(0, 260, 44):
        for x in range(0, WIDTH, 88):
            offset = 44 if (y // 44) % 2 else 0
            r = pygame.Rect(x - offset, y, 86, 42)
            pygame.draw.rect(surf, (248, 238, 220), r, border_radius=4)
            pygame.draw.rect(surf, (218, 196, 168), r, 1, border_radius=4)
    pygame.draw.rect(surf, (132, 86, 56), (0, 260, WIDTH, HEIGHT - 260))
    for _ in range(35):
        y = random.randint(265, HEIGHT - 5)
        pygame.draw.line(surf, (115, 72, 46), (0, y), (WIDTH, y), 1)
    pygame.draw.circle(surf, (80, 46, 28), (640, 362), 232)
    pygame.draw.circle(surf, (186, 134, 88), (640, 355), 228)
    pygame.draw.circle(surf, (166, 114, 70), (640, 355), 212, 4)
    return surf


def create_topping_surface(kind: str) -> pygame.Surface:
    s = pygame.Surface((46, 46), pygame.SRCALPHA)
    if kind == "sucuk":
        pygame.draw.circle(s, (186, 52, 42), (23, 23), 18)
        pygame.draw.circle(s, (145, 36, 28), (23, 23), 18, 2)
        for dx, dy in [(-6, -5), (7, -3), (-2, 8), (6, 7)]:
            pygame.draw.circle(s, (238, 168, 138), (23 + dx, 23 + dy), 3)
    elif kind == "mantar":
        pygame.draw.ellipse(s, (214, 198, 178), (9, 8, 28, 20))
        pygame.draw.rect(s, (200, 182, 160), (18, 22, 10, 16), border_radius=4)
        pygame.draw.ellipse(s, (130, 108, 92), (9, 8, 28, 20), 2)
    elif kind == "zeytin":
        pygame.draw.circle(s, (42, 42, 48), (23, 23), 11)
        pygame.draw.circle(s, (12, 12, 16), (23, 23), 5)
    elif kind == "biber":
        pygame.draw.arc(s, (72, 150, 68), (8, 8, 30, 30), 0.3, 4.8, 7)
    elif kind == "feslegen":
        pygame.draw.ellipse(s, (68, 132, 66), (10, 12, 26, 18))
        pygame.draw.line(s, (44, 92, 42), (12, 21), (34, 21), 2)
    return s


# =====================================================================
# SABİT VE PROFESYONEL ÇİZGİ DİZİ TARZI MÜŞTERİ KARAKTERİ
# =====================================================================
def _darken(color, amount=35):
    return (max(0, color[0] - amount), max(0, color[1] - amount), max(0, color[2] - amount))


def _lighten(color, amount=28):
    return (min(255, color[0] + amount), min(255, color[1] + amount), min(255, color[2] + amount))


class Customer:
    def __init__(self, order_data: dict):
        self.order = order_data
        self.x = -160.0
        self.target_x = 340.0
        self.y = 445.0
        self.breath_time = random.uniform(0, 6.28)
        self.blink_timer = random.uniform(2.0, 4.5)
        self.blinking = False
        self.patience = 1.0
        self.mood = "neutral"

        self.name = random.choice([
            "Deniz", "Elif", "Kerem", "Zeynep", "Arda", "Selin",
            "Mert", "Defne", "Kaan", "Ece", "Burak", "Aslı",
        ])

        self.skin = random.choice([
            (252, 222, 198), (242, 202, 172), (222, 176, 140), (192, 142, 108)
        ])
        self.hair = random.choice([
            (54, 34, 24), (118, 66, 36), (34, 34, 42), (194, 134, 62), (150, 58, 46), (86, 62, 48)
        ])
        self.shirt = random.choice([
            (114, 152, 128), (212, 92, 74), (88, 128, 168), (232, 164, 96), (146, 118, 168), (78, 106, 98)
        ])
        self.eye_color = random.choice([
            (62, 42, 28), (76, 118, 92), (72, 108, 148), (112, 74, 42)
        ])
        self.hair_style = random.choice(["bob", "long", "curly", "bun", "side"])
        self.outfit_style = random.choice(["sweater", "hoodie", "collar", "scarf"])
        self.has_glasses = random.choice([True, False, False])
        self.has_mustache = random.choice([True, False, False])
        self.has_earrings = random.choice([True, False])
        self.hat_style = random.choice([None, None, "beret", "beanie"])
        self.hat_color = random.choice([TOMATO, OLIVE, (112, 72, 96), DARK_BROWN])
        self.accent = random.choice([CREAM, MOZZARELLA, PASTEL_ORANGE])

    def update(self, dt: float, waiting: bool = False):
        self.x += (self.target_x - self.x) * min(1.0, dt * 5.0)
        self.breath_time += dt * 1.8
        self.blink_timer -= dt
        if self.blink_timer <= 0:
            self.blinking = not self.blinking
            self.blink_timer = 0.12 if self.blinking else random.uniform(2.6, 5.0)

        if waiting:
            self.patience = max(0.0, self.patience - dt * 0.011)
            if self.patience < 0.28:
                self.mood = "angry"
            elif self.patience < 0.58:
                self.mood = "impatient"

    def draw(self, surface: pygame.Surface):
        # Hacıyatmaz gibi sağa-sola sallanma yok; sadece çok hafif dikey nefes alma
        breath = math.sin(self.breath_time) * 1.2
        cx = int(self.x)
        cy = int(self.y)
        hx = cx
        hy = cy - 156 + int(breath)

        # Arka saç katmanı
        if self.hair_style == "long":
            pygame.draw.ellipse(surface, _darken(self.hair, 18), (hx - 66, hy - 54, 132, 165))
            pygame.draw.ellipse(surface, DARK_BROWN, (hx - 66, hy - 54, 132, 165), 3)
        elif self.hair_style == "bun":
            pygame.draw.circle(surface, self.hair, (hx, hy - 68), 25)
            pygame.draw.circle(surface, _lighten(self.hair, 24), (hx - 6, hy - 74), 9)
            pygame.draw.circle(surface, DARK_BROWN, (hx, hy - 68), 25, 3)

        # Doğal omuz ve gövde (tezgâh arkasında sabit duruş)
        torso_pts = [
            (cx - 86, cy + 2),
            (cx - 78, cy - 72 + int(breath)),
            (cx - 48, cy - 102 + int(breath)),
            (cx + 48, cy - 102 + int(breath)),
            (cx + 78, cy - 72 + int(breath)),
            (cx + 86, cy + 2),
        ]
        pygame.draw.polygon(surface, self.shirt, torso_pts)
        # Sol kol ve sağ kol ayrımı (omuz dikişleri)
        pygame.draw.line(surface, _darken(self.shirt, 32), (cx - 48, cy - 92 + int(breath)), (cx - 56, cy), 4)
        pygame.draw.line(surface, _darken(self.shirt, 32), (cx + 48, cy - 92 + int(breath)), (cx + 56, cy), 4)
        pygame.draw.polygon(surface, DARK_BROWN, torso_pts, 3)

        # Kıyafet detayı
        by = int(breath)
        if self.outfit_style == "collar":
            pygame.draw.polygon(surface, self.accent, [(cx - 26, cy - 102 + by), (cx, cy - 72 + by), (cx - 4, cy - 102 + by)])
            pygame.draw.polygon(surface, self.accent, [(cx + 26, cy - 102 + by), (cx, cy - 72 + by), (cx + 4, cy - 102 + by)])
            pygame.draw.polygon(surface, DARK_BROWN, [(cx - 26, cy - 102 + by), (cx, cy - 72 + by), (cx - 4, cy - 102 + by)], 2)
            pygame.draw.polygon(surface, DARK_BROWN, [(cx + 26, cy - 102 + by), (cx, cy - 72 + by), (cx + 4, cy - 102 + by)], 2)
        elif self.outfit_style == "hoodie":
            pygame.draw.line(surface, CREAM, (cx - 14, cy - 94 + by), (cx - 15, cy - 48 + by), 3)
            pygame.draw.line(surface, CREAM, (cx + 14, cy - 94 + by), (cx + 15, cy - 48 + by), 3)
            pygame.draw.circle(surface, CREAM, (cx - 15, cy - 46 + by), 4)
            pygame.draw.circle(surface, CREAM, (cx + 15, cy - 46 + by), 4)
        elif self.outfit_style == "scarf":
            pygame.draw.rect(surface, self.accent, (cx - 46, cy - 110 + by, 92, 26), border_radius=12)
            pygame.draw.rect(surface, DARK_BROWN, (cx - 46, cy - 110 + by, 92, 26), 2, border_radius=12)
            pygame.draw.rect(surface, self.accent, (cx + 12, cy - 88 + by, 22, 56), border_radius=6)
            pygame.draw.rect(surface, DARK_BROWN, (cx + 12, cy - 88 + by, 22, 56), 2, border_radius=6)

        # Boyun ve çene gölgesi
        pygame.draw.rect(surface, self.skin, (cx - 18, cy - 122 + by, 36, 30), border_radius=8)
        pygame.draw.rect(surface, _darken(self.skin, 28), (cx - 18, cy - 122 + by, 36, 12), border_radius=5)
        pygame.draw.line(surface, DARK_BROWN, (cx - 18, cy - 118 + by), (cx - 18, cy - 96 + by), 2)
        pygame.draw.line(surface, DARK_BROWN, (cx + 18, cy - 118 + by), (cx + 18, cy - 96 + by), 2)

        # Kulaklar ve küpe
        for side in (-1, 1):
            ex = hx + side * 56
            ey = hy + 6
            pygame.draw.circle(surface, self.skin, (ex, ey), 12)
            pygame.draw.circle(surface, _darken(self.skin, 24), (ex - side * 2, ey + 1), 5)
            pygame.draw.circle(surface, DARK_BROWN, (ex, ey), 12, 3)
            if self.has_earrings:
                pygame.draw.circle(surface, MOZZARELLA, (ex, ey + 13), 4)
                pygame.draw.circle(surface, DARK_BROWN, (ex, ey + 13), 4, 1)

        # Kafa
        head_rect = pygame.Rect(hx - 56, hy - 60, 112, 118)
        pygame.draw.ellipse(surface, self.skin, head_rect)
        pygame.draw.ellipse(surface, _lighten(self.skin, 16), (hx - 32, hy - 46, 32, 22))
        pygame.draw.arc(surface, _darken(self.skin, 24), head_rect.inflate(-10, -10), 3.6, 5.8, 5)
        pygame.draw.ellipse(surface, DARK_BROWN, head_rect, 3)

        # Yanak allığı
        blush = pygame.Surface((28, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(blush, (240, 120, 112, 105), blush.get_rect())
        surface.blit(blush, (hx - 44, hy + 10))
        surface.blit(blush, (hx + 16, hy + 10))

        # Saç (ön katman)
        if self.hair_style == "curly":
            for dx, dy, r in [(-45, -26, 19), (-26, -47, 21), (0, -52, 22), (26, -47, 21), (45, -26, 19)]:
                pygame.draw.circle(surface, self.hair, (hx + dx, hy + dy), r)
                pygame.draw.circle(surface, _lighten(self.hair, 24), (hx + dx - 5, hy + dy - 5), r // 3)
        elif self.hair_style == "bob":
            pygame.draw.arc(surface, self.hair, (hx - 60, hy - 64, 120, 94), 0.1, 3.04, 26)
            pygame.draw.ellipse(surface, self.hair, (hx - 62, hy - 26, 22, 60))
            pygame.draw.ellipse(surface, self.hair, (hx + 40, hy - 26, 22, 60))
            pygame.draw.ellipse(surface, _lighten(self.hair, 22), (hx - 26, hy - 52, 32, 10))
        elif self.hair_style == "side":
            pygame.draw.arc(surface, self.hair, (hx - 58, hy - 66, 116, 80), 0.05, 3.08, 22)
            pygame.draw.polygon(surface, self.hair, [(hx - 52, hy - 26), (hx - 6, hy - 56), (hx + 32, hy - 34), (hx - 14, hy - 18)])
            pygame.draw.ellipse(surface, _lighten(self.hair, 26), (hx - 18, hy - 50, 30, 9))
        else:
            pygame.draw.arc(surface, self.hair, (hx - 58, hy - 64, 116, 80), 0.1, 3.04, 24)
            pygame.draw.ellipse(surface, _lighten(self.hair, 24), (hx - 24, hy - 52, 34, 10))

        # Şapka / Bere
        if self.hat_style == "beret":
            pygame.draw.ellipse(surface, self.hat_color, (hx - 62, hy - 72, 124, 36))
            pygame.draw.circle(surface, _darken(self.hat_color, 20), (hx, hy - 72), 6)
            pygame.draw.ellipse(surface, DARK_BROWN, (hx - 62, hy - 72, 124, 36), 3)
        elif self.hat_style == "beanie":
            pygame.draw.arc(surface, self.hat_color, (hx - 56, hy - 92, 112, 86), 0.0, 3.14, 32)
            pygame.draw.rect(surface, _darken(self.hat_color, 18), (hx - 56, hy - 50, 112, 18), border_radius=8)
            pygame.draw.rect(surface, DARK_BROWN, (hx - 56, hy - 50, 112, 18), 2, border_radius=8)

        # Kaşlar
        for side, ex in ((-1, hx - 21), (1, hx + 21)):
            if self.mood == "angry":
                pygame.draw.line(surface, DARK_BROWN, (ex - 10, hy - 22 - 4 * side), (ex + 10, hy - 22 + 4 * side), 3)
            elif self.mood == "impatient":
                pygame.draw.line(surface, DARK_BROWN, (ex - 9, hy - 21), (ex + 9, hy - 21), 3)
            elif self.mood == "happy":
                pygame.draw.arc(surface, DARK_BROWN, (ex - 11, hy - 29, 22, 12), 0.2, 2.9, 3)
            else:
                pygame.draw.arc(surface, DARK_BROWN, (ex - 10, hy - 27, 20, 11), 0.2, 2.9, 3)

        # Gözler
        for ex in (hx - 21, hx + 21):
            if self.blinking:
                pygame.draw.arc(surface, DARK_BROWN, (ex - 10, hy - 12, 20, 10), 3.3, 6.1, 3)
            else:
                pygame.draw.ellipse(surface, WARM_WHITE, (ex - 11, hy - 13, 22, 24))
                pygame.draw.ellipse(surface, DARK_BROWN, (ex - 11, hy - 13, 22, 24), 2)
                pygame.draw.circle(surface, self.eye_color, (ex, hy), 7)
                pygame.draw.circle(surface, (28, 18, 14), (ex, hy), 4)
                pygame.draw.circle(surface, (255, 255, 255), (ex - 3, hy - 3), 2)
                pygame.draw.circle(surface, (255, 255, 255), (ex + 2, hy + 2), 1)

        # Gözlük
        if self.has_glasses:
            pygame.draw.circle(surface, DARK_BROWN, (hx - 21, hy), 15, 2)
            pygame.draw.circle(surface, DARK_BROWN, (hx + 21, hy), 15, 2)
            pygame.draw.line(surface, DARK_BROWN, (hx - 6, hy - 2), (hx + 6, hy - 2), 2)

        # Burun
        pygame.draw.arc(surface, DARK_BROWN, (hx - 6, hy + 8, 12, 12), 3.8, 6.1, 2)

        # Bıyık
        if self.has_mustache:
            pygame.draw.ellipse(surface, self.hair, (hx - 22, hy + 20, 22, 11))
            pygame.draw.ellipse(surface, self.hair, (hx, hy + 20, 22, 11))

        # Ağız
        if self.mood == "happy":
            pygame.draw.arc(surface, DARK_BROWN, (hx - 17, hy + 18, 34, 24), 3.15, 6.25, 3)
            pygame.draw.line(surface, DARK_BROWN, (hx - 15, hy + 30), (hx + 15, hy + 30), 2)
        elif self.mood == "angry":
            pygame.draw.arc(surface, DARK_BROWN, (hx - 15, hy + 32, 30, 16), 0.2, 2.9, 3)
        elif self.mood == "impatient":
            pygame.draw.line(surface, DARK_BROWN, (hx - 13, hy + 32), (hx + 13, hy + 32), 3)
        else:
            pygame.draw.arc(surface, DARK_BROWN, (hx - 14, hy + 22, 28, 14), 3.3, 6.1, 3)


# =====================================================================
# DİNAMİK SİPARİŞ ÜRETİCİ (HER OYUNDA FARKLI)
# =====================================================================
def generate_random_order() -> dict:
    order_type = random.choice(["classic", "half_half", "no_topping", "cheese_only"])
    slices = random.choice([4, 6, 8])
    required = []
    forbidden = []
    left_only = []
    right_only = []

    if order_type == "cheese_only":
        forbidden = ["sucuk", "mantar", "zeytin", "biber"]
        base_price = 55
        intros = [
            f"Bugün canım bol peynirli, sade ve nefis bir pizza çekti. {slices} dilim olsun!",
            f"Sadece sos ve bol mozzarella istiyorum, başka hiçbir şey koyma. {slices} dilim yeter.",
        ]
        text = random.choice(intros)
        clarify = f"Domates sosu ve bol mozzarella. Ekstra malzeme yok. {slices} dilim."

    elif order_type == "half_half":
        left_k, right_k = random.sample(["sucuk", "mantar", "zeytin", "biber"], 2)
        left_only = [left_k]
        right_only = [right_k]
        extra = random.choice([True, False])
        if extra:
            required = ["feslegen"]
            extra_txt = " Üstüne biraz fesleğen de serpersen harika olur."
            extra_cl = " Tüm pizzaya fesleğen."
        else:
            extra_txt = ""
            extra_cl = ""
        base_price = 85 + (10 if extra else 0)
        text = (
            f"Bir yarısı {INGREDIENT_GENITIVE[left_k]}, diğer yarısı "
            f"{INGREDIENT_GENITIVE[right_k]} olsun.{extra_txt} {slices} dilim keser misin?"
        )
        clarify = (
            f"Sos, peynir; sol yarıya {INGREDIENT_NAMES[left_k]}, sağ yarıya "
            f"{INGREDIENT_NAMES[right_k]}.{extra_cl} {slices} dilim."
        )

    elif order_type == "no_topping":
        req_k = random.sample(["sucuk", "mantar", "zeytin", "biber"], random.choice([1, 2]))
        remaining = [k for k in TOPPING_KEYS if k not in req_k]
        forb_k = random.choice(remaining)
        required = req_k
        forbidden = [forb_k]
        req_str = " ve ".join(INGREDIENT_GENITIVE[k] for k in req_k)
        base_price = 70 + 12 * len(req_k)
        text = f"Bana {req_str} ama {INGREDIENT_WITHOUT[forb_k]} sıcak bir pizza hazırlar mısın? {slices} dilim!"
        clarify = (
            f"Sos, peynir, {', '.join(INGREDIENT_NAMES[k] for k in req_k)}. "
            f"{INGREDIENT_NAMES[forb_k]} kesinlikle yok. {slices} dilim."
        )

    else:
        req_k = random.sample(TOPPING_KEYS, random.choice([2, 3]))
        required = req_k
        req_str = ", ".join(INGREDIENT_GENITIVE[k] for k in req_k[:-1]) + f" ve {INGREDIENT_GENITIVE[req_k[-1]]}"
        base_price = 75 + 10 * len(req_k)
        text = f"Şefim, {req_str} güzel bir pizza alabilir miyim? {slices} dilim lütfen!"
        clarify = f"Sos, peynir ve {', '.join(INGREDIENT_NAMES[k] for k in req_k)}. {slices} dilim."

    return {
        "text": text,
        "clarify": clarify,
        "required": required,
        "forbidden": forbidden,
        "left_only": left_only,
        "right_only": right_only,
        "slices": slices,
        "base_price": base_price,
    }


def evaluate_pizza(order: dict, pizza, bake_level: str, cut_slices: int) -> tuple[int, str]:
    score = 100
    notes = []

    if pizza.sauce_coverage < 0.25:
        score -= 22
        notes.append("Sosu biraz az olmuş.")
    if pizza.cheese_coverage < 0.25:
        score -= 22
        notes.append("Peyniri az koymuşsun.")

    present = set(t["kind"] for t in pizza.toppings)
    for req in order["required"]:
        if req not in present:
            score -= 20
            notes.append(f"{INGREDIENT_NAMES.get(req, req)} eksik kalmış.")

    for forb in order["forbidden"]:
        if forb in present:
            score -= 22
            notes.append(f"İstemediğim {INGREDIENT_NAMES.get(forb, forb)} konmuş!")

    if order["left_only"]:
        left_kinds = set(t["kind"] for t in pizza.toppings if t["x"] < pizza.center[0])
        for k in order["left_only"]:
            if k not in left_kinds:
                score -= 12

    if order["right_only"]:
        right_kinds = set(t["kind"] for t in pizza.toppings if t["x"] >= pizza.center[0])
        for k in order["right_only"]:
            if k not in right_kinds:
                score -= 12

    if bake_level == "Az Pişti":
        score -= 18
        notes.append("Biraz daha pişmeliydi.")
    elif bake_level == "Fazla Pişti":
        score -= 10
        notes.append("Biraz fazla kızarmış.")
    elif bake_level == "Yandı":
        score -= 35
        notes.append("Eyvah, pizza yanmış!")

    if cut_slices != order["slices"]:
        score -= 8
        notes.append(f"{order['slices']} dilim istemiştim.")

    score = max(0, min(100, score))
    if score >= 85:
        msg = "Harika olmuş! Tam istediğim gibi, eline sağlık!"
    elif score >= 60:
        msg = "Fena değil, teşekkürler. " + (" ".join(notes[:1]))
    else:
        msg = "Üzgünüm, pek istediğim gibi olmadı. " + (" ".join(notes[:2]))
    return score, msg


def get_bake_status(progress: float) -> tuple[str, tuple[int, int, int]]:
    if progress < 0.35:
        return "Az Pişti", (235, 192, 92)
    if progress < 0.72:
        return "Güzel Pişti!", (118, 198, 112)
    if progress < 0.90:
        return "Fazla Pişti", (238, 136, 72)
    return "Yandı!", (214, 68, 58)


# =====================================================================
# PİZZA MODELİ
# =====================================================================
class Pizza:
    def __init__(self):
        self.center = PIZZA_CENTER
        self.radius = PIZZA_RADIUS
        self.sauce_points = []
        self.cheese_points = []
        self.toppings = []
        self.topping_cache = {k: create_topping_surface(k) for k in TOPPING_KEYS}
        self.bake_progress = 0.0
        self.total_cost = 0

    def reset(self):
        self.sauce_points.clear()
        self.cheese_points.clear()
        self.toppings.clear()
        self.bake_progress = 0.0
        self.total_cost = 0

    @property
    def sauce_coverage(self) -> float:
        return min(1.0, len(self.sauce_points) / 95.0)

    @property
    def cheese_coverage(self) -> float:
        return min(1.0, len(self.cheese_points) / 100.0)

    def inside(self, x, y, margin=18) -> bool:
        return math.hypot(x - self.center[0], y - self.center[1]) <= (self.radius - margin)

    def add_sauce(self, x, y):
        if self.inside(x, y, 22):
            self.sauce_points.append((x, y, random.randint(18, 28)))
            if len(self.sauce_points) % 15 == 1:
                self.total_cost += INGREDIENT_COSTS["sos"]
            return True
        return False

    def add_cheese(self, x, y):
        if self.inside(x, y, 22):
            for _ in range(3):
                self.cheese_points.append((
                    x + random.uniform(-14, 14),
                    y + random.uniform(-14, 14),
                    random.uniform(0, 180),
                ))
            if len(self.cheese_points) % 25 == 3:
                self.total_cost += INGREDIENT_COSTS["peynir"]
            return True
        return False

    def add_topping(self, kind: str, x: float, y: float) -> bool:
        if self.inside(x, y, 26) and kind in self.topping_cache:
            self.toppings.append({
                "kind": kind,
                "x": x,
                "y": y,
                "angle": random.uniform(0, 360),
                "scale": 0.1,
                "target_scale": random.uniform(0.92, 1.08),
            })
            self.total_cost += INGREDIENT_COSTS[kind]
            return True
        return False

    def undo(self):
        if self.toppings:
            self.toppings.pop()

    def update(self, dt: float):
        for t in self.toppings:
            t["scale"] += (t["target_scale"] - t["scale"]) * min(1.0, dt * 14)

    def draw(self, surface: pygame.Surface, center=None, scale=1.0):
        cx, cy = center if center else self.center
        r = int(self.radius * scale)

        b = min(1.0, self.bake_progress)
        crust = (int(238 - 95 * b), int(206 - 122 * b), int(154 - 110 * b))
        inner = (int(248 - 55 * b), int(224 - 72 * b), int(176 - 70 * b))

        pygame.draw.circle(surface, crust, (cx, cy), r)
        pygame.draw.circle(surface, inner, (cx, cy), int(r * 0.86))

        for sx, sy, sr in self.sauce_points:
            px = int(cx + (sx - self.center[0]) * scale)
            py = int(cy + (sy - self.center[1]) * scale)
            pygame.draw.circle(surface, TOMATO, (px, py), max(2, int(sr * scale)))

        for chx, chy, _ in self.cheese_points:
            px = int(cx + (chx - self.center[0]) * scale)
            py = int(cy + (chy - self.center[1]) * scale)
            pygame.draw.rect(surface, MOZZARELLA, (px - 6, py - 3, max(4, int(13 * scale)), max(3, int(6 * scale))), border_radius=2)

        for t in self.toppings:
            img = self.topping_cache[t["kind"]]
            sc = t["scale"] * scale
            rotated = pygame.transform.rotozoom(img, t["angle"], sc)
            px = int(cx + (t["x"] - self.center[0]) * scale)
            py = int(cy + (t["y"] - self.center[1]) * scale)
            surface.blit(rotated, rotated.get_rect(center=(px, py)))


# =====================================================================
# ANA OYUN DÖNGÜSÜ
# =====================================================================
class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.save_data = load_game()

        self.font_title = get_font(50, bold=True)
        self.font_sub = get_font(23, bold=True)
        self.font_body = get_font(22)
        self.font_small = get_font(18, bold=True)

        self.bg_restaurant = create_restaurant_bg()
        self.bg_kitchen = create_kitchen_bg()
        self.particles = ParticleSystem()
        self.pizza = Pizza()
        self.customer = None
        self.state = "MENU"

        self.selected_tool = "sos"
        self.bake_level = "Az Pişti"
        self.cut_slices = 6
        self.result_score = 0
        self.result_msg = ""
        self.day_orders_done = 0
        self.day_revenue = 0
        self.day_tips = 0
        self.day_cost = 0
        self.steam_timer = 0.0
        self.dialogue_text = ""
        self.dialogue_shown = 0.0
        self.show_recipe = False

        # Ana Menü
        self.btn_new = Button((490, 315, 300, 62), "Yeni Oyun", bg_color=TOMATO)
        self.btn_continue = Button((490, 395, 300, 62), "Oyuna Devam Et", bg_color=SAGE)
        self.btn_quit = Button((490, 475, 300, 62), "Oyundan Çık", bg_color=WOOD)

        # Ortak üst butonlar
        self.btn_home = Button((25, 18, 138, 44), "Ana Menü", bg_color=WOOD_DARK, font_size=18)
        self.btn_recipe = Button((175, 18, 165, 44), "Sipariş / Reçete", bg_color=PASTEL_ORANGE, font_size=17)

        # Sipariş Ekranı
        self.btn_accept = Button((660, 360, 180, 56), "Tamam!", bg_color=SAGE)
        self.btn_what = Button((860, 360, 160, 56), "Ne?", bg_color=PASTEL_ORANGE)

        # Mutfak
        self.tool_buttons = {}
        tools = ["sos", "peynir", "sucuk", "mantar", "zeytin", "biber", "feslegen"]
        for i, t in enumerate(tools):
            self.tool_buttons[t] = Button(
                (115 + i * 152, 625, 140, 58),
                INGREDIENT_NAMES[t],
                bg_color=WOOD,
                font_size=17,
            )
        self.btn_undo = Button((25, 76, 138, 44), "Geri Al", bg_color=PASTEL_ORANGE, font_size=19)
        self.btn_to_oven = Button((1020, 20, 230, 52), "Fırına Gönder →", bg_color=TOMATO, font_size=21)

        # Fırın
        self.btn_take_out = Button((520, 620, 240, 58), "Fırından Çıkar", bg_color=SAGE)

        # Kesme
        self.btn_cut_4 = Button((380, 600, 120, 54), "4 Dilim", bg_color=WOOD, font_size=20)
        self.btn_cut_6 = Button((520, 600, 120, 54), "6 Dilim", bg_color=WOOD, font_size=20)
        self.btn_cut_8 = Button((660, 600, 120, 54), "8 Dilim", bg_color=WOOD, font_size=20)
        self.btn_deliver = Button((820, 595, 210, 62), "Teslim Et!", bg_color=TOMATO)

        # Sonuç ve Gün Sonu
        self.btn_next_customer = Button((510, 500, 260, 60), "Devam Et", bg_color=SAGE)
        self.btn_next_day = Button((500, 525, 280, 62), "Yeni Güne Başla →", bg_color=TOMATO)

    def reset_day_stats(self):
        self.day_orders_done = 0
        self.day_revenue = 0
        self.day_tips = 0
        self.day_cost = 0

    def start_new_customer(self):
        self.pizza.reset()
        order = generate_random_order()
        self.customer = Customer(order)
        self.dialogue_text = order["text"]
        self.dialogue_shown = 0.0
        self.cut_slices = 6
        self.bake_level = "Az Pişti"
        self.show_recipe = False
        self.state = "COUNTER"

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    save_game(self.save_data)
                    pygame.quit()
                    sys.exit()
                self.handle_event(event)

            self.update(dt, mouse_pos)
            self.draw()
            pygame.display.flip()

    def handle_event(self, event):
        if self.state == "MENU":
            if self.btn_new.handle_event(event):
                self.save_data["day"] = 1
                self.save_data["money"] = 120
                self.reset_day_stats()
                self.start_new_customer()
            elif self.btn_continue.handle_event(event):
                self.reset_day_stats()
                self.start_new_customer()
            elif self.btn_quit.handle_event(event):
                save_game(self.save_data)
                pygame.quit()
                sys.exit()
            return

        if self.btn_home.handle_event(event):
            save_game(self.save_data)
            self.show_recipe = False
            self.state = "MENU"
            return

        if self.state in ("KITCHEN", "OVEN", "CUTTING"):
            if self.btn_recipe.handle_event(event):
                self.show_recipe = not self.show_recipe
                return

        if self.state == "COUNTER":
            if self.btn_accept.handle_event(event):
                self.state = "KITCHEN"
            elif self.btn_what.handle_event(event):
                self.dialogue_text = self.customer.order["clarify"]
                self.dialogue_shown = 0.0

        elif self.state == "KITCHEN":
            for name, btn in self.tool_buttons.items():
                if btn.handle_event(event):
                    self.selected_tool = name
            if self.btn_undo.handle_event(event):
                self.pizza.undo()
            if self.btn_to_oven.handle_event(event):
                self.state = "OVEN"
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self.show_recipe and self.selected_tool in TOPPING_KEYS:
                    if self.pizza.add_topping(self.selected_tool, *event.pos):
                        self.particles.spawn_burst(event.pos[0], event.pos[1], PASTEL_ORANGE, 6)

        elif self.state == "OVEN":
            if self.btn_take_out.handle_event(event):
                label, _ = get_bake_status(self.pizza.bake_progress)
                self.bake_level = label.replace("!", "")
                self.state = "CUTTING"

        elif self.state == "CUTTING":
            if self.btn_cut_4.handle_event(event):
                self.cut_slices = 4
            elif self.btn_cut_6.handle_event(event):
                self.cut_slices = 6
            elif self.btn_cut_8.handle_event(event):
                self.cut_slices = 8
            elif self.btn_deliver.handle_event(event):
                score, msg = evaluate_pizza(self.customer.order, self.pizza, self.bake_level, self.cut_slices)
                self.result_score = score
                self.result_msg = msg
                earned = int(self.customer.order["base_price"] * (score / 100.0))
                tip = int(20 * (score / 100.0)) if score >= 70 else 0
                cost = self.pizza.total_cost
                net = earned + tip - cost

                self.day_revenue += earned
                self.day_tips += tip
                self.day_cost += cost
                self.save_data["money"] += net
                self.save_data["served_total"] += 1
                self.day_orders_done += 1
                save_game(self.save_data)

                self.particles.spawn_text(640, 260, f"+₺{earned + tip}", PROFIT_GREEN, self.font_title)
                self.show_recipe = False
                self.state = "RESULT"

        elif self.state == "RESULT":
            if self.btn_next_customer.handle_event(event):
                if self.day_orders_done >= ORDERS_PER_DAY:
                    self.state = "DAY_END"
                else:
                    self.start_new_customer()

        elif self.state == "DAY_END":
            if self.btn_next_day.handle_event(event):
                self.save_data["day"] += 1
                self.reset_day_stats()
                save_game(self.save_data)
                self.start_new_customer()

    def update(self, dt, mouse_pos):
        self.particles.update(dt)
        self.steam_timer += dt

        if self.state == "MENU":
            self.btn_new.update(dt, mouse_pos)
            self.btn_continue.update(dt, mouse_pos)
            self.btn_quit.update(dt, mouse_pos)
            if self.steam_timer > 0.38:
                self.steam_timer = 0.0
                self.particles.spawn_steam(150, 285)
            return

        self.btn_home.update(dt, mouse_pos)
        if self.state in ("KITCHEN", "OVEN", "CUTTING"):
            self.btn_recipe.update(dt, mouse_pos)

        if self.state == "COUNTER":
            if self.customer:
                self.customer.update(dt, waiting=True)
            self.dialogue_shown = min(len(self.dialogue_text), self.dialogue_shown + dt * 36)
            self.btn_accept.update(dt, mouse_pos)
            self.btn_what.update(dt, mouse_pos)

        elif self.state == "KITCHEN":
            self.pizza.update(dt)
            for btn in self.tool_buttons.values():
                btn.update(dt, mouse_pos)
            self.btn_undo.update(dt, mouse_pos)
            self.btn_to_oven.update(dt, mouse_pos)
            if pygame.mouse.get_pressed()[0] and not self.show_recipe:
                if self.selected_tool == "sos":
                    self.pizza.add_sauce(*mouse_pos)
                elif self.selected_tool == "peynir":
                    self.pizza.add_cheese(*mouse_pos)

        elif self.state == "OVEN":
            self.pizza.bake_progress = min(1.0, self.pizza.bake_progress + dt * 0.13)
            self.btn_take_out.update(dt, mouse_pos)
            if self.steam_timer > 0.16:
                self.steam_timer = 0.0
                self.particles.spawn_steam(640, 290)

        elif self.state == "CUTTING":
            self.btn_cut_4.update(dt, mouse_pos)
            self.btn_cut_6.update(dt, mouse_pos)
            self.btn_cut_8.update(dt, mouse_pos)
            self.btn_deliver.update(dt, mouse_pos)

        elif self.state == "RESULT":
            self.btn_next_customer.update(dt, mouse_pos)

        elif self.state == "DAY_END":
            self.btn_next_day.update(dt, mouse_pos)

    def draw(self):
        if self.state == "MENU":
            self.screen.blit(self.bg_restaurant, (0, 0))
            # Temiz başlık kartı (hiçbir resmin üstüne binmez)
            banner = pygame.Rect(340, 120, 600, 150)
            banner_surf = pygame.Surface(banner.size, pygame.SRCALPHA)
            pygame.draw.rect(banner_surf, (255, 244, 224, 238), banner_surf.get_rect(), border_radius=26)
            pygame.draw.rect(banner_surf, WOOD_DARK, banner_surf.get_rect(), 4, border_radius=26)
            self.screen.blit(banner_surf, banner.topleft)

            title = self.font_title.render("İyi Pizza, Güzel Pizza", True, DARK_BROWN)
            sub = self.font_sub.render("Sıcak Fırın Dükkânı", True, TOMATO)
            self.screen.blit(title, title.get_rect(center=(640, 178)))
            self.screen.blit(sub, sub.get_rect(center=(640, 230)))

            self.btn_new.draw(self.screen)
            self.btn_continue.draw(self.screen)
            self.btn_quit.draw(self.screen)
            self.particles.draw(self.screen)
            return

        if self.state == "COUNTER":
            self.screen.blit(self.bg_restaurant, (0, 0))
            if self.customer:
                self.customer.draw(self.screen)
                name_tag = self.font_small.render(self.customer.name, True, CREAM)
                pygame.draw.rect(self.screen, WOOD_DARK, (int(self.customer.x) - 54, 492, 108, 28), border_radius=10)
                self.screen.blit(name_tag, name_tag.get_rect(center=(int(self.customer.x), 506)))
            bubble = pygame.Rect(500, 140, 620, 180)
            pygame.draw.rect(self.screen, CREAM, bubble, border_radius=22)
            pygame.draw.rect(self.screen, DARK_BROWN, bubble, 3, border_radius=22)
            shown = self.dialogue_text[: int(self.dialogue_shown)]
            self._draw_wrapped_text(shown, bubble.inflate(-36, -36))
            self.btn_accept.draw(self.screen)
            self.btn_what.draw(self.screen)
            self._draw_hud()

        elif self.state == "KITCHEN":
            self.screen.blit(self.bg_kitchen, (0, 0))
            self.pizza.draw(self.screen)
            for name, btn in self.tool_buttons.items():
                btn.bg_color = TOMATO if self.selected_tool == name else WOOD
                btn.draw(self.screen)
            self.btn_undo.draw(self.screen)
            self.btn_to_oven.draw(self.screen)
            self._draw_hud()

        elif self.state == "OVEN":
            self.screen.fill((58, 34, 24))
            pygame.draw.rect(self.screen, (112, 62, 42), (240, 100, 800, 420), border_radius=36)
            pygame.draw.rect(self.screen, (255, 168, 86), (275, 135, 730, 350), border_radius=26)
            self.pizza.draw(self.screen, center=(640, 315), scale=0.90)

            status_text, status_color = get_bake_status(self.pizza.bake_progress)
            badge = pygame.Rect(510, 492, 260, 42)
            pygame.draw.rect(self.screen, DARK_BROWN, badge, border_radius=14)
            pygame.draw.rect(self.screen, status_color, badge, 3, border_radius=14)
            st_surf = self.font_sub.render(status_text, True, status_color)
            self.screen.blit(st_surf, st_surf.get_rect(center=badge.center))

            bar = pygame.Rect(300, 550, 680, 28)
            pygame.draw.rect(self.screen, (235, 192, 92), (bar.x, bar.y, int(bar.w * 0.35), bar.h), border_top_left_radius=12, border_bottom_left_radius=12)
            pygame.draw.rect(self.screen, (118, 198, 112), (bar.x + int(bar.w * 0.35), bar.y, int(bar.w * 0.37), bar.h))
            pygame.draw.rect(self.screen, (238, 136, 72), (bar.x + int(bar.w * 0.72), bar.y, int(bar.w * 0.18), bar.h))
            pygame.draw.rect(self.screen, (214, 68, 58), (bar.x + int(bar.w * 0.90), bar.y, int(bar.w * 0.10), bar.h), border_top_right_radius=12, border_bottom_right_radius=12)
            pygame.draw.rect(self.screen, CREAM, bar, 2, border_radius=12)

            labels = [("Az Pişti", 0.175), ("Güzel Pişti", 0.535), ("Fazla", 0.81), ("Yandı", 0.95)]
            small_lbl_font = get_font(15, bold=True)
            for lbl, pos_ratio in labels:
                ls = small_lbl_font.render(lbl, True, DARK_BROWN)
                self.screen.blit(ls, ls.get_rect(center=(bar.x + int(bar.w * pos_ratio), bar.centery)))

            marker_x = bar.x + int(bar.w * self.pizza.bake_progress)
            pygame.draw.rect(self.screen, WARM_WHITE, (marker_x - 4, bar.y - 6, 8, bar.h + 12), border_radius=4)
            pygame.draw.rect(self.screen, DARK_BROWN, (marker_x - 4, bar.y - 6, 8, bar.h + 12), 2, border_radius=4)

            self.btn_take_out.draw(self.screen)
            self._draw_hud()

        elif self.state == "CUTTING":
            self.screen.blit(self.bg_kitchen, (0, 0))
            self.pizza.draw(self.screen, center=(640, 340), scale=1.0)
            for i in range(self.cut_slices // 2):
                angle = (math.pi * i) / (self.cut_slices // 2)
                dx = math.cos(angle) * 195
                dy = math.sin(angle) * 195
                pygame.draw.line(self.screen, DARK_BROWN, (640 - dx, 340 - dy), (640 + dx, 340 + dy), 3)
            self.btn_cut_4.draw(self.screen)
            self.btn_cut_6.draw(self.screen)
            self.btn_cut_8.draw(self.screen)
            self.btn_deliver.draw(self.screen)
            self._draw_hud()

        elif self.state == "RESULT":
            self.screen.blit(self.bg_restaurant, (0, 0))
            card = pygame.Rect(340, 170, 600, 290)
            pygame.draw.rect(self.screen, CREAM, card, border_radius=24)
            pygame.draw.rect(self.screen, DARK_BROWN, card, 4, border_radius=24)
            sc_txt = self.font_title.render(f"Puan: {self.result_score} / 100", True, TOMATO)
            self.screen.blit(sc_txt, sc_txt.get_rect(center=(640, 245)))
            self._draw_wrapped_text(self.result_msg, pygame.Rect(390, 305, 500, 120))
            if self.day_orders_done >= ORDERS_PER_DAY:
                self.btn_next_customer.text = "Gün Sonu Raporu"
            else:
                self.btn_next_customer.text = "Sonraki Müşteri"
            self.btn_next_customer.draw(self.screen)
            self._draw_hud()

        elif self.state == "DAY_END":
            self.screen.blit(self.bg_restaurant, (0, 0))
            card = pygame.Rect(360, 120, 560, 380)
            pygame.draw.rect(self.screen, CREAM, card, border_radius=26)
            pygame.draw.rect(self.screen, WOOD_DARK, card, 4, border_radius=26)

            hdr = self.font_title.render(f"{self.save_data['day']}. Gün Bitti!", True, DARK_BROWN)
            self.screen.blit(hdr, hdr.get_rect(center=(640, 180)))
            pygame.draw.line(self.screen, WOOD, (420, 222), (860, 222), 2)

            net = self.day_revenue + self.day_tips - self.day_cost
            rows = [
                ("Toplam Gelir:", f"+₺{self.day_revenue}", PROFIT_GREEN),
                ("Bahşişler:", f"+₺{self.day_tips}", PROFIT_GREEN),
                ("Malzeme Gideri:", f"-₺{self.day_cost}", LOSS_RED),
            ]
            y = 250
            for label, val, col in rows:
                l_s = self.font_sub.render(label, True, DARK_BROWN)
                v_s = self.font_sub.render(val, True, col)
                self.screen.blit(l_s, (425, y))
                self.screen.blit(v_s, (855 - v_s.get_width(), y))
                y += 46

            pygame.draw.line(self.screen, WOOD, (420, 396), (860, 396), 2)
            net_label = "Net Kâr:" if net >= 0 else "Net Zarar:"
            net_color = PROFIT_GREEN if net >= 0 else LOSS_RED
            net_sign = "+" if net >= 0 else ""
            nl_s = self.font_sub.render(net_label, True, DARK_BROWN)
            nv_s = self.font_sub.render(f"{net_sign}₺{net}", True, net_color)
            self.screen.blit(nl_s, (425, 418))
            self.screen.blit(nv_s, (855 - nv_s.get_width(), 418))

            bal_s = self.font_small.render(f"Toplam Kasa: ₺{self.save_data['money']}", True, WOOD)
            self.screen.blit(bal_s, bal_s.get_rect(center=(640, 472)))

            self.btn_next_day.draw(self.screen)
            self._draw_hud()

        self.btn_home.draw(self.screen)
        if self.state in ("KITCHEN", "OVEN", "CUTTING"):
            self.btn_recipe.draw(self.screen)
            if self.show_recipe and self.customer:
                self._draw_recipe_card()

        self.particles.draw(self.screen)

    def _draw_recipe_card(self):
        order = self.customer.order
        card = pygame.Rect(30, 130, 330, 300)
        pygame.draw.rect(self.screen, CREAM, card, border_radius=18)
        pygame.draw.rect(self.screen, DARK_BROWN, card, 3, border_radius=18)

        header = self.font_sub.render("Sipariş Reçetesi", True, TOMATO)
        self.screen.blit(header, (card.x + 20, card.y + 16))
        pygame.draw.line(self.screen, WOOD, (card.x + 18, card.y + 52), (card.right - 18, card.y + 52), 2)

        lines = [
            f"Dilim: {order['slices']} adet",
            "Gerekli: " + (", ".join(INGREDIENT_NAMES.get(k, k) for k in order["required"]) or "Yok"),
            "Yasak: " + (", ".join(INGREDIENT_NAMES.get(k, k) for k in order["forbidden"]) or "Yok"),
        ]
        if order["left_only"]:
            lines.append("Sol yarı: " + ", ".join(INGREDIENT_NAMES.get(k, k) for k in order["left_only"]))
        if order["right_only"]:
            lines.append("Sağ yarı: " + ", ".join(INGREDIENT_NAMES.get(k, k) for k in order["right_only"]))

        y = card.y + 68
        for line in lines:
            txt = self.font_small.render(line, True, DARK_BROWN)
            self.screen.blit(txt, (card.x + 20, y))
            y += 34

    def _draw_hud(self):
        remaining = max(0, ORDERS_PER_DAY - self.day_orders_done)
        hud = self.font_small.render(
            f"Gün: {self.save_data['day']}   |   Para: ₺{self.save_data['money']}   |   Gün Sonuna: {remaining} sipariş",
            True,
            DARK_BROWN,
        )
        pygame.draw.rect(self.screen, CREAM, (380, 18, 520, 40), border_radius=12)
        pygame.draw.rect(self.screen, WOOD, (380, 18, 520, 40), 2, border_radius=12)
        self.screen.blit(hud, hud.get_rect(center=(640, 38)))

    def _draw_wrapped_text(self, text: str, rect: pygame.Rect):
        words = text.split(" ")
        lines = []
        current = ""
        for w in words:
            test = (current + " " + w).strip()
            if self.font_body.size(test)[0] <= rect.w:
                current = test
            else:
                lines.append(current)
                current = w
        if current:
            lines.append(current)
        y = rect.top
        for line in lines:
            s = self.font_body.render(line, True, DARK_BROWN)
            self.screen.blit(s, (rect.left, y))
            y += 32


if __name__ == "__main__":
    Game().run()
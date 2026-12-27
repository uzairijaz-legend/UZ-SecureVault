"""Canvas animations: HUD badge, particle morph and animated heading."""
import math, random, tkinter as tk
from tkinter import font as tkfont
import customtkinter as ctk
from vault import theme

LIGHT_BG = "#eef2f8"

def dark():
    return ctk.get_appearance_mode() == "Dark"

class Animated(tk.Canvas):
    def __init__(self, master, w, h, ms):
        super().__init__(master, width=w, height=h, bg=theme.C["bg"] if dark() else LIGHT_BG, highlightthickness=0)
        self.t, self.job, self.ms = 0, None, ms
        self.ink = "#ffffff" if dark() else "#111827"
        self.bind("<Destroy>", lambda e: self.job and self.after_cancel(self.job))

    def tick(self):
        self.t += 1
        self.draw()
        self.job = self.after(self.ms, self.tick)

    def size(self):
        w = self.winfo_width()
        return (w if w > 1 else int(self["width"])), int(self["height"])

def hexagon(cx, cy, r):
    return [v for i in range(6) for v in (cx + r * math.sin(i * math.pi / 3), cy - r * math.cos(i * math.pi / 3))]

class Hud(Animated):
    def __init__(self, master, w=760, h=360, headline=True):
        k = ctk.ScalingTracker.get_widget_scaling(master)  # follow Windows display scaling
        super().__init__(master, w * k if headline else w, h * k if headline else h, 40)
        self.headline, self.k = headline, k
        self.tick()

    def draw(self):
        self.delete("all")
        w, h = self.size()
        hi, mid, t = theme.C["hi"], theme.C["mid"], self.t
        k_, r = self.k, h * .45
        cx, cy = (min(w - r - 40 * k_, max(w * .68, 370 * k_ + r)) if self.headline else w / 2), h / 2
        for x in range(0, w, 56):  # faint hex grid
            for y in range(0, h, 48):
                self.create_polygon(hexagon(x + (y // 48 % 2) * 28, y, 27), fill="", outline=theme.C["card"] if dark() else "#dbe3ef")
        for i in range(72):  # tick marks
            a = i / 72 * math.tau + t * .004
            self.create_line(cx + math.cos(a) * r * .94, cy + math.sin(a) * r * .94,
                             cx + math.cos(a) * r, cy + math.sin(a) * r, fill=mid)
        for k, (size, speed) in enumerate(((.82, 1.2), (.66, -1.8), (.5, 2.4))):
            s = r * size
            for i in range(3 + k):
                self.create_arc(cx - s, cy - s, cx + s, cy + s, start=(t * speed + i * 360 / (3 + k)) % 360,
                                extent=50, style="arc", outline=hi if k == 1 else mid, width=2)
        pulse = math.sin(t * .12) * 5
        for s, col in ((.38, theme.C["card"]), (.3, mid)):
            s = r * s + pulse
            self.create_oval(cx - s, cy - s, cx + s, cy + s, fill=col, outline=hi)
        self.create_polygon(hexagon(cx, cy, r * .22), fill=theme.C["accent"], outline="white", width=2)
        self.create_text(cx, cy, text="UZ", fill="white", font=("Bahnschrift", -int(r * .18), "bold"))
        for i, tag in enumerate(("AES-256", "GCM", "KEY", "SAFE")):
            a = t * .012 + i * math.pi / 2
            x, y = cx + math.cos(a) * r * .9, cy + math.sin(a) * r * .9
            self.create_rectangle(x - 38 * k_, y - 14 * k_, x + 38 * k_, y + 14 * k_, fill=theme.C["card"] if dark() else "white", outline=hi)
            self.create_text(x, y, text=tag, fill=self.ink, font=("Consolas", -int(15 * k_), "bold"))
        if self.headline:
            big = ("Segoe UI Black", -int(52 * k_))
            self.create_text(12, h * .28, text="Your files,", anchor="w", font=big, fill=self.ink)
            self.create_text(12, h * .28 + 68 * k_, text="locked tight.", anchor="w", font=big, fill=hi if dark() else theme.C["accent"])
            self.create_rectangle(16, h * .28 + 114 * k_, 16 + (90 + math.sin(t * .08) * 30) * k_, h * .28 + 120 * k_, fill=hi, outline="")
            self.create_text(16, h * .28 + 165 * k_, anchor="w", font=("Segoe UI Semibold", -int(20 * k_)), fill=self.ink,
                             text="Authenticated file encryption\nthat runs on your own computer.")

SHAPES = {
    "SECURE": [[(-1, -.9), (0, -1.2), (1, -.9), (.85, .3), (0, 1.2), (-.85, .3), (-1, -.9)], [(-.4, 0), (-.1, .35), (.45, -.35)]],
    "PRIVATE": [[(-.8, -.1), (.8, -.1), (.8, 1.1), (-.8, 1.1), (-.8, -.1)], [(-.5, -.1), (-.5, -.8), (0, -1.15), (.5, -.8), (.5, -.1)], [(0, .3), (0, .7)]],
    "UZ": [[(-1.3, -.8), (-1.3, .5), (-.8, .9), (-.3, .5), (-.3, -.8)], [(.3, -.8), (1.3, -.8), (.3, .9), (1.3, .9)]],
}

def sample(lines, n):
    segs = [(a, b, math.dist(a, b)) for line in lines for a, b in zip(line, line[1:])]
    chosen = random.choices(segs, weights=[s[2] for s in segs], k=n)
    out = []
    for a, b, _ in chosen:
        u = random.random()
        out.append((a[0] + (b[0] - a[0]) * u + random.gauss(0, .045), a[1] + (b[1] - a[1]) * u + random.gauss(0, .045)))
    return out

class Morph(Animated):
    """Particles that flow from one shape into the next."""
    def __init__(self, master, n=600):
        super().__init__(master, 760, 170, 35)
        self.names, self.i = list(SHAPES), 0
        self.pos = [[random.uniform(-3, 3), random.uniform(-1.3, 1.3)] for _ in range(n)]
        self.goal = sample(SHAPES[self.names[0]], n)
        cols = (theme.C["hi"], theme.C["mid"], theme.C["accent"])
        self.dots = [self.create_rectangle(0, 0, 3, 3, fill=random.choice(cols), outline="") for _ in range(n)]
        self.label = self.create_text(12, 150, anchor="w", fill=self.ink, font=("Consolas", -16, "bold"))
        self.tick()

    def draw(self):
        if self.t % 110 == 0:
            self.i = (self.i + 1) % len(self.names)
            self.goal = sample(SHAPES[self.names[self.i]], len(self.dots))
        w, _ = self.size()
        for dot, p, g in zip(self.dots, self.pos, self.goal):
            p[0] += (g[0] - p[0]) * .08 + random.uniform(-.006, .006)
            p[1] += (g[1] - p[1]) * .08 + random.uniform(-.006, .006)
            x, y = w / 2 + p[0] * 58, 85 + p[1] * 58
            self.coords(dot, x, y, x + 3, y + 3)
        self.itemconfigure(self.label, text=self.names[self.i])

class Title(Animated):
    """Big heading with shadow, colour wave and moving underline."""
    def __init__(self, master, text):
        super().__init__(master, 760, 72, 50)
        font = tkfont.Font(family="Bahnschrift", size=-40, weight="bold")
        x, self.letters = 4, []
        for ch in text.upper():
            self.create_text(x + 3, 35, text=ch, font=font, anchor="w", fill=theme.C["mid"])
            self.letters.append(self.create_text(x, 32, text=ch, font=font, anchor="w", fill=self.ink))
            x += font.measure(ch) + 2
        self.font, self.end = font, x
        self.line = self.create_line(4, 66, 90, 66, fill=theme.C["hi"], width=5, capstyle="round")
        self.tick()

    def draw(self):
        for i, item in enumerate(self.letters):
            k = (self.t // 2 - i) % 24
            self.itemconfigure(item, fill=theme.C["hi"] if k < 4 else self.ink)
        x = 4 + abs((self.t * 4) % (2 * self.end) - self.end) * max(self.end - 90, 0) / max(self.end, 1)
        self.coords(self.line, x, 66, x + 90, 66)

class Banner(Animated):
    """A calm animation strip that matches the page."""
    def __init__(self, master, kind):
        super().__init__(master, 760, 120, 45)
        self.kind = kind
        self.tick()

    def draw(self):
        self.delete("all")
        w, _ = self.size()
        getattr(self, self.kind.lower())(w / 2, 60, self.t, theme.C["hi"], theme.C["mid"], theme.C["accent"])

    def keys(self, x, y, t, hi, mid, acc):
        bob = math.sin(t * .08) * 5
        for i in range(3):  # soft ripples
            r = (t * .8 + i * 25) % 75
            self.create_oval(x - r * 1.6, y - r * .7, x + r * 1.6, y + r * .7, outline=mid if r < 50 else theme.C["card"])
        self.create_oval(x - 50, y - 18 + bob, x - 14, y + 18 + bob, outline=hi, width=7)
        self.create_line(x - 14, y + bob, x + 50, y + bob, fill=hi, width=7)
        for dx in (30, 46):
            self.create_line(x + dx, y + bob, x + dx, y + 16 + bob, fill=hi, width=7)

    def lock(self, x, y, lift, hi, acc):
        self.create_arc(x - 20, y - 40 - lift, x + 20, y + 6 - lift, start=0, extent=180, style="arc", outline=hi, width=7)
        for side, extra in ((-20, lift), (20, 0)):
            self.create_line(x + side, y - 17 - extra, x + side, y - 4, fill=hi, width=7)
        self.create_rectangle(x - 32, y - 5, x + 32, y + 40, fill=acc, outline=hi, width=2)
        self.create_oval(x - 6, y + 9, x + 6, y + 21, fill="white", outline="")

    def stream(self, x, t, plain_left, hi, mid):
        for i in range(16):
            px = (t * 3 + i * (x * 2 / 16)) % (x * 2)
            if abs(px - x) < 45:
                continue
            clear = (px < x) == plain_left
            text = "ABCDEFGH"[i % 8] if clear else "01#%&$@*"[(i + t // 4) % 8]
            self.create_text(px, 68 + math.sin(px * .03) * 10, text=text, fill=self.ink if clear else hi,
                             font=("Consolas", -18, "bold"))

    def encrypt(self, x, y, t, hi, mid, acc):
        self.stream(x, t, True, hi, mid)  # readable text goes in, scrambled comes out
        self.lock(x, y, max(0, math.sin(t * .09)) * 8, hi, acc)

    def decrypt(self, x, y, t, hi, mid, acc):
        self.stream(x, t, False, hi, mid)  # scrambled goes in, readable comes out
        self.lock(x, y, 10 + math.sin(t * .09) * 3, hi, acc)

    def history(self, x, y, t, hi, mid, acc):
        self.create_line(x - 220, y, x + 220, y, fill=mid, width=3)
        for i in range(7):
            px, on = x - 210 + i * 70, (t // 10) % 7 == i
            r = 13 if on else 7
            self.create_oval(px - r, y - r, px + r, y + r, fill=hi if on else theme.C["card"], outline=hi, width=2)

    def settings(self, x, y, t, hi, mid, acc):
        for cx, cy, r, turn, col in ((x - 32, y, 34, t * .03, acc), (x + 34, y + 12, 24, -t * .042 + .2, mid)):
            pts = []
            for i in range(40):
                a = turn + i / 40 * math.tau
                rad = r + (7 if i % 4 < 2 else 0)
                pts += [cx + math.cos(a) * rad, cy + math.sin(a) * rad]
            self.create_polygon(pts, fill=col, outline=hi)
            self.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, fill=self["bg"], outline=hi)

    def about(self, x, y, t, hi, mid, acc):
        for k, col in enumerate((acc, mid, hi)):
            pts = [v for px in range(0, int(x * 2) + 20, 20)
                   for v in (px, y + math.sin(px * .018 + t * .06 + k * 1.7) * (30 - k * 6))]
            self.create_line(pts, fill=col, width=3, smooth=True)
        self.create_text(x, y, text="UZ SECUREVAULT", fill=self.ink, font=("Bahnschrift", -26, "bold"))

"""Draws assets/banner.png and the animated assets/banner.gif (1280x640).

The card cycles through states the plugin shows: thinking, editing, running tests,
tests passed, shipped. Run: python3 assets/make_banner.py   (needs Pillow, macOS fonts)
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).parent
K = 2                      # supersampling
W, H = 1280 * K, 640 * K
ROUNDED = "/System/Library/Fonts/SFCompactRounded.ttf"
MONO = "/System/Library/Fonts/Menlo.ttc"
FPS_MS = 100
PER_STATE = 12             # frames per state (1.2 s)

def font(size, weight="Bold"):
    f = ImageFont.truetype(ROUNDED, size * K)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def mono(size):
    return ImageFont.truetype(MONO, size * K)

TITLE, SUB, TAG, CHIP = font(104, "Heavy"), font(40), font(30, "Semibold"), mono(19)
CARD_H, CARD_NAME, CARD_TXT, TIMER, BTN, NOTE = font(22), font(30, "Heavy"), font(24, "Medium"), mono(20), font(20), font(15, "Medium")
GREEN, CARD, LIGHT, DIM = (35, 165, 90), (43, 45, 49), (242, 243, 245), (219, 222, 225)

STATES = [  # (first line, second line, badge)
    ("Thinking", "Using Opus 5.5", "dots"),
    ("Editing app.ts", "in my-app · main", "cursor"),
    ("Running tests", "+240 / −35 lines today", "bar"),
    ("Tests passed", "in my-app · main", "check"),
    ("Shipped it", "🔥 5-day streak", "burst"),
]
FRAMES = len(STATES) * PER_STATE


def background():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    top, bot = (167, 139, 250), (244, 143, 177)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    blob = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    bd.ellipse([-200 * K, -260 * K, 520 * K, 380 * K], fill=(255, 255, 255, 45))
    bd.ellipse([900 * K, 380 * K, 1500 * K, 900 * K], fill=(255, 255, 255, 40))
    img = Image.alpha_composite(img, blob.filter(ImageFilter.GaussianBlur(40 * K)))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([682 * K, 182 * K, 1212 * K, 482 * K], radius=28 * K, fill=(70, 20, 90, 110))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(22 * K)))
    d = ImageDraw.Draw(img)
    d.text((80 * K, 170 * K), "vibecard", font=TITLE, fill=(255, 255, 255))
    d.text((86 * K, 292 * K), "for Discord", font=SUB, fill=(255, 255, 255))
    d.text((86 * K, 370 * K), "Your Claude Code vibe,", font=TAG, fill=(58, 28, 96))
    d.text((86 * K, 410 * K), "live on your Discord profile.", font=TAG, fill=(58, 28, 96))
    d.rounded_rectangle((86 * K, 480 * K, 560 * K, 532 * K), radius=26 * K, fill=(43, 45, 49))
    d.text((108 * K, 493 * K), "/plugin install vibecard-discord", font=CHIP, fill=(235, 236, 240))
    d.text((674 * K, 486 * K), "unofficial · not affiliated with Anthropic or Discord", font=NOTE, fill=(255, 255, 255))
    return img


def sparkle(d, x, y, s):
    x, y, s = x * K, y * K, s * K
    d.polygon([(x, y - s), (x + s * .28, y - s * .28), (x + s, y), (x + s * .28, y + s * .28),
               (x, y + s), (x - s * .28, y + s * .28), (x - s, y), (x - s * .28, y - s * .28)], fill=(255, 255, 255))


def frame(bg, f):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    t = f / FRAMES
    # twinkling sparkles, each on its own phase
    for i, (x, y, s) in enumerate([(1180, 70, 22), (1135, 40, 11), (80, 560, 16), (600, 80, 10), (560, 585, 13), (1225, 590, 9)]):
        sparkle(d, x, y, s * (0.7 + 0.3 * math.sin(2 * math.pi * (2 * t + i / 6)) ** 2))

    cx0, cy0, cx1, cy1 = 670, 160, 1200, 460
    d.rounded_rectangle([cx0 * K, cy0 * K, cx1 * K, cy1 * K], radius=28 * K, fill=CARD)
    d.text(((cx0 + 30) * K, (cy0 + 24) * K), "Playing", font=CARD_H, fill=LIGHT)
    d.text(((cx1 - 62) * K, (cy0 + 14) * K), "···", font=font(30), fill=(181, 186, 193))

    # avatar with a beating pixel heart
    ax, ay, asz = cx0 + 30, cy0 + 78, 150
    d.rounded_rectangle([ax * K, ay * K, (ax + asz) * K, (ay + asz) * K], radius=26 * K, fill=(255, 214, 224))
    beat = 1 + 0.12 * max(0, math.sin(2 * math.pi * (f % 10) / 10)) ** 6
    heart = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
    p = 15 * beat
    hx, hy = ax + asz / 2 - 3.5 * p, ay + asz / 2 - 3 * p + 3
    for j, row in enumerate(heart):
        for i, c in enumerate(row):
            if c == "#":
                d.rectangle([(hx + i * p) * K, (hy + j * p) * K, (hx + (i + 1) * p) * K - 1, (hy + (j + 1) * p) * K - 1], fill=(239, 68, 108))
    d.ellipse([(ax + asz - 22) * K, (ay + asz - 22) * K, (ax + asz + 14) * K, (ay + asz + 14) * K], fill=CARD)
    d.ellipse([(ax + asz - 15) * K, (ay + asz - 15) * K, (ax + asz + 7) * K, (ay + asz + 7) * K], fill=GREEN)

    # text, with a per-state badge after the first line
    first, second, badge = STATES[f // PER_STATE]
    k = f % PER_STATE
    tx = ax + asz + 28
    d.text((tx * K, (ay + 6) * K), "Claude Code", font=CARD_NAME, fill=LIGHT)
    if badge == "dots":
        first += "." * (1 + k // 3 % 3)
    d.text((tx * K, (ay + 50) * K), first, font=CARD_TXT, fill=DIM)
    bx = tx + d.textlength(first, font=CARD_TXT) / K + 10
    by = ay + 55
    if badge == "cursor" and k % 6 < 3:
        d.rectangle([bx * K, (by - 1) * K, (bx + 3) * K, (by + 25) * K], fill=DIM)
    elif badge == "bar":
        d.rounded_rectangle([bx * K, (by + 8) * K, (bx + 70) * K, (by + 18) * K], radius=5 * K, fill=(78, 80, 88))
        d.rounded_rectangle([bx * K, (by + 8) * K, (bx + 10 + 60 * k / (PER_STATE - 1)) * K, (by + 18) * K], radius=5 * K, fill=GREEN)
    elif badge == "check":
        d.rounded_rectangle([bx * K, by * K, (bx + 26) * K, (by + 26) * K], radius=6 * K, fill=GREEN)
        d.line([((bx + 6) * K, (by + 14) * K), ((bx + 11) * K, (by + 19) * K), ((bx + 20) * K, (by + 8) * K)], fill=(255, 255, 255), width=4 * K, joint="curve")
    elif badge == "burst":
        for i in range(8):
            a = 2 * math.pi * i / 8
            r0, r1 = 4 + k * 0.8, 8 + k * 1.2
            cx, cy = bx + 14, by + 13
            d.line([((cx + r0 * math.cos(a)) * K, (cy + r0 * math.sin(a)) * K), ((cx + r1 * math.cos(a)) * K, (cy + r1 * math.sin(a)) * K)],
                   fill=(255, 200, 120), width=3 * K)
    if "🔥" in second:  # no emoji font in PIL: draw a tiny flame instead
        d.text(((tx + 24) * K, (ay + 86) * K), second.replace("🔥 ", ""), font=CARD_TXT, fill=DIM)
        fx, fy = tx + 9, ay + 100
        d.ellipse([(fx - 8) * K, (fy - 4) * K, (fx + 8) * K, (fy + 12) * K], fill=(255, 140, 60))
        d.polygon([((fx - 8) * K, (fy + 3) * K), (fx * K, (fy - 14) * K), ((fx + 8) * K, (fy + 3) * K)], fill=(255, 140, 60))
        d.ellipse([(fx - 4) * K, (fy + 2) * K, (fx + 4) * K, (fy + 10) * K], fill=(255, 214, 120))
    else:
        d.text((tx * K, (ay + 86) * K), second, font=CARD_TXT, fill=DIM)
    secs = 38 + f // 10
    d.text((tx * K, (ay + 122) * K), f"1:15:{secs:02d}", font=TIMER, fill=GREEN)

    d.rounded_rectangle([(cx0 + 30) * K, (cy1 - 62) * K, (cx1 - 30) * K, (cy1 - 22) * K], radius=10 * K, fill=(78, 80, 88))
    w = d.textlength("My GitHub", font=BTN)
    d.text((((cx0 + cx1) / 2) * K - w / 2, (cy1 - 54) * K), "My GitHub", font=BTN, fill=LIGHT)
    return img.convert("RGB").resize((1280, 640), Image.LANCZOS)


if __name__ == "__main__":
    bg = background()
    frames = [frame(bg, f) for f in range(FRAMES)]
    frames[3 * PER_STATE + 4].save(OUT / "banner.png", optimize=True)  # "Tests passed" for the static banner
    # One shared palette, built from a frame of every state, keeps colours steady across frames.
    sample = Image.new("RGB", (1280, 640 * len(STATES)))
    for i in range(len(STATES)):
        sample.paste(frames[i * PER_STATE + PER_STATE // 2], (0, 640 * i))
    palette = sample.quantize(colors=256, method=Image.Quantize.MEDIANCUT, kmeans=2)
    gif = [fr.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG) for fr in frames]
    gif[0].save(OUT / "banner.gif", save_all=True, append_images=gif[1:], duration=FPS_MS, loop=0, optimize=True)
    print("banner.gif", (OUT / "banner.gif").stat().st_size // 1024, "KB,", FRAMES, "frames")

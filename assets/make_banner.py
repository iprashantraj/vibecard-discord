"""Draws assets/banner.png and the animated assets/banner.gif (1280x640): a retro synthwave
scene with DJ Clawd (from clawd-400, CC BY 4.0) and a Discord card cycling through states.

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


HORIZON = 470            # y of the retro horizon (banner pixels)
MASCOT_URL = "https://raw.githubusercontent.com/khiqwq/clawd-400/main/gifs/041_dj_deck.gif"  # CC BY 4.0


def sky():
    """Static layer: night-sky gradient down to the horizon, a glow, and the floor."""
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    top, mid, low = (20, 12, 48), (88, 34, 128), (236, 92, 160)
    for y in range(HORIZON * K):
        t = y / (HORIZON * K)
        a, b, u = (top, mid, t / .6) if t < .6 else (mid, low, (t - .6) / .4)
        d.line([(0, y), (W, y)], fill=tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3)))
    d.rectangle([0, HORIZON * K, W, H], fill=(24, 10, 44))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([200 * K, (HORIZON - 90) * K, 1000 * K, (HORIZON + 70) * K], fill=(255, 120, 190, 110))
    return Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(50 * K)))


STARS = [((i * 97) % 1260 + 10, (i * 53) % (HORIZON - 40) + 10, 1 + i % 3) for i in range(46)]


def scene(base, f):
    """Per-frame retro scene: twinkling stars, a striped sun, and a scrolling neon grid."""
    img = base.copy()
    d = ImageDraw.Draw(img)
    t = f / FRAMES
    for i, (x, y, s) in enumerate(STARS):
        if (f + i * 7) % 20 < 15:
            d.rectangle([x * K, y * K, (x + s) * K, (y + s) * K], fill=(255, 240, 255, 230))
    # sun: yellow-to-pink disc with gaps that scroll down
    cx, cy, r = 600, HORIZON - 10, 120
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    for y in range(cy - r, cy + 1):
        u = (y - (cy - r)) / r
        col = (255, int(214 - 120 * u), int(90 + 80 * u))
        hw = math.sqrt(max(0, r * r - (y - cy) ** 2))
        gap = (y - (cy - r) + t * 3 * 24) % 24
        cut = u > .45 and gap < 3 + 8 * (u - .45)
        if not cut:
            sd.rectangle([(cx - hw) * K, y * K, (cx + hw) * K, (y + 1) * K], fill=col + (255,))
    img = Image.alpha_composite(img, sun)
    d = ImageDraw.Draw(img)
    # neon perspective grid: verticals fan out, horizontals scroll toward the viewer
    pink = (255, 92, 200)
    for i in range(-14, 15):
        d.line([(640 * K + i * 20 * K, HORIZON * K), (640 * K + i * 150 * K, H)], fill=pink, width=2 * K)
    for n in range(12):
        z = n + (t * 6) % 1          # 6 rows pass per loop, so the loop is seamless
        y = HORIZON + (H / K - HORIZON) * (z / 12) ** 2.2
        d.line([(0, y * K), (W, y * K)], fill=pink, width=max(1, int(1 + 2 * z / 12)) * K)
    d.line([(0, HORIZON * K), (W, HORIZON * K)], fill=(255, 170, 230), width=2 * K)
    return img


def text_layer():
    """Static layer: title, tagline, install chip and the unofficial note."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).text((80 * K, 170 * K), "vibecard", font=TITLE, fill=(255, 92, 200, 255))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(10 * K)))
    d = ImageDraw.Draw(img)
    d.text((80 * K, 170 * K), "vibecard", font=TITLE, fill=(255, 255, 255))
    d.text((86 * K, 292 * K), "for Discord", font=SUB, fill=(255, 214, 240))
    d.text((86 * K, 360 * K), "Your Claude Code vibe,", font=TAG, fill=(255, 255, 255))
    d.text((86 * K, 398 * K), "live on your Discord profile.", font=TAG, fill=(255, 255, 255))
    d.rounded_rectangle((86 * K, 500 * K, 560 * K, 552 * K), radius=26 * K, fill=(30, 20, 50, 235), outline=(255, 92, 200), width=2 * K)
    d.text((108 * K, 513 * K), "/plugin install vibecard-discord", font=CHIP, fill=(235, 236, 240))
    d.text((812 * K, 600 * K), "unofficial · not affiliated with Anthropic or Discord", font=NOTE, fill=(255, 214, 240))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([682 * K, 182 * K, 1212 * K, 482 * K], radius=28 * K, fill=(10, 0, 30, 150))
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22 * K)), img)


def mascot_frames():
    """DJ Clawd from clawd-400, scaled up with crisp pixels."""
    import io, urllib.request
    data = urllib.request.urlopen(MASCOT_URL, timeout=20).read()
    im = Image.open(io.BytesIO(data))
    out = []
    for i in range(im.n_frames):
        im.seek(i)
        out.append(im.convert("RGBA").resize((192 * K, 192 * K), Image.NEAREST))
    return out


def scanlines():
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 3 * K):
        d.rectangle([0, y, W, y + K - 1], fill=(0, 0, 0, 22))
    return img


def sparkle(d, x, y, s):
    x, y, s = x * K, y * K, s * K
    d.polygon([(x, y - s), (x + s * .28, y - s * .28), (x + s, y), (x + s * .28, y + s * .28),
               (x, y + s), (x - s * .28, y + s * .28), (x - s, y), (x - s * .28, y - s * .28)], fill=(255, 255, 255))


def frame(layers, f):
    base, text, dj, lines = layers
    img = Image.alpha_composite(scene(base, f), text)
    d = ImageDraw.Draw(img)
    t = f / FRAMES
    # twinkling sparkles, each on its own phase
    for i, (x, y, s) in enumerate([(1180, 70, 22), (1135, 40, 11), (560, 120, 12), (980, 90, 10), (60, 470, 13), (1230, 300, 9)]):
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
    m = dj[(f * 2 // 3) % len(dj)]   # 40 mascot frames per loop: a whole number of its 8-frame cycles
    img.alpha_composite(m, (572 * K, (HORIZON - 52) * K))
    img = Image.alpha_composite(img, lines)
    return img.convert("RGB").resize((1280, 640), Image.LANCZOS)


if __name__ == "__main__":
    layers = (sky(), text_layer(), mascot_frames(), scanlines())
    frames = [frame(layers, f) for f in range(FRAMES)]
    frames[3 * PER_STATE + 4].save(OUT / "banner.png", optimize=True)  # "Tests passed" for the static banner
    # One shared palette, built from a frame of every state, keeps colours steady across frames.
    sample = Image.new("RGB", (1280, 640 * len(STATES)))
    for i in range(len(STATES)):
        sample.paste(frames[i * PER_STATE + PER_STATE // 2], (0, 640 * i))
    palette = sample.quantize(colors=256, method=Image.Quantize.MEDIANCUT, kmeans=2)
    # The README shows the banner about 900 px wide, so the GIF is 960x480 to stay light.
    gif = [fr.resize((960, 480), Image.LANCZOS).quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG) for fr in frames]
    gif[0].save(OUT / "banner.gif", save_all=True, append_images=gif[1:], duration=FPS_MS, loop=0, optimize=True)
    print("banner.gif", (OUT / "banner.gif").stat().st_size // 1024, "KB,", FRAMES, "frames")

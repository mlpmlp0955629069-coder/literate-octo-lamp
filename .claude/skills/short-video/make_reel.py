#!/usr/bin/env python3
"""يصنع ريلز 1080x1920 من ملف JSON: [{"text": "...", "source": "...", "seconds": 5}]
الاستعمال: python3 make_reel.py scenes.json out.mp4
يحتاج: ffmpeg و Pillow مع دعم raqm."""
import json, math, random, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

W, H = 1080, 1920
FONT = Path(__file__).parent / "fonts" / "Amiri-Bold.ttf"  # رخصة OFL
FPS, GOLD = 30, (232, 195, 120)

def font(size):
    return ImageFont.truetype(str(FONT), size)

def wrap(draw, text, f, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=f, direction="rtl") > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]

def background():
    """سماء ليل وهلال وقبة ومآذن."""
    stops = [(0, (7, 10, 35)), (0.55, (28, 30, 82)), (0.8, (112, 66, 110)), (1, (232, 140, 92))]
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b:
                k = (t - a) / (b - a)
                d.line([(0, y), (W, y)], fill=tuple(int(u + (v - u) * k) for u, v in zip(ca, cb)))
                break
    # هلال بتوهج
    moon = Image.new("L", (W, H))
    m = ImageDraw.Draw(moon)
    m.ellipse([430, 210, 650, 430], fill=255)
    m.ellipse([490, 180, 700, 390], fill=0)
    glow = moon.filter(ImageFilter.GaussianBlur(45))
    img.paste((255, 214, 150), (0, 0), glow)
    img.paste((255, 236, 196), (0, 0), moon)
    # ظل المسجد
    d, dark = ImageDraw.Draw(img), (10, 9, 26)
    def dome(cx, base, r):
        d.pieslice([cx - r, base - r, cx + r, base + r], 180, 360, fill=dark)
        d.polygon([(cx - r * .35, base - r * .9), (cx, base - r * 1.3), (cx + r * .35, base - r * .9)], fill=dark)
        d.line([(cx, base - r * 1.25), (cx, base - r * 1.55)], fill=dark, width=8)
    def minaret(x, top):
        d.rectangle([x - 22, top, x + 22, H], fill=dark)
        d.rectangle([x - 38, top + 80, x + 38, top + 100], fill=dark)
        d.polygon([(x - 30, top), (x, top - 100), (x + 30, top)], fill=dark)
    minaret(130, 1500); minaret(950, 1500)
    dome(540, 1750, 190); dome(300, 1800, 100); dome(780, 1800, 100)
    d.rectangle([0, 1795, W, H], fill=dark)
    d.rectangle([350, 1750, 730, 1800], fill=dark)
    return img

def text_layer(scene):
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    f, small = font(112), font(46)
    lines = wrap(d, scene["text"], f, W - 180)
    y = 900 - len(lines) * 100
    for line in lines:
        d.text((W / 2, y), line, font=f, fill="white", anchor="ma", direction="rtl")
        y += 200
    y += 50
    d.line([(330, y), (505, y)], fill=GOLD, width=3)
    d.line([(575, y), (750, y)], fill=GOLD, width=3)
    d.polygon([(540, y - 16), (556, y), (540, y + 16), (524, y)], fill=GOLD)
    d.text((W / 2, y + 40), scene["source"], font=small, fill=GOLD, anchor="ma", direction="rtl")
    halo = Image.new("RGBA", (W, H), (255, 200, 130, 0))
    halo.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(18)).point(lambda a: int(a * .8)))
    return Image.alpha_composite(halo, layer)

def render(scenes, out):
    bg = background()
    rnd = random.Random(7)
    stars = [(rnd.randrange(W), rnd.randrange(1150), rnd.choice([1, 2, 2, 3]), rnd.random() * 6.28)
             for _ in range(170)]
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
         "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    clock = 0
    for scene in scenes:
        text = text_layer(scene)
        alpha = text.getchannel("A")
        total = int(float(scene.get("seconds", 5)) * FPS)
        for i in range(total):
            img = bg.copy()
            d = ImageDraw.Draw(img, "RGBA")
            for x, y, r, phase in stars:
                a = int(140 + 110 * math.sin(clock / 12 + phase))
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 230, a))
            show = min(1, i / FPS, (total - 1 - i) / (FPS / 2))
            rise = int(40 * (1 - min(1, i / (FPS * 1.5))) ** 3)
            img.paste(text, (0, rise), alpha.point(lambda a: int(a * show)))
            ff.stdin.write(img.tobytes())
            clock += 1
    ff.stdin.close()
    if ff.wait():
        sys.exit("فشل ffmpeg.")

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if not features.check("raqm"):
        sys.exit("Pillow بلا raqm: الحروف العربية لن تتصل.")
    scenes = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for s in scenes:
        if not s.get("source", "").strip():
            sys.exit("كل مشهد يحتاج مصدراً.")
    render(scenes, sys.argv[2])

if __name__ == "__main__":
    main()

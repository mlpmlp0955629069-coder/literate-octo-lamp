#!/usr/bin/env python3
"""يصنع ريلز 1080x1920 من ملف JSON: [{"text": "...", "source": "...", "seconds": 5}]
الاستعمال: python3 make_reel.py scenes.json out.mp4
يحتاج: ffmpeg و Pillow مع دعم raqm."""
import json, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features

W, H = 1080, 1920
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/System/Library/Fonts/GeezaPro.ttc", "C:/Windows/Fonts/arial.ttf"]

def font(size):
    for path in FONTS:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    sys.exit("لم أجد خطاً عربياً. أضف مساره إلى FONTS.")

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

def frame(scene, path):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # تدرج ليلي هادئ
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(8 + 10*t), int(20 + 40*t), int(40 + 30*t)))
    f, small = font(78), font(40)
    lines = wrap(d, scene["text"], f, W - 180)
    y = H/2 - len(lines)*70
    for line in lines:
        d.text((W/2, y), line, font=f, fill="white", anchor="ma", direction="rtl")
        y += 140
    d.text((W/2, y + 60), scene["source"], font=small, fill=(214, 182, 110),
           anchor="ma", direction="rtl")
    img.save(path)

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    if not features.check("raqm"):
        sys.exit("Pillow بلا raqm: الحروف العربية لن تتصل.")
    scenes = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for s in scenes:
        if not s.get("source", "").strip():
            sys.exit("كل مشهد يحتاج مصدراً.")
    with tempfile.TemporaryDirectory() as tmp:
        args, chains = [], []
        for i, s in enumerate(scenes):
            png, sec = f"{tmp}/{i}.png", float(s.get("seconds", 5))
            frame(s, png)
            args += ["-loop", "1", "-framerate", "30", "-t", str(sec), "-i", png]
            chains.append(f"[{i}]fade=in:d=0.5,fade=out:st={sec-0.5}:d=0.5[v{i}]")
        join = "".join(f"[v{i}]" for i in range(len(scenes)))
        graph = ";".join(chains) + f";{join}concat=n={len(scenes)}[out]"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args,
                        "-filter_complex", graph, "-map", "[out]", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", sys.argv[2]], check=True)

if __name__ == "__main__":
    main()

"""grid.py DIR : draw coordinate grids on the measuring views."""
import os, sys
from PIL import Image, ImageDraw

d = sys.argv[1]
for name, (h, v) in {"front": ("x", "z"), "side": ("y", "z"), "top": ("x", "y")}.items():
    im = Image.open(os.path.join(d, name + ".png")).convert("RGBA")
    bg = Image.new("RGBA", im.size, (200, 200, 200, 255))
    bg.alpha_composite(im)
    draw = ImageDraw.Draw(bg)
    for i in range(-12, 13):
        t = i / 20.0
        px = 600 + t * 1000
        col = (0, 0, 0, 255) if i == 0 else (90, 90, 90, 255) if i % 2 == 0 else (160, 160, 160, 255)
        draw.line([(px, 0), (px, 1200)], fill=col)
        draw.line([(0, px), (1200, px)], fill=col)
        if i % 2 == 0:
            draw.text((px + 3, 4), f"{h}={t:+.1f}", fill=(0, 0, 200))
            draw.text((4, px + 3), f"{v}={-t:+.1f}", fill=(200, 0, 0))
    bg.convert("RGB").save(os.path.join(d, name + "_grid.png"))

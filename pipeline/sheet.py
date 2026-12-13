"""sheet.py OUT IMAGE... : contact sheet, four per row."""
import os, sys
from PIL import Image, ImageDraw

out, files = sys.argv[1], sys.argv[2:]
cols = min(4, len(files))
sheet = Image.new("RGB", (640 * cols, 640 * ((len(files) + cols - 1) // cols)), (40, 40, 40))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB")
    im.thumbnail((640, 640))
    x, y = (i % cols) * 640, (i // cols) * 640
    sheet.paste(im, (x + (640 - im.width) // 2, y + (640 - im.height) // 2))
    ImageDraw.Draw(sheet).text((x + 8, y + 8), os.path.basename(f), fill=(255, 0, 255))
sheet.save(out)

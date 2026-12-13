"""cut.py IN OUT : remove the background (keeps existing transparency)."""
import sys
from PIL import Image
from rembg import new_session, remove

im = Image.open(sys.argv[1])
if not (im.mode == "RGBA" and im.getextrema()[3][0] < 255):
    im = remove(im.convert("RGB"), session=new_session("u2net", providers=["CPUExecutionProvider"]))
im.save(sys.argv[2])

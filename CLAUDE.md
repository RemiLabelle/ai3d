# ai3d: prompt to textured, rigged, animated 3D asset

The user gives an idea. You run every step; they do nothing by hand. Everything is local.
Run commands from `C:\ai3d` with `.\venv\Scripts\python.exe`.

## Steps

1. **Picture** (about 1 to 3 min)
   `.\venv\Scripts\python.exe ai3d.py images NAME "PROMPT"`
   Read `creatures\NAME\pictures.png` and pick a seed. The picture decides the model, so ask for:
   the full body in frame with margin, three-quarter view from slightly in front, neutral standing
   pose, limbs, wings and tail clearly separated from the body, soft studio light, plain white
   background, no ground or pedestal. See `creatures\dragon\prompt.txt`.
   Reject pictures with merged or cropped limbs.
2. **Model** (about 2 to 3 min)
   `.\venv\Scripts\python.exe ai3d.py model NAME --pick SEED` (or `--image FILE`)
   A static object stops here (`creatures\crown`).
3. **Skeleton** (you write it)
   Read `front_grid.png`, `side_grid.png`, `top_grid.png`. Write `skeleton.py` with
   `BONES = {name: (head, tail, parent)}`; model on `creatures\dragon\skeleton.py`.
   - Axes: the model faces -Y, +Z is up, +X is its own left. Check this on the views first.
   - front: image right = +X. side: image right = +Y. top: image right = +X, up = +Y.
   - One root bone. Put joints inside the volume, using two views for each.
   - `fix_weights` is for parts automatic weights get wrong (jaw, horns, rigid armour).
   `.\venv\Scripts\python.exe ai3d.py rig NAME`
4. **Animation** (you write it)
   Write `clips.py` (model on `creatures\dragon\clips.py`; helpers are documented at the top of
   `pipeline\animate.py`). Then `ai3d.py animate NAME --stills`, read every `sheet_*.png`, fix, repeat.
5. **Render**: `ai3d.py animate NAME` writes `NAME_<clip>.mp4` and `NAME_animated.glb`.
   Read the sheets again before reporting. Say what looks wrong, not only what works.

## Limits

Built and tested on an RTX 3060 12 GB with 16 GB RAM, on Windows. Do not run two stages at once.
`ai3d.py` starts and stops its own ComfyUI server (port 8765, log in `comfy.log`).
Ask the user before any new download. Installation is described in `README.md`.

## What was fixed to make it work (do not undo)

- **No automatic downloads.** `HF_HUB_OFFLINE=1` stops the add-on fetching models by itself, so
  DINOv3 must already be in `ComfyUI\models\facebook`, under Meta's DINOv3 license.
- **Colour model** is Microsoft's original in `ComfyUI\models\Trellis2\original`. The compressed
  Q5 colour model produced rainbow noise. Shape stages use Q5 and work.
- **Add-on patches** (`patches\trellis-addon.patch`): a working compressed-weight Linear without
  the ComfyUI-GGUF add-on, and preference for files in `models\Trellis2\original`.
  Reapply with `git apply` after any update.
- **`--disable-mmap`**: without it ComfyUI crashed loading Z-Image (access violation).
- **PyTorch stays at 2.7.0 + cu128**: the prebuilt Windows wheels in `wheels\` were built for it.
  ComfyUI warns about this; ignore the warning.
- Versions: `patches\python-packages.txt`; ComfyUI `6fe8a346`, add-on `b3b9e951`.
  `triton-windows` and `onnxruntime` are needed; the `kernels` package must NOT be installed.

## Licenses to mention if the user wants to sell something

Z-Image-Turbo is Apache 2.0, TRELLIS.2 is MIT, Blender is GPL (tool only). DINOv3 has Meta's own
license (no military use). The add-on imports MeshLib, which has its own license; as far as we
know commercial use needs payment. Check before commercial use.

## Quality so far

Dragon (48 bones, flight loop and roar): good silhouette, wings and texture. Scales softer than
the picture at 512 resolution. The roar reads as a modest lunge. Generated metallic maps make
scales look like chrome; `MATERIAL` in `clips.py` overrides them.
Skeletons and clips are written per creature; nothing generates them automatically.

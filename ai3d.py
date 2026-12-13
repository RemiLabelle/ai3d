"""Prompt -> picture -> textured model -> rig -> animation. See CLAUDE.md.

  python ai3d.py images  NAME "PROMPT" [--seeds 1 2 3 4]
  python ai3d.py model   NAME --pick SEED      (or --image path\\to\\picture.png)
  python ai3d.py rig     NAME
  python ai3d.py animate NAME [--stills]
"""
import argparse, glob, json, os, shutil, subprocess, sys, time, urllib.error, urllib.request
from contextlib import contextmanager

ROOT = os.path.dirname(os.path.abspath(__file__))
COMFY = os.path.join(ROOT, "ComfyUI")
PIPE = os.path.join(ROOT, "pipeline")
PY = os.path.join(ROOT, "venv", "Scripts", "python.exe")
if not os.path.exists(PY):
    PY = sys.executable
URL = "http://127.0.0.1:8765"
FFMPEG = os.path.join(ROOT, "ffmpeg", "ffmpeg.exe")
if not os.path.exists(FFMPEG):
    FFMPEG = "ffmpeg"


def blender_exe():
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    found = sorted(glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe"))
    if not found:
        sys.exit("Blender not found; set the BLENDER environment variable.")
    return found[-1]


def creature(name):
    d = os.path.join(ROOT, "creatures", name)
    os.makedirs(d, exist_ok=True)
    return d


def blender(script, *args):
    cmd = [blender_exe(), "--background", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.join(PIPE, script), "--", *args]
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    for line in (r.stdout + r.stderr).splitlines():
        if line.startswith(("RIG", "DONE", "MESH", "Traceback", "  File")) or "Error" in line:
            print(line)
    if r.returncode:
        sys.exit(f"{script} failed")


@contextmanager
def comfy():
    """Run a private ComfyUI server for the duration of one stage."""
    env = dict(os.environ, HF_HUB_OFFLINE="1", HF_HOME=os.path.join(ROOT, "cache", "hf"),
               ATTN_BACKEND="sdpa", PYTHONUNBUFFERED="1", U2NET_HOME=os.path.join(ROOT, "cache", "u2net"))
    try:
        urllib.request.urlopen(URL + "/system_stats", timeout=2)
        sys.exit("Port 8765 is already in use; stop that server first.")
    except OSError:
        pass
    log = open(os.path.join(ROOT, "comfy.log"), "w")
    p = subprocess.Popen([PY, "main.py", "--listen", "127.0.0.1", "--port", "8765", "--disable-auto-launch", "--disable-mmap"],
                         cwd=COMFY, env=env, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(120):
            if p.poll() is not None:
                sys.exit("ComfyUI stopped during start-up; see comfy.log")
            try:
                urllib.request.urlopen(URL + "/system_stats", timeout=5)
                break
            except OSError:
                time.sleep(2)
        else:
            sys.exit("ComfyUI did not start; see comfy.log")
        yield
    finally:
        p.terminate()
        p.wait()
        log.close()


def queue(graph):
    body = json.dumps({"prompt": graph}).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(URL + "/prompt", body, {"Content-Type": "application/json"})))
    except urllib.error.HTTPError as e:
        sys.exit(e.read().decode())
    pid = r["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(URL + "/history/" + pid))
        if pid in h:
            break
        time.sleep(3)
    for kind, msg in h[pid]["status"].get("messages", []):
        if kind == "execution_error":
            sys.exit(f"{msg['node_type']}: {msg['exception_message']}\n{''.join(msg['traceback'])[-2000:]}")


def node(class_type, **inputs):
    return {"class_type": class_type, "inputs": inputs}


def images(a):
    d = creature(a.name)
    open(os.path.join(d, "prompt.txt"), "w", encoding="utf-8").write(a.prompt)
    made = []
    with comfy():
        for seed in a.seeds:
            prefix = f"{a.name}_{seed}"
            queue({
                "1": node("UNETLoader", unet_name="z_image_turbo_int8_convrot.safetensors", weight_dtype="default"),
                "2": node("CLIPLoader", clip_name="qwen_3_4b_fp4_mixed.safetensors", type="lumina2"),
                "3": node("VAELoader", vae_name="ae.safetensors"),
                "4": node("CLIPTextEncode", clip=["2", 0], text=a.prompt),
                "5": node("ConditioningZeroOut", conditioning=["4", 0]),
                "6": node("EmptySD3LatentImage", width=1024, height=1024, batch_size=1),
                "7": node("ModelSamplingAuraFlow", model=["1", 0], shift=3.0),
                "8": node("KSampler", model=["7", 0], seed=seed, steps=8, cfg=1.0, sampler_name="res_multistep",
                          scheduler="simple", positive=["4", 0], negative=["5", 0], latent_image=["6", 0], denoise=1.0),
                "9": node("VAEDecode", samples=["8", 0], vae=["3", 0]),
                "10": node("SaveImage", images=["9", 0], filename_prefix=prefix),
            })
            newest = max(glob.glob(os.path.join(COMFY, "output", prefix + "_*.png")), key=os.path.getmtime)
            out = os.path.join(d, f"picture_{seed}.png")
            shutil.copy(newest, out)
            made.append(out)
            print("picture", out, flush=True)
    subprocess.run([PY, os.path.join(PIPE, "sheet.py"), os.path.join(d, "pictures.png"), *made], check=True)
    print("Look at", os.path.join(d, "pictures.png"), "and pick a seed.")


def model(a):
    d = creature(a.name)
    src = a.image or os.path.join(d, f"picture_{a.pick}.png")
    cut = os.path.join(COMFY, "input", a.name + ".png")
    env = dict(os.environ, U2NET_HOME=os.path.join(ROOT, "cache", "u2net"))
    subprocess.run([PY, os.path.join(PIPE, "cut.py"), src, cut], check=True, env=env, capture_output=True)
    shutil.copy(cut, os.path.join(d, "cutout.png"))
    started = time.time()
    with comfy():
        queue({
            "1": node("Trellis2LoadImageWithTransparency_GGUF", image=a.name + ".png"),
            "2": node("Trellis2PreProcessImage_GGUF", image=["1", 2], padding=0, remove_background=False),
            "3": node("Trellis2LoadModel_GGUF", modelname="TRELLIS.2-4B", model_format="GGUF Q5_K_M", backend="sdpa",
                      device="cuda", low_vram=True, keep_models_loaded=False),
            "4": node("Trellis2MeshWithVoxelGenerator_GGUF", pipeline=["3", 0], image=["2", 0], seed=a.seed,
                      pipeline_type="512", sparse_structure_steps=12, shape_steps=12, texture_steps=12,
                      max_num_tokens=49152, sparse_structure_resolution=32, max_views=4,
                      generate_texture_slat=True, use_tiled_decoder=True, sampler="euler"),
            "5": node("Trellis2PostProcessAndUnWrapAndRasterizer_GGUF", mesh=["4", 0], bvh=["4", 1],
                      mesh_cluster_threshold_cone_half_angle_rad=60.0, mesh_cluster_refine_iterations=0,
                      mesh_cluster_global_iterations=1, mesh_cluster_smooth_strength=1, texture_size=2048,
                      remesh=True, remesh_band=1.0, remesh_project=0.0, target_face_num=a.faces,
                      simplify_method="Cumesh", fill_holes=True, texture_alpha_mode="OPAQUE",
                      dual_contouring_resolution="512", double_side_material=False, remove_floaters=True,
                      bake_on_vertices=False, use_custom_normals=False, uv_unwrap_method="Xatlas",
                      remove_inner_faces=True),
            "6": node("Trellis2ExportMesh_GGUF", trimesh=["5", 0], filename_prefix="3D/" + a.name, file_format="glb"),
        })
    made = [f for f in glob.glob(os.path.join(COMFY, "output", "3D", a.name + "_*.glb")) if os.path.getmtime(f) >= started]
    if not made:
        sys.exit("No model was written; see comfy.log")
    shutil.copy(max(made, key=os.path.getmtime), os.path.join(d, "model.glb"))
    blender("views.py", d)
    subprocess.run([PY, os.path.join(PIPE, "grid.py"), d], check=True)
    print("Model:", os.path.join(d, "model.glb"))
    print("Read front_grid.png, side_grid.png, top_grid.png, then write skeleton.py in", d)


def rig(a):
    d = creature(a.name)
    if not os.path.exists(os.path.join(d, "skeleton.py")):
        sys.exit(f"Write {d}\\skeleton.py first (see CLAUDE.md).")
    if not os.path.exists(os.path.join(d, "clean.blend")):
        blender("views.py", d)  # rebuild it from model.glb
    blender("rig.py", d)


def animate(a):
    d = creature(a.name)
    if not os.path.exists(os.path.join(d, "clips.py")):
        sys.exit(f"Write {d}\\clips.py first (see CLAUDE.md).")
    frames = os.path.join(d, "frames")
    shutil.rmtree(frames, ignore_errors=True)
    blender("animate.py", d, "stills" if a.stills else "full")
    for clip in sorted(os.listdir(frames)):
        fs = sorted(glob.glob(os.path.join(frames, clip, "*.png")))
        pick = fs if len(fs) <= 8 else fs[::len(fs) // 8][:8]
        sheet = os.path.join(d, f"sheet_{clip}.png")
        subprocess.run([PY, os.path.join(PIPE, "sheet.py"), sheet, *pick], check=True)
        print("check", sheet)
        if not a.stills:
            loop = os.path.exists(os.path.join(frames, clip, "loop"))
            out = os.path.join(d, f"{a.name}_{clip}.mp4")
            subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "30",
                            "-stream_loop", "3" if loop else "0", "-i", os.path.join(frames, clip, "%04d.png"),
                            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True)
            print("video", out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="stage", required=True)
    q = s.add_parser("images"); q.add_argument("name"); q.add_argument("prompt")
    q.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4]); q.set_defaults(fn=images)
    q = s.add_parser("model"); q.add_argument("name")
    g = q.add_mutually_exclusive_group(required=True); g.add_argument("--pick", type=int); g.add_argument("--image")
    q.add_argument("--seed", type=int, default=12345); q.add_argument("--faces", type=int, default=100000)
    q.set_defaults(fn=model)
    q = s.add_parser("rig"); q.add_argument("name"); q.set_defaults(fn=rig)
    q = s.add_parser("animate"); q.add_argument("name"); q.add_argument("--stills", action="store_true")
    q.set_defaults(fn=animate)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()

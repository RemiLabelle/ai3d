# ai3d

A local workflow that lets one AI coding agent turn an idea into a textured, rigged and animated
3D asset:

**prompt → picture (Z-Image-Turbo) → textured model (TRELLIS.2) → skeleton and animation (Blender)**

The first two steps are scripted. The agent writes the skeleton and the animations for each new
creature. [`CLAUDE.md`](CLAUDE.md) holds the instructions it follows.

![Dragon picture generated from the prompt](creatures/dragon/picture_3.png)

Results from that picture: [flight loop](creatures/dragon/dragon_fly.mp4),
[roar](creatures/dragon/dragon_roar.mp4).

## Usage

```powershell
.\venv\Scripts\python.exe ai3d.py images NAME "PROMPT"
.\venv\Scripts\python.exe ai3d.py model NAME --pick SEED
# the agent writes creatures\NAME\skeleton.py
.\venv\Scripts\python.exe ai3d.py rig NAME
# the agent writes creatures\NAME\clips.py
.\venv\Scripts\python.exe ai3d.py animate NAME
```

To try only the Blender half with the included dragon (needs Blender, Python with Pillow, and
ffmpeg for the videos; no GPU models):

```powershell
python ai3d.py rig dragon
```

```powershell
python ai3d.py animate dragon
```

## Worked examples

- `creatures/dragon`: prompt, picture, model, 48-bone skeleton, two animation clips.
- `creatures/crown`: a static object, which stops after the model step.

## Known limits

- Models are generated at 512 resolution; fine detail is softer than in the picture.
- Tested on one PC (Windows 11, RTX 3060 12 GB, 16 GB RAM, Blender 5.2).
- The install steps below record what was done on that PC. They have not been replayed on a fresh one.

## Install

Needs Windows, an NVIDIA GPU with 12 GB, Blender 5.2, Git, [uv](https://docs.astral.sh/uv/) and
roughly 25 GB of disk. Run from the repository folder, in PowerShell.

### Code

```powershell
git clone https://github.com/Comfy-Org/ComfyUI
git -C ComfyUI checkout 6fe8a34635f29664a0e2b12cc135c4426fe24dda
git clone https://github.com/Aero-Ex/ComfyUI-Trellis2-GGUF ComfyUI/custom_nodes/ComfyUI-Trellis2
git -C ComfyUI/custom_nodes/ComfyUI-Trellis2 checkout b3b9e951874c5fb5c936566c93b908299be08b2c
git -C ComfyUI/custom_nodes/ComfyUI-Trellis2 apply ..\..\..\patches\trellis-addon.patch
```

### Python

Download these five files from
[visualbruno/ComfyUI-Trellis2](https://github.com/visualbruno/ComfyUI-Trellis2/tree/main/wheels/Windows/Torch270)
into `wheels\`. They are compiled community builds.

- `cumesh-1.0-cp311-cp311-win_amd64.whl`
- `nvdiffrast-0.4.0-cp311-cp311-win_amd64.whl`
- `nvdiffrec_render-0.0.0-cp311-cp311-win_amd64.whl`
- `flex_gemm-0.0.1-cp311-cp311-win_amd64.whl`
- `o_voxel-0.0.1-cp311-cp311-win_amd64.whl`

```powershell
uv venv venv --python 3.11
$py = "venv\Scripts\python.exe"
uv pip install --python $py torch==2.7.0 torchvision==0.22.0 torchaudio==2.7.0 --index-url https://download.pytorch.org/whl/cu128
Set-Content constraints.txt "torch==2.7.0+cu128`ntorchvision==0.22.0+cu128" -Encoding ascii
uv pip install --python $py -r ComfyUI\requirements.txt -c constraints.txt --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
uv pip install --python $py --no-deps (Get-ChildItem wheels\*.whl).FullName
uv pip install --python $py -r ComfyUI\custom_nodes\ComfyUI-Trellis2\requirements.txt -c constraints.txt --extra-index-url https://download.pytorch.org/whl/cu128 --index-strategy unsafe-best-match
uv pip install --python $py plyfile easydict zstandard onnxruntime "triton-windows>=3.3,<3.4"
uv pip uninstall --python $py kernels
```

The exact versions used are in `patches/python-packages.txt`.

### Models

Paths are under `ComfyUI\models`. Keep the folder names from the source repository.

| Put in | Files | Source |
|---|---|---|
| `Trellis2\` | `pipeline.json`; `.json` and `.safetensors` of `ss_dec_conv3d_16l8_fp16` (`decoders\Stage1`), `shape_dec_next_dc_f16c32_fp16` and `tex_dec_next_dc_f16c32_fp16` (`decoders\Stage2`), `shape_enc_next_dc_f16c32_fp16` (`encoders`) | [Aero-Ex/Trellis2-GGUF](https://huggingface.co/Aero-Ex/Trellis2-GGUF) |
| `Trellis2\refiner`, `Trellis2\shape` | `.json` and `_Q5_K_M.gguf` of `ss_flow_img_dit_1_3B_64_bf16` and `slat_flow_img2shape_dit_1_3B_512_bf16` | same |
| `Trellis2\texture` | `slat_flow_imgshape2tex_dit_1_3B_512_bf16.json` | same |
| `Trellis2\original` | `.json` and `.safetensors` of `slat_flow_imgshape2tex_dit_1_3B_512_bf16` | [microsoft/TRELLIS.2-4B](https://huggingface.co/microsoft/TRELLIS.2-4B/tree/main/ckpts) |
| `facebook\dinov3-vitl16-pretrain-lvd1689m` | `model.safetensors`, `config.json`, `preprocessor_config.json` | [Meta's DINOv3](https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m) (accept the terms there) |
| `diffusion_models` | `z_image_turbo_int8_convrot.safetensors` | [Comfy-Org/z_image_turbo](https://huggingface.co/Comfy-Org/z_image_turbo) |
| `text_encoders` | `qwen_3_4b_fp4_mixed.safetensors` | same |
| `vae` | `ae.safetensors` | same |

The background remover downloads its own model on first use. For videos, put `ffmpeg.exe` in
`ffmpeg\` or on `PATH`.

## Licenses

This repository is released under the [MIT License](LICENSE). The tools it uses have their own:
Z-Image-Turbo (Apache 2.0), TRELLIS.2 (MIT), the TRELLIS add-on patched by `patches/` (MIT),
DINOv3 (Meta's DINOv3 license, no military use), Blender (GPL). The add-on imports MeshLib, which
has its own license; check it before commercial use. The crown model was generated from a sample
picture in [microsoft/TRELLIS.2](https://github.com/microsoft/TRELLIS.2).

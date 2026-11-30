# Generation Pipeline - Castle 3D Comparison

Pipeline to generate and compare 3D models from single castle images using two image-to-3D models:

- **OpenLRM**: open-source implementation of the Large Reconstruction Model (LRM)
- **TripoSR**: fast 3D object reconstruction from a single image

Each model runs in its own Python virtual environment, because their dependencies conflict (e.g. `transformers`, `numpy`, `trimesh` versions).

## Status

| Component | State |
|---|---|
| Repository cleanup | Done |
| Environment setup (`setup.py`) | Done |
| OpenLRM inference | Working (verified on CPU) |
| TripoSR inference | Working (verified on CPU, incl. texture baking) |
| Side-by-side comparison (`tools/to_glb.py` + `viewer/compare.html`) | Working |
| Pipeline orchestrator (`run_pipeline.py`, `config.yaml`) | **Not implemented yet** |

Verified on Windows 11, Python 3.12.10, PyTorch 2.15.0 (CPU build), using `data/examples/hydrant.png`:

| Model | Time (CPU) | Output |
|---|---|---|
| OpenLRM (`openlrm-mix-base-1.1`) | ~75 s total, ~55 s inference | `.ply`, ~252k vertices, vertex colors |
| TripoSR (`stabilityai/TripoSR`, mc-resolution 256) | ~35 s after model load | `.obj`, ~39k vertices, watertight, vertex colors |

## Project Structure

```
generation-pipeline/
├── subprojects/
│   ├── openlrm/            # OpenLRM source (inference code + configs)
│   │   └── .venv-openlrm/  # created by setup.py (git-ignored)
│   └── triposr/            # TripoSR source (patched, see below)
│       └── .venv-triposr/  # created by setup.py (git-ignored)
├── data/
│   ├── examples/           # Sample input (hydrant.png) for smoke tests
│   └── castle_images/      # Your input images (git-ignored)
├── outputs/                # Generated meshes (git-ignored)
│   └── compare/            # Converted GLBs for the viewer (default of to_glb.py)
├── tools/
│   └── to_glb.py           # Converts a generated mesh to GLB for the viewer
├── viewer/
│   └── compare.html        # Side-by-side 3D comparison page (open in browser)
├── setup.py                # Creates both venvs and installs dependencies
└── config.example.yaml     # Draft config for the future orchestrator
```

## Setup

**Requirements**: Python 3.11 or 3.12 (newer Python versions may not have PyTorch wheels yet). No C++ compiler is needed.

```bash
# From the project root (Windows, macOS, Linux)
python setup.py                  # both models
python setup.py --openlrm-only   # only OpenLRM
python setup.py --triposr-only   # only TripoSR
python setup.py --verbose        # show pip output
```

This will:

- Create `subprojects/openlrm/.venv-openlrm` and `subprojects/triposr/.venv-triposr`
- Install PyTorch (CPU build by default) and each project's `requirements.txt`
- Create `data/castle_images/` and `outputs/`

A venv that already exists and can `import torch` is skipped. To force a reinstall, delete the venv folder first.

Model weights are downloaded from Hugging Face on the first run (into `~/.cache/huggingface/`), so the first inference takes longer.

## Running the Models

Until the orchestrator exists, run each model directly with its own venv. Commands are shown for Windows; on macOS/Linux use `.venv-*/bin/python` instead of `.venv-*\Scripts\python.exe`.

### OpenLRM

```powershell
cd subprojects/openlrm
.venv-openlrm\Scripts\python.exe -m openlrm.launch infer.lrm `
    --infer configs/infer-b.yaml `
    model_name=zxhezexin/openlrm-mix-base-1.1 `
    image_input=../../data/examples/hydrant.png `
    export_mesh=true export_video=false `
    mesh_dump=../../outputs/openlrm
```

- `image_input` can be a single image or a folder of images.
- Use `configs/infer-s.yaml` / `infer-l.yaml` with the matching small / large model.
- `export_video=true` renders a 160-frame turntable video, which is slow on CPU. Set `video_dump=...` for its output folder.
- Without `mesh_dump` / `video_dump`, outputs go to `dumps/<model_name>/` inside `subprojects/openlrm`.
- OpenLRM does **not** remove backgrounds during CLI inference. Use RGBA images or images with a white background.

### TripoSR

```powershell
cd subprojects/triposr
.venv-triposr\Scripts\python.exe run.py ../../data/examples/hydrant.png `
    --device cpu `
    --output-dir ../../outputs/triposr
```

Useful options:

- `--mc-resolution 256`: marching cubes resolution (higher = finer mesh, slower)
- `--bake-texture --texture-resolution 2048`: export a UV-textured mesh + `texture.png` instead of vertex colors
- `--no-remove-bg`: skip the automatic background removal (rembg)
- `--model-save-format obj|glb`
- `--device cuda:0`: falls back to CPU automatically if CUDA is unavailable

Outputs go to `<output-dir>/<image index>/mesh.obj` (plus `input.png`, the preprocessed input).

## Comparing the Results

### Quick way: one command

[tools/generate_and_compare.py](tools/generate_and_compare.py) runs both models and the GLB conversion (step 1 below) for one or more images, one after another. It only uses the standard library, so plain `python` works:

```powershell
python tools/generate_and_compare.py data/examples/hydrant.png
python tools/generate_and_compare.py data/castle_images          # every image in the folder
python tools/generate_and_compare.py data/castle_images --models triposr
```

Options: `--models openlrm triposr` (default both), `--no-remove-bg` (for images that are already background-free), `--open` (opens the viewer at the end). Takes ~2.5 min per image on CPU. Raw outputs go to `outputs/openlrm/<name>/` and `outputs/triposr/<name>/0/`, viewer files to `outputs/compare/`. Then continue with step 2.

This is a stopgap for testing; the planned pipeline (below) will replace it.

### 1. Convert to GLB

The viewer needs GLB files with matching names. `tools/to_glb.py` converts a mesh, rotates it into a shared orientation (upright, input view facing the camera), centers it and scales it to unit size, so both models appear the same way. It only needs `trimesh`, so run it with the Python of either venv (from the project root):

```powershell
$py = "subprojects\triposr\.venv-triposr\Scripts\python.exe"

& $py tools/to_glb.py outputs/openlrm/hydrant.ply --model openlrm
& $py tools/to_glb.py outputs/triposr/0/mesh.obj --model triposr --name hydrant --image data/examples/hydrant.png
```

Result (default output folder `outputs/compare/`, change with `--out`):

```
outputs/compare/
├── hydrant_openlrm.glb
├── hydrant_triposr.glb
└── hydrant_input.png      # from --image (optional)
```

- `--name` sets the prefix. It defaults to the input file name, so it's required for TripoSR (`mesh.obj`).
- `--image` copies the input image next to the meshes so the viewer shows it too. Pass it once per image.
- Existing files with the same name are overwritten.

### 2. Open the viewer

Open [viewer/compare.html](viewer/compare.html) in a browser (double-click, no server needed), click **Select folder** and choose `outputs/compare`. Alternatively use **Select files** or drag the files onto the page.

- The dropdown (or the ← / → keys) switches between images.
- **Link cameras**: rotating or zooming one mesh moves the other the same way.
- **Auto-rotate** turns all meshes in sync. **Reset view** returns to the front view.
- Files are paired by name: `<name>_<model>.glb` and `<name>_input.png|jpg|webp`. Any model suffix works, so a third method shows up automatically (add its orientation to `ORIENTATIONS` in `to_glb.py`).
- The page loads the `<model-viewer>` library from a CDN, so it needs internet access.

## Local Modifications to the Upstream Code

### TripoSR: `torchmcubes` replaced by `PyMCubes`

Upstream TripoSR installs `torchmcubes` from GitHub, which compiles C++/CUDA code and fails on Windows without the Visual Studio Build Tools. [subprojects/triposr/tsr/models/isosurface.py](subprojects/triposr/tsr/models/isosurface.py) now uses `torchmcubes` if it is installed and otherwise falls back to `PyMCubes` (prebuilt wheels). The fallback produces an equivalent mesh (same axis order, outward-facing normals).

`requirements.txt` additionally lists:

- `PyMCubes`: the marching cubes fallback
- `onnxruntime`: required by `rembg` (plain `rembg` does not install a runtime)

### OpenLRM: unused optional dependencies

`rembg`, `megfile` and `optimum` are listed in OpenLRM's `requirements.txt` but are not installed in the current venv (their GPU extras fail to install on a CPU-only setup). They are only needed for the Gradio demo (`app.py`), the OpenLRM preprocessing utility, and training datasets, **not** for CLI inference.

## Input Images

Put castle images in `data/castle_images/`:

```
data/castle_images/
├── castle1.png
├── castle2.jpg
└── ...
```

For a fair comparison, remove backgrounds **before** feeding images to both models (OpenLRM does not do it itself). Tools:

- [Rembg](https://github.com/danielgatis/rembg) (Python CLI, already installed in `.venv-triposr`)
- [Clipdrop](https://clipdrop.co/) (web)
- [Remove.bg](https://www.remove.bg/) (web)

Then run TripoSR with `--no-remove-bg` so both models get identical input.

## Planned Pipeline

The goal is a single entry point (`python run_pipeline.py --config config.yaml`) that runs both models on all images in `data/castle_images/` with settings from `config.yaml` (see [config.example.yaml](config.example.yaml) for the draft), and writes:

```
outputs/
└── castle1/
    ├── meshes_openlrm/castle1.ply
    ├── meshes_triposr/castle1.obj
    └── metrics.json        # generation time, vertex/face counts
```

Planned steps:

- `remove_background`: implemented separately
- `openlrm_generate`, `triposr_generate`: wrap the commands above (each in its own venv via subprocess)
- `report`: run `tools/to_glb.py` on all results for `viewer/compare.html`
- Later, optionally: fixed-perspective renders (e.g. headless Blender) for documentation

### Comparison Strategy

1. Same input images (backgrounds pre-removed)
2. Comparable settings for both models
3. Render from fixed perspectives in Blender
4. Manual inspection of mesh quality

Metrics: generation time, mesh complexity (vertex/face count), visual mesh quality, backside plausibility.

## GPU Support (optional)

Both venvs currently use the CPU build of PyTorch. To use an NVIDIA GPU, reinstall PyTorch with CUDA in each venv (pick the index URL matching your CUDA version from [pytorch.org](https://pytorch.org/get-started/locally/)):

```powershell
subprojects\openlrm\.venv-openlrm\Scripts\python.exe -m pip install --force-reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu124
subprojects\triposr\.venv-triposr\Scripts\python.exe -m pip install --force-reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu124
```

Not tested yet. Note that GPUs with little VRAM (e.g. 4 GB) may need lower settings (smaller `--chunk-size` for TripoSR, smaller model / `mesh_size` for OpenLRM).

## Troubleshooting

**Recreate a virtual environment**

```powershell
Remove-Item -Recurse -Force subprojects\triposr\.venv-triposr
python setup.py --triposr-only
```

**Quick environment check**: should print the torch version without errors:

```powershell
subprojects\openlrm\.venv-openlrm\Scripts\python.exe -c "import torch, openlrm.runners.infer.lrm; print(torch.__version__)"
subprojects\triposr\.venv-triposr\Scripts\python.exe -c "import torch, tsr.system, rembg; print(torch.__version__)"
```

(Run each from inside the corresponding `subprojects/...` folder so the project package is importable.)

**`ModuleNotFoundError: No module named 'onnxruntime'`** (TripoSR): `pip install onnxruntime` in `.venv-triposr`.

## References

- [OpenLRM GitHub](https://github.com/3DTopia/OpenLRM)
- [TripoSR GitHub](https://github.com/VAST-AI-Research/TripoSR)
- [LRM Paper](https://arxiv.org/abs/2311.04400)
- [TripoSR Paper](https://arxiv.org/abs/2403.02151)

## License

- OpenLRM: Apache 2.0 (code), see `subprojects/openlrm/LICENSE*` for weights
- TripoSR: MIT
- Model weights: see the individual model cards on Hugging Face

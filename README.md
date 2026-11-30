# Generation Pipeline - Castle 3D Comparison

Automated pipeline to generate and compare 3D models using **OpenLRM** and **TripoSR** for castle images.

## Overview

This pipeline automates 3D reconstruction of castle images using two state-of-the-art models:
- **OpenLRM**: Large Reconstruction Model (open-source implementation)
- **TripoSR**: Fast 3D Object Reconstruction from a Single Image

## Project Structure

```
generation-pipeline/
├── subprojects/           # Model source code (minimal setup)
│   ├── openlrm/          # OpenLRM source
│   └── triposr/          # TripoSR source
├── data/
│   └── castle_images/    # Input images (add your images here)
├── outputs/              # Generated meshes and metrics
├── tasks/                # Pipeline step implementations
├── orchestrator.py       # Task runner core
├── run_pipeline.py       # Main entry point
├── setup.ps1             # Setup script
└── config.example.yaml   # Configuration template
```

## Quick Start

### 1. First-Time Setup

**Requirements**: Python 3.11 or 3.12 (Python 3.14+ is not yet supported by PyTorch)

```bash
# From project root directory (works on Windows, Mac, Linux)
python setup.py

# Or specific setup:
python setup.py --openlrm-only    # Only OpenLRM
python setup.py --triposr-only    # Only TripoSR
python setup.py --verbose         # Verbose output
```

This will:
- Create virtual environments (`.venv-openlrm` and `.venv-triposr`)
- Install PyTorch 2.15.0 (CPU-only by default)
- Install all dependencies for both models
- Create `data/castle_images/` and `outputs/` directories

**Setup Performance**: 
- First run: ~5-10 minutes (downloads PyTorch ~127 MB + other packages)
- Subsequent runs: <1 second (skips if already installed)

**GPU Support**: If you have an NVIDIA GPU and want CUDA support after initial setup:
```bash
# OpenLRM:
source subprojects/openlrm/.venv-openlrm/bin/activate  # or Scripts\activate on Windows
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# TripoSR:
source subprojects/triposr/.venv-triposr/bin/activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```
(Replace `cu118` with your CUDA version: `cu121` for CUDA 12.1, etc.)
subprojects/openlrm/.venv-openlrm/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# TripoSR:
subprojects/triposr/.venv-triposr/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

Or manually setup (if setup.py fails):
```bash
cd subprojects/openlrm
python -m venv .venv-openlrm
.venv-openlrm/bin/pip install -r requirements.txt  # Linux/Mac
.venv-openlrm\Scripts\pip install -r requirements.txt  # Windows
```

### 2. Add Your Images

Copy your castle images to `data/castle_images/`:
```
data/castle_images/
├── castle1.png
├── castle2.jpg
└── ...
```

**Note**: Images should ideally have the background removed (white/transparent background). See [Background Removal](#background-removal) if needed.

### 3. Configure Pipeline

```powershell
cp config.example.yaml config.yaml
# Edit config.yaml with your preferences
```

### 4. Run Pipeline

```powershell
python run_pipeline.py --config config.yaml
```

## Configuration

See [config.example.yaml](config.example.yaml) for all options.

### Quality Presets

```yaml
openlrm:
  quality_preset: "medium"  # low / medium / high

triposr:
  quality_preset: "medium"  # low / medium / high
```

**Presets** trade off between speed and quality:
- **low**: Fast, lower VRAM usage, lower quality
- **medium**: Balanced (default)
- **high**: Best quality, requires more VRAM, slower

### Hardware Settings

```yaml
device: "cuda:0"            # cuda:0, cuda:1, cpu
```

## Output

Generated files are organized by image:

```
outputs/
├── castle1/
│   ├── meshes_openlrm/
│   │   └── castle1.ply      # 3D mesh (OpenLRM)
│   ├── meshes_triposr/
│   │   └── castle1.obj      # 3D mesh (TripoSR)
│   └── metrics.json         # Generation time, stats
└── castle2/
    └── ...
```

## Background Removal

Images should have transparent or white backgrounds for best results.

**Tools to remove backgrounds:**
- [Rembg](https://github.com/danielgatis/rembg) (Python CLI)
- [Clipdrop](https://clipdrop.co/) (Web-based)
- [Remove.bg](https://www.remove.bg/) (Online service)

## Pipeline Steps (Current)

Currently implemented:
- ✅ **openlrm_generate** - Generate 3D model with OpenLRM
- ✅ **triposr_generate** - Generate 3D model with TripoSR

Planned:
- 🔄 **blender_render** - Custom Blender rendering from 6 perspectives
- 🔄 **comparison_report** - Automated quality comparison

## Comparison Strategy

For fair model comparison:
1. Same input images (backgrounds pre-removed)
2. Both models generate meshes with identical settings
3. Render from fixed perspectives in Blender (custom pipeline)
4. Manual inspection of mesh quality

**Metrics tracked:**
- Generation time
- Mesh complexity (vertex/face count)
- Mesh quality (subjective visual inspection)
- Backside plausibility

## Troubleshooting

### Virtual Environment Issues

```powershell
# Remove and recreate
rm -r subprojects/openlrm/.venv-openlrm
rm -r subprojects/triposr/.venv-triposr
.\setup.ps1
```

### CUDA/PyTorch Issues

```powershell
# Check CUDA version
nvidia-smi

# Reinstall PyTorch for your CUDA version
# Edit setup.ps1 or manually:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

## References

- [OpenLRM GitHub](https://github.com/3DTopia/OpenLRM)
- [TripoSR GitHub](https://github.com/VAST-AI-Research/TripoSR)
- [LRM Paper](https://arxiv.org/abs/2311.04400)
- [TripoSR Paper](https://arxiv.org/abs/2403.02151)

## License

- OpenLRM: Apache 2.0
- TripoSR: MIT
- Model weights: See individual project licenses

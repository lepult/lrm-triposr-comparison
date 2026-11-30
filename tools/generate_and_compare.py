#!/usr/bin/env python3
"""
Quick test chain: generate meshes with OpenLRM and TripoSR for one or more
images, then convert them for viewer/compare.html.

Not the real pipeline, just the existing commands run one after another.
Standard library only, so run it with any Python 3 (from the project root):

  python tools/generate_and_compare.py data/examples/hydrant.png
  python tools/generate_and_compare.py data/castle_images            # all images in a folder
  python tools/generate_and_compare.py img1.png img2.png --models triposr

Outputs:
  outputs/openlrm/<name>/<name>.ply
  outputs/triposr/<name>/0/mesh.obj
  outputs/compare/<name>_openlrm.glb, <name>_triposr.glb, <name>_input.<ext>
"""

import argparse
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MODELS = ["openlrm", "triposr"]


def venv_python(project: str, venv: str) -> Path:
    base = ROOT / "subprojects" / project / venv
    exe = base / "Scripts" / "python.exe" if sys.platform == "win32" else base / "bin" / "python"
    if not exe.exists():
        sys.exit(f"error: {exe} not found, run 'python setup.py' first")
    return exe


def image_name(path: Path) -> str:
    return path.stem   # e.g. "WhatsApp Image 2026-11-30 at 22.23.21(1)"


def collect_images(inputs: list[Path]) -> list[Path]:
    images = []
    for p in inputs:
        if p.is_dir():
            images += sorted(f for f in p.iterdir() if f.suffix.lower() in IMAGE_EXTS)
        elif p.is_file():
            images.append(p)
        else:
            sys.exit(f"error: not found: {p}")
    if not images:
        sys.exit("error: no images found")
    names = [image_name(i) for i in images]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        sys.exit(f"error: several images map to the same name: {', '.join(sorted(dupes))}")
    return [i.resolve() for i in images]


def run(label: str, cmd: list, cwd: Path) -> tuple[bool, float]:
    print(f"\n=== {label}", flush=True)
    start = time.time()
    ok = subprocess.run([str(c) for c in cmd], cwd=cwd).returncode == 0
    elapsed = time.time() - start
    print(f"--- {label}: {'OK' if ok else 'FAILED'} ({elapsed:.0f} s)", flush=True)
    return ok, elapsed


def generate_openlrm(img: Path, name: str):
    # OpenLRM names its output after the text before the first dot of the image
    # name ("a.b.png" -> "a.ply"), so give every image its own folder to avoid
    # collisions between images like "photo 22.15.03.jpg" and "photo 22.16.40.jpg".
    out_dir = OUT / "openlrm" / name
    ok, t = run(f"OpenLRM  {img.name}", [
        venv_python("openlrm", ".venv-openlrm"), "-m", "openlrm.launch", "infer.lrm",
        "--infer", "configs/infer-b.yaml",
        "model_name=zxhezexin/openlrm-mix-base-1.1",
        f"image_input={img.as_posix()}",
        "export_mesh=true", "export_video=false",
        f"mesh_dump={out_dir.as_posix()}",
    ], cwd=ROOT / "subprojects" / "openlrm")
    return ok, t, out_dir / f"{img.name.split('.')[0]}.ply"


def generate_triposr(img: Path, name: str, no_remove_bg: bool):
    out_dir = OUT / "triposr" / name
    cmd = [venv_python("triposr", ".venv-triposr"), "run.py", img, "--output-dir", out_dir]
    if no_remove_bg:
        cmd.append("--no-remove-bg")
    ok, t = run(f"TripoSR  {img.name}", cmd, cwd=ROOT / "subprojects" / "triposr")
    return ok, t, out_dir / "0" / "mesh.obj"


def convert(mesh: Path, model: str, name: str, img: Path) -> bool:
    ok, _ = run(f"Convert  {name}_{model}", [
        venv_python("triposr", ".venv-triposr"), ROOT / "tools" / "to_glb.py",
        mesh, "--model", model, "--name", name, "--image", img,
        "--out", OUT / "compare",
    ], cwd=ROOT)
    return ok


def main():
    p = argparse.ArgumentParser(
        description="Generate meshes with OpenLRM and TripoSR and convert them for the viewer.")
    p.add_argument("inputs", nargs="+", type=Path, help="image file(s) and/or folder(s)")
    p.add_argument("--models", nargs="+", choices=MODELS, default=MODELS,
                   help="which models to run (default: both)")
    p.add_argument("--no-remove-bg", action="store_true",
                   help="disable TripoSR's built-in background removal "
                        "(use when images are already background-free)")
    p.add_argument("--open", action="store_true", help="open viewer/compare.html when done")
    args = p.parse_args()

    images = collect_images(args.inputs)
    print(f"{len(images)} image(s), models: {', '.join(args.models)}")

    results = []   # (name, model, status, seconds)
    for img in images:
        name = image_name(img)
        for model in args.models:
            if model == "openlrm":
                ok, t, mesh = generate_openlrm(img, name)
            else:
                ok, t, mesh = generate_triposr(img, name, args.no_remove_bg)
            if ok and not mesh.exists():
                print(f"error: expected output not found: {mesh}")
                ok = False
            if ok:
                status = "OK" if convert(mesh, model, name, img) else "conversion failed"
            else:
                status = "generation failed"
            results.append((name, model, status, t))

    print("\n=== Summary")
    for name, model, status, t in results:
        print(f"  {name:<24} {model:<8} {status:<18} {t:6.0f} s")
    print(f"\nViewer: open viewer/compare.html and select {OUT / 'compare'}")
    if args.open:
        webbrowser.open((ROOT / "viewer" / "compare.html").as_uri())

    sys.exit(0 if all(r[2] == "OK" for r in results) else 1)


if __name__ == "__main__":
    main()

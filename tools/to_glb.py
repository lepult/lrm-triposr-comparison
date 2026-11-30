#!/usr/bin/env python3
"""
Convert a generated mesh (OpenLRM .ply, TripoSR .obj/.glb) to a GLB file for
viewer/compare.html.

Output: <out>/<name>_<model>.glb, e.g. outputs/compare/hydrant_openlrm.glb.
The mesh is rotated into a shared orientation (glTF convention: Y up, front of
the object facing +Z, i.e. towards the default viewer camera), centered, and
scaled so its largest side is 1. That way both models appear upright, facing
the same way, and the same size.

Needs only numpy + trimesh, so it runs with the Python of either model venv:

  subprojects/triposr/.venv-triposr/Scripts/python.exe tools/to_glb.py \
      outputs/openlrm/hydrant.ply --model openlrm

  subprojects/triposr/.venv-triposr/Scripts/python.exe tools/to_glb.py \
      outputs/triposr/0/mesh.obj --model triposr --name hydrant \
      --image data/examples/hydrant.png
"""

import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "outputs" / "compare"

# Rotation from each model's output frame into the viewer frame
# (Y up, object front facing +Z). Rows are the new x, y, z axes.
# Determined by rendering the sample hydrant along every axis and matching
# the view that shows the input image's side.
ORIENTATIONS = {
    # Z up, front (input view) towards -Y  ->  -90 deg about X
    "openlrm": [[1, 0, 0],
                [0, 0, 1],
                [0, -1, 0]],
    # Z up, front (input view) towards +X  ->  axes (x, y, z) := (y, z, x)
    "triposr": [[0, 1, 0],
                [0, 0, 1],
                [1, 0, 0]],
}


def srgb_to_linear(c: np.ndarray) -> np.ndarray:
    """glTF vertex colors are linear; the models output sRGB values."""
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def convert(src: Path, model: str, dst: Path) -> trimesh.Trimesh:
    mesh = trimesh.load(src, force="mesh", process=False)
    if not isinstance(mesh, trimesh.Trimesh) or len(mesh.faces) == 0:
        sys.exit(f"error: no mesh found in {src}")

    # 1. orientation
    if model in ORIENTATIONS:
        T = np.eye(4)
        T[:3, :3] = ORIENTATIONS[model]
        mesh.apply_transform(T)
    else:
        print(f"warning: no orientation known for model '{model}', "
              f"leaving axes unchanged (known: {', '.join(ORIENTATIONS)})")

    # 2. center + unit size
    mesh.apply_translation(-mesh.bounds.mean(axis=0))
    mesh.apply_scale(1.0 / mesh.extents.max())

    # 3. colors: vertex colors must be linear in glTF (textures are fine as-is)
    if mesh.visual.kind == "vertex":
        rgba = mesh.visual.vertex_colors.astype(np.float64)
        rgba[:, :3] = srgb_to_linear(rgba[:, :3]) * 255.0
        mesh.visual.vertex_colors = np.round(rgba).astype(np.uint8)

    # 4. export with smooth vertex normals (otherwise the viewer shades flat)
    _ = mesh.vertex_normals
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(trimesh.exchange.gltf.export_glb(
        trimesh.Scene(mesh), include_normals=True))
    return mesh


def main():
    p = argparse.ArgumentParser(
        description="Convert a generated mesh to GLB for viewer/compare.html.")
    p.add_argument("mesh", type=Path, help="input mesh (.ply, .obj, .glb, ...)")
    p.add_argument("--model", required=True,
                   help=f"model that produced the mesh ({', '.join(ORIENTATIONS)}); "
                        "used as file suffix and to pick the orientation")
    p.add_argument("--name", help="image name used as file prefix "
                                  "(default: input file name, e.g. hydrant.ply -> hydrant)")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT,
                   help=f"output folder (default: {DEFAULT_OUT.relative_to(ROOT)})")
    p.add_argument("--image", type=Path,
                   help="optional input image, copied as <name>_input.<ext> "
                        "so the viewer shows it next to the meshes")
    args = p.parse_args()

    if not args.mesh.is_file():
        sys.exit(f"error: file not found: {args.mesh}")
    model = args.model.lower()
    name = args.name or args.mesh.stem
    if not args.name and name.lower() == "mesh":
        sys.exit("error: input is named 'mesh' (TripoSR output), "
                 "pass the image name with --name, e.g. --name hydrant")
    if "_" in model:
        sys.exit("error: --model must not contain '_' (it separates name and model)")

    dst = args.out / f"{name}_{model}.glb"
    mesh = convert(args.mesh, model, dst)
    print(f"wrote {dst}  ({len(mesh.vertices):,} vertices, {len(mesh.faces):,} faces, "
          f"{dst.stat().st_size / 1e6:.1f} MB)")

    if args.image:
        if not args.image.is_file():
            sys.exit(f"error: image not found: {args.image}")
        img_dst = args.out / f"{name}_input{args.image.suffix.lower()}"
        shutil.copyfile(args.image, img_dst)
        print(f"wrote {img_dst}")


if __name__ == "__main__":
    main()

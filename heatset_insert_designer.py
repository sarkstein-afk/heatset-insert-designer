#!/usr/bin/env python3
"""Heat-Set Insert & Metric Screw 3D-Print Clearance Designer (MIT).

Zero external dependencies (pure Python 3 standard library).
Covers M2, M2.5, M3, M4, M5, M6 standard brass heat-set inserts (CNC Kitchen / Ruthex / Voron spec),
self-tapping PLA/PETG bores, through-holes, counterbores, hex-nut traps, and watertight binary STL gauge export.
"""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path
from typing import Dict, List

METRIC_SPECS: Dict[str, Dict[str, float]] = {
    "M2": {
        "nominal_mm": 2.0,
        "insert_hole_id_mm": 3.2,
        "insert_boss_min_od_mm": 6.4,
        "insert_depth_mm": 4.5,
        "self_tap_hole_mm": 1.75,
        "clearance_close_mm": 2.2,
        "clearance_normal_mm": 2.4,
        "shcs_head_od_mm": 4.2,
        "hex_nut_af_mm": 4.25,
    },
    "M2.5": {
        "nominal_mm": 2.5,
        "insert_hole_id_mm": 3.7,
        "insert_boss_min_od_mm": 7.5,
        "insert_depth_mm": 5.5,
        "self_tap_hole_mm": 2.2,
        "clearance_close_mm": 2.7,
        "clearance_normal_mm": 2.9,
        "shcs_head_od_mm": 4.9,
        "hex_nut_af_mm": 5.25,
    },
    "M3": {
        "nominal_mm": 3.0,
        "insert_hole_id_mm": 4.3,
        "insert_boss_min_od_mm": 8.4,
        "insert_depth_mm": 6.2,
        "self_tap_hole_mm": 2.7,
        "clearance_close_mm": 3.2,
        "clearance_normal_mm": 3.4,
        "shcs_head_od_mm": 5.9,
        "hex_nut_af_mm": 5.75,
    },
    "M4": {
        "nominal_mm": 4.0,
        "insert_hole_id_mm": 5.6,
        "insert_boss_min_od_mm": 10.6,
        "insert_depth_mm": 8.5,
        "self_tap_hole_mm": 3.6,
        "clearance_close_mm": 4.3,
        "clearance_normal_mm": 4.5,
        "shcs_head_od_mm": 7.5,
        "hex_nut_af_mm": 7.25,
    },
    "M5": {
        "nominal_mm": 5.0,
        "insert_hole_id_mm": 6.4,
        "insert_boss_min_od_mm": 12.2,
        "insert_depth_mm": 10.0,
        "self_tap_hole_mm": 4.5,
        "clearance_close_mm": 5.3,
        "clearance_normal_mm": 5.5,
        "shcs_head_od_mm": 9.0,
        "hex_nut_af_mm": 8.25,
    },
    "M6": {
        "nominal_mm": 6.0,
        "insert_hole_id_mm": 8.0,
        "insert_boss_min_od_mm": 15.0,
        "insert_depth_mm": 13.0,
        "self_tap_hole_mm": 5.4,
        "clearance_close_mm": 6.4,
        "clearance_normal_mm": 6.6,
        "shcs_head_od_mm": 10.6,
        "hex_nut_af_mm": 10.3,
    },
}

MATERIAL_COMPENSATION = {
    "PLA": 0.0,
    "PETG": 0.05,
    "ABS": 0.12,
    "ASA": 0.12,
    "PA-CF": 0.08,
}


def lookup_spec(size: str, material: str = "PLA", wall_perimeters: int = 4) -> Dict[str, object]:
    key = size.upper().strip()
    if key not in METRIC_SPECS:
        raise ValueError(f"Unsupported metric size '{size}'. Supported: {', '.join(METRIC_SPECS)}")
    mat = material.upper().strip()
    comp = MATERIAL_COMPENSATION.get(mat, 0.0)
    base = dict(METRIC_SPECS[key])
    adj_hole = round(base["insert_hole_id_mm"] + comp, 2)
    min_wall_mm = round(max(1.6, wall_perimeters * 0.42), 2)
    recommended_boss_od = round(max(base["insert_boss_min_od_mm"], adj_hole + 2.0 * min_wall_mm), 2)
    return {
        "size": key,
        "material": mat,
        "shrinkage_compensation_mm": comp,
        "brass_heatset_hole_id_mm": adj_hole,
        "recommended_boss_od_mm": recommended_boss_od,
        "minimum_hole_depth_mm": base["insert_depth_mm"],
        "entry_chamfer_mm": round(adj_hole * 0.12, 2),
        "self_tap_hole_mm": round(base["self_tap_hole_mm"] + comp, 2),
        "through_hole_close_mm": round(base["clearance_close_mm"] + comp, 2),
        "through_hole_normal_mm": round(base["clearance_normal_mm"] + comp, 2),
        "shcs_counterbore_od_mm": round(base["shcs_head_od_mm"] + comp, 2),
        "hex_nut_pocket_af_mm": round(base["hex_nut_af_mm"] + comp, 2),
        "print_tip": f"Use >= {wall_perimeters} walls (~{min_wall_mm}mm) around the boss and 220-260C iron temp for {mat}.",
    }


def export_boss_test_block_stl(path: str | Path, boss_od: float, height: float) -> Dict[str, object]:
    """Export a watertight binary STL rectangular coupon sized to verify outer boss clearance."""
    lx, ly, lz = round(boss_od * 2.2, 2), round(boss_od * 2.2, 2), round(height + 2.0, 2)
    verts = [
        (0.0, 0.0, 0.0), (lx, 0.0, 0.0), (lx, ly, 0.0), (0.0, ly, 0.0),
        (0.0, 0.0, lz), (lx, 0.0, lz), (lx, ly, lz), (0.0, ly, lz),
    ]
    tris = [
        (0, 2, 1), (0, 3, 2),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5),
        (3, 0, 4), (3, 4, 7),
    ]
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    header = f"Heatset Boss Test Coupon {lx}x{ly}x{lz}mm".encode("ascii")[:80].ljust(80, b" ")
    with out.open("wb") as f:
        f.write(header)
        f.write(struct.pack("<I", len(tris)))
        for i0, i1, i2 in tris:
            a, b, c = verts[i0], verts[i1], verts[i2]
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            nlen = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
            f.write(struct.pack("<3f3f3f3fH", nx / nlen, ny / nlen, nz / nlen, *a, *b, *c, 0))
    return {"stl_path": str(out), "bbox_mm": [lx, ly, lz], "triangles": len(tris)}


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="3D-printable M2-M6 brass heat-set insert & screw clearance calculator.")
    ap.add_argument("size", nargs="?", default="ALL", help="Metric size: M2, M2.5, M3, M4, M5, M6, or ALL")
    ap.add_argument("--material", default="PLA", choices=list(MATERIAL_COMPENSATION), help="Filament material for shrinkage compensation")
    ap.add_argument("--walls", type=int, default=4, help="Slicer wall perimeter count (0.42mm line width)")
    ap.add_argument("--export-coupon", type=str, default=None, help="Export outer boss block test coupon STL")
    args = ap.parse_args(argv)

    if args.size.upper() == "ALL":
        out = [lookup_spec(k, args.material, args.walls) for k in METRIC_SPECS]
        print(json.dumps(out, indent=2))
        return 0

    spec = lookup_spec(args.size, args.material, args.walls)
    if args.export_coupon:
        spec["exported_stl"] = export_boss_test_block_stl(args.export_coupon, spec["recommended_boss_od_mm"], spec["minimum_hole_depth_mm"])
    print(json.dumps(spec, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

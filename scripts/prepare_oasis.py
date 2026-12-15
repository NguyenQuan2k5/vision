"""CLI tiền xử lý dữ liệu OASIS-1 FreeSurfer (256^3 .mgz) thành cặp NIfTI 64^3 + nhãn."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np

from src.core.io import read_image, read_label
from src.core.metrics import OASIS_LABELS, OASIS_LABEL_NAMES
from src.data_prep.oasis_3d import prepare_oasis_dataset


def main() -> None:
    ap = argparse.ArgumentParser(description="Tiền xử lý dữ liệu OASIS-1 3D.")
    ap.add_argument("--subjects", default="data")
    ap.add_argument("--out", default="data/processed/oasis_3d")
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--num_pairs", type=int, default=0, help="0 = tạo tất cả các cặp liên tiếp")
    args = ap.parse_args()

    manifest = prepare_oasis_dataset(args.subjects, args.out, size=args.size, num_pairs=args.num_pairs)
    out = Path(args.out)

    f0 = read_image(out / "fixed_000.nii.gz")
    l0 = read_label(out / "fixed_label_000.nii.gz")

    print(f"Đã tạo {len(manifest)} cặp {args.size}^3 vào {out}")
    print(f"Kiểm tra fixed_000: shape={f0.shape}, min={f0.min():.4f}, max={f0.max():.4f}")
    print("Số voxel các vùng nhãn chuẩn trong fixed_label_000:")
    for lid in OASIS_LABELS:
        cnt = int((l0 == lid).sum())
        print(f"  - Mã {lid:2d} ({OASIS_LABEL_NAMES[lid]:24s}): {cnt:5d} voxel")


if __name__ == "__main__":
    main()


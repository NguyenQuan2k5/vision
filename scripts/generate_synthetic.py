"""CLI sinh bộ dữ liệu giả lập 2D (64x64) kèm ảnh preview."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.io import read_image
from src.core.metrics import before_after
from src.data_prep.synthetic_2d import generate_dataset
from src.evaluation.visualizer import save_pair_overlay


def main() -> None:
    ap = argparse.ArgumentParser(description="Sinh dữ liệu giả lập 2D.")
    ap.add_argument("--out", default="data/synthetic_2d")
    ap.add_argument("--num_pairs", type=int, default=20)
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--preview", default="outputs/synthetic_runs/preview_pair_000.png")
    args = ap.parse_args()

    out_dir = generate_dataset(args.out, num_pairs=args.num_pairs, size=args.size, seed=args.seed)
    f0 = read_image(out_dir / "fixed_000.nii.gz")
    m0 = read_image(out_dir / "moving_000.nii.gz")
    stats = before_after(f0, m0, m0)["before"]
    save_pair_overlay(f0, m0, m0, args.preview, method_name="Chưa căn chỉnh")

    print(f"Đã sinh {args.num_pairs} cặp {args.size}x{args.size} vào {out_dir}")
    print(f"Cặp 000 trước căn chỉnh: NCC={stats['ncc']:.4f}, MSE={stats['mse']:.6f}")
    print(f"Đã lưu ảnh preview vào {args.preview}")


if __name__ == "__main__":
    main()


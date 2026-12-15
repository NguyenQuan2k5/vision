"""CLI sinh toàn bộ hình ảnh và bảng tổng hợp cho báo cáo cuối kỳ."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from src.evaluation.visualizer import generate_ablation_figures, generate_benchmark_figures


def main() -> None:
    ap = argparse.ArgumentParser(description="Xuất biểu đồ báo cáo từ kết quả benchmark.")
    ap.add_argument("--bench", default="outputs/benchmark")
    ap.add_argument("--data", default="data/processed/oasis_3d")
    ap.add_argument("--ablation", default="outputs/ablation")
    args = ap.parse_args()

    figs = generate_benchmark_figures(args.bench, args.data)
    ab_figs = generate_ablation_figures(args.ablation, Path(args.bench) / "figures")

    summary_path = Path(args.bench) / "tables" / "summary.csv"
    if summary_path.exists():
        print("=== Bảng tổng hợp (summary.csv) ===")
        print(pd.read_csv(summary_path, header=[0, 1], index_col=0).round(4))

    print("\nCác biểu đồ đã tạo:")
    for p in figs + ab_figs:
        print(f"  - {p}")


if __name__ == "__main__":
    main()


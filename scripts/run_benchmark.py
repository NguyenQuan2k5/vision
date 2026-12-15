"""CLI chạy benchmark tổng hợp trên dữ liệu OASIS 3D cho Demons và PSO Affine."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.io import load_yaml
from src.evaluation.runner import run_benchmark


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark Demons & PSO Affine trên OASIS 3D.")
    ap.add_argument("--config", default="configs/benchmark.yaml")
    ap.add_argument("--data", help="Thư mục dữ liệu OASIS 3D đã xử lý")
    ap.add_argument("--out", help="Thư mục lưu kết quả benchmark")
    ap.add_argument("--max_pairs", type=int, help="Giới hạn số cặp (0 = toàn bộ)")
    ap.add_argument("--demons_iters", type=int)
    ap.add_argument("--pso_particles", type=int)
    ap.add_argument("--pso_iters", type=int)
    ap.add_argument("--pso_eval_size", type=int)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    data_dir = args.data or cfg.get("data_dir", "data/processed/oasis_3d")
    out_dir = args.out or cfg.get("out_dir", "outputs/benchmark")
    seed = int(cfg.get("seed", 123))
    max_pairs = args.max_pairs if args.max_pairs is not None else int(cfg.get("max_pairs", 0))

    demons_cfg = dict(cfg.get("demons", {}))
    if args.demons_iters is not None:
        demons_cfg["iterations"] = args.demons_iters

    pso_cfg = dict(cfg.get("pso", {}))
    if args.pso_particles is not None:
        pso_cfg["particles"] = args.pso_particles
    if args.pso_iters is not None:
        pso_cfg["iterations"] = args.pso_iters
    if args.pso_eval_size is not None:
        pso_cfg["eval_size"] = args.pso_eval_size

    _, summary = run_benchmark(
        data_dir=data_dir,
        out_dir=out_dir,
        seed=seed,
        max_pairs=max_pairs,
        demons_cfg=demons_cfg,
        pso_cfg=pso_cfg,
    )
    print("\n=== Bảng tổng hợp Benchmark ===")
    print(summary.round(4))


if __name__ == "__main__":
    main()


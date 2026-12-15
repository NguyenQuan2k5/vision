"""CLI khảo sát siêu tham số (Ablation) cho Diffeomorphic Demons và PSO Affine trên ảnh 2D."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.core.io import load_json
from src.evaluation.visualizer import generate_ablation_figures
from src.methods.demons import run_demons
from src.methods.pso_affine import run_pso


def main() -> None:
    ap = argparse.ArgumentParser(description="Chạy thử nghiệm ablation cho Demons & PSO trên 2D.")
    ap.add_argument("--fixed", default="data/synthetic_2d/fixed_000.nii.gz")
    ap.add_argument("--moving", default="data/synthetic_2d/moving_000.nii.gz")
    ap.add_argument("--gt", default="data/synthetic_2d/gt_affine_000.json")
    ap.add_argument("--out", default="outputs/ablation")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # 1. Ablation Diffeomorphic Demons: iterations x sigma
    d_rows = []
    for iters in (5, 50, 200):
        for sigma in (0.5, 1.3, 3.0):
            run_dir = out / "demons_runs" / f"it{iters}_sig{sigma}"
            res = run_demons(args.fixed, args.moving, run_dir, iterations=iters, sigma=sigma, save_overlay=False)
            mt = res["metrics"]
            d_rows.append(
                {
                    "iterations": iters,
                    "sigma": sigma,
                    "ncc_before": mt["before"]["ncc"],
                    "ncc_after": mt["after"]["ncc"],
                    "mse_before": mt["before"]["mse"],
                    "mse_after": mt["after"]["mse"],
                    "folding_pct": res["folding_pct"],
                    "seconds": res["seconds"],
                }
            )
    d_df = pd.DataFrame(d_rows)
    d_df.to_csv(out / "demons_grid.csv", index=False)
    print("\n=== Ablation Diffeomorphic Demons ===")
    print(d_df.to_string(index=False))

    # 2. Ablation PSO Affine: số hạt particles
    p_rows = []
    for particles in (8, 24, 48):
        run_dir = out / "pso_runs" / f"p{particles}"
        res = run_pso(args.fixed, args.moving, run_dir, particles=particles, iterations=40, seed=7, save_overlay=False)
        mt = res["metrics"]
        p_rows.append(
            {
                "particles": particles,
                "iterations": 40,
                "ncc_before": mt["before"]["ncc"],
                "ncc_after": mt["after"]["ncc"],
                "mse_before": mt["before"]["mse"],
                "mse_after": mt["after"]["mse"],
                "seconds": res["seconds"],
            }
        )
    p_df = pd.DataFrame(p_rows)
    p_df.to_csv(out / "pso_grid.csv", index=False)
    print("\n=== Ablation PSO Affine ===")
    print(p_df.to_string(index=False))

    # Đối chiếu ma trận affine PSO (particles=24) với nghịch đảo của ground-truth
    gt_path = Path(args.gt)
    pso_param_path = out / "pso_runs" / "p24" / "transform_params.json"
    if gt_path.exists() and pso_param_path.exists():
        gt_a = np.asarray(load_json(gt_path)["A"], dtype=np.float32)
        est_a = np.asarray(load_json(pso_param_path)["A"], dtype=np.float32)
        inv_gt_a = np.linalg.inv(gt_a)
        print("\n=== Đối chiếu ma trận Affine (PSO particles=24) ===")
        print("inv(A_gt):\n", np.round(inv_gt_a, 4))
        print("A_pso:\n", np.round(est_a, 4))
        print(f"Frobenius norm |A_pso - inv(A_gt)| = {np.linalg.norm(est_a - inv_gt_a):.4f}")

    figs = generate_ablation_figures(out, out)
    print(f"\nĐã lưu biểu đồ ablation: {[str(p) for p in figs]}")


if __name__ == "__main__":
    main()


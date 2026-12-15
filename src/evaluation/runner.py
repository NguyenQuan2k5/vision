"""Điều phối chạy 1 cặp ảnh và chạy benchmark hàng loạt trên bộ OASIS 3D."""

import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.core.io import load_json, read_label, save_json
from src.core.metrics import OASIS_LABELS, dice, folding_percent
from src.core.transforms import warp_affine, warp_dense
from src.methods.demons import run_demons
from src.methods.pso_affine import run_pso

BENCHMARK_METHODS = ["demons", "pso"]


def warp_label(method: str, run_dir: str | Path, moving_label: np.ndarray) -> tuple[np.ndarray, float | None]:
    """Dùng phép biến đổi đã tìm được để warp nhãn (order=0 để bảo toàn mã vùng)."""
    rdir = Path(run_dir)
    lab = moving_label.astype(np.float32)
    if method == "pso":
        params = load_json(rdir / "transform_params.json")
        warped = np.rint(warp_affine(lab, np.asarray(params["A"], np.float32), np.asarray(params["t"], np.float32), order=0))
        return warped.astype(np.int32), None

    disp = np.load(rdir / "deformation_field.npy")
    warped = np.rint(warp_dense(lab, disp, order=0))
    return warped.astype(np.int32), folding_percent(disp)


def run_single(
    method: str,
    fixed_path: str | Path,
    moving_path: str | Path,
    out_dir: str | Path,
    params: dict | None = None,
) -> dict:
    """Chạy 1 phương pháp (demons hoặc pso) trên 1 cặp ảnh."""
    cfg = dict(params or {})
    cfg.pop("method", None)
    cfg.pop("dim", None)
    if method == "demons":
        return run_demons(fixed_path, moving_path, out_dir, **cfg)
    if method == "pso":
        return run_pso(fixed_path, moving_path, out_dir, **cfg)
    raise ValueError(f"Phương pháp không hợp lệ: {method}")


def run_benchmark(
    data_dir: str | Path,
    out_dir: str | Path,
    seed: int = 123,
    max_pairs: int = 0,
    demons_cfg: dict | None = None,
    pso_cfg: dict | None = None,
    save_overlay: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Đánh giá Diffeomorphic Demons và PSO Affine trên bộ OASIS 3D kèm chấm điểm Dice 18 vùng."""
    data = Path(data_dir)
    out = Path(out_dir)
    tables_dir = out / "tables"
    runs_dir = out / "runs"
    tables_dir.mkdir(parents=True, exist_ok=True)
    runs_dir.mkdir(parents=True, exist_ok=True)

    d_cfg = dict(demons_cfg or {"iterations": 10, "sigma": 1.3})
    p_cfg = dict(pso_cfg or {"particles": 16, "iterations": 30, "w": 0.72, "c1": 1.45, "c2": 1.45, "eval_size": None})

    pair_ids = sorted(int(p.stem.split("_")[1].split(".")[0]) for p in data.glob("fixed_[0-9]*.nii.gz"))
    if not pair_ids:
        raise FileNotFoundError(f"Không tìm thấy fixed_XXX.nii.gz trong {data}")

    selected_pairs = pair_ids[:max_pairs] if max_pairs > 0 else pair_ids
    save_json({"total_available": len(pair_ids), "evaluated_pairs": selected_pairs, "seed": seed}, out / "evaluated_pairs.json")

    rows: list[dict] = []
    for pair_id in selected_pairs:
        f_path = data / f"fixed_{pair_id:03d}.nii.gz"
        m_path = data / f"moving_{pair_id:03d}.nii.gz"
        fl = read_label(data / f"fixed_label_{pair_id:03d}.nii.gz")
        ml = read_label(data / f"moving_label_{pair_id:03d}.nii.gz")
        dice_before = float(np.mean(list(dice(fl, ml, OASIS_LABELS).values())))

        for method in BENCHMARK_METHODS:
            run_dir = runs_dir / method / f"pair_{pair_id:03d}"
            t0 = time.time()
            if method == "demons":
                log = run_demons(f_path, m_path, run_dir, save_overlay=save_overlay, **d_cfg)
            else:
                log = run_pso(f_path, m_path, run_dir, seed=seed + pair_id, save_overlay=save_overlay, **p_cfg)
            elapsed = time.time() - t0

            warped_lab, fold_pct = warp_label(method, run_dir, ml)
            per_label = dice(fl, warped_lab, OASIS_LABELS)
            mt = log["metrics"]

            row = {
                "pair": pair_id,
                "method": method,
                "seconds": elapsed,
                "mse_before": mt["before"]["mse"],
                "mse_after": mt["after"]["mse"],
                "ncc_before": mt["before"]["ncc"],
                "ncc_after": mt["after"]["ncc"],
                "dice_before": dice_before,
                "dice_after": float(np.mean(list(per_label.values()))),
                "folding_pct": fold_pct,
                **{f"dice_{k}": v for k, v in per_label.items()},
            }
            rows.append(row)
            print(
                f"cặp {pair_id:03d} | {method:6s} | NCC {row['ncc_before']:.3f} -> {row['ncc_after']:.3f} | "
                f"Dice {row['dice_before']:.3f} -> {row['dice_after']:.3f} | {elapsed:.2f}s",
                flush=True,
            )

    df = pd.DataFrame(rows)
    df.to_csv(tables_dir / "benchmark_results.csv", index=False)

    summary_cols = ["seconds", "mse_before", "mse_after", "ncc_before", "ncc_after", "dice_before", "dice_after", "folding_pct"]
    summary = df.groupby("method")[summary_cols].agg(["mean", "std"])
    summary.to_csv(tables_dir / "summary.csv")
    return df, summary


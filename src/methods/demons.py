"""Phương pháp 1: Căn chỉnh biến dạng dày đặc Diffeomorphic Demons bằng SimpleITK."""

import time
from pathlib import Path

import numpy as np
import SimpleITK as sitk

from src.core.io import read_image, save_json, write_image
from src.core.metrics import before_after, folding_percent, normalize
from src.core.transforms import warp_dense
from src.evaluation.visualizer import save_pair_overlay


def run_demons(
    fixed_path: str | Path,
    moving_path: str | Path,
    out_dir: str | Path,
    iterations: int = 50,
    sigma: float = 1.3,
    save_overlay: bool = True,
) -> dict:
    """Chạy Diffeomorphic Demons và lưu ảnh kết quả, trường dịch chuyển, metrics và overlay."""
    t0 = time.time()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    fixed = normalize(read_image(fixed_path))
    moving = normalize(read_image(moving_path))

    f_img = sitk.GetImageFromArray(fixed)
    m_img = sitk.GetImageFromArray(moving)

    reg = sitk.DiffeomorphicDemonsRegistrationFilter()
    reg.SetNumberOfIterations(int(iterations))
    reg.SetStandardDeviations(float(sigma))
    field = reg.Execute(f_img, m_img)

    # SimpleITK trả về thành phần (dx, dy[, dz]); đảo trục để khớp quy ước numpy (dy, dx) hoặc (dz, dy, dx)
    disp = sitk.GetArrayFromImage(field)[..., ::-1].copy().astype(np.float32)

    registered = normalize(warp_dense(moving, disp, order=1))
    np.save(out / "deformation_field.npy", disp)
    write_image(registered, out / "registered.nii.gz")

    metrics = before_after(fixed, moving, registered)
    fold_pct = folding_percent(disp)
    seconds = time.time() - t0

    save_json(
        {
            "method": "demons",
            "params": {"iterations": int(iterations), "sigma": float(sigma)},
            "seconds": seconds,
            "folding_pct": fold_pct,
            "metrics": metrics,
        },
        out / "metrics.json",
    )

    if save_overlay:
        save_pair_overlay(fixed, moving, registered, out / "overlay.png", method_name="Demons")

    return {"method": "demons", "seconds": seconds, "folding_pct": fold_pct, "metrics": metrics}


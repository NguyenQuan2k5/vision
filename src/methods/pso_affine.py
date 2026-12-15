"""Phương pháp 2: Căn chỉnh toàn cục Affine bằng tối ưu bầy đàn (Particle Swarm Optimization)."""

import time
from pathlib import Path

import numpy as np
from scipy.ndimage import zoom

from src.core.io import read_image, save_json, write_image
from src.core.metrics import before_after, ncc, normalize
from src.core.transforms import warp_affine
from src.evaluation.visualizer import save_pair_overlay, save_pso_convergence


def rot3(a: float, b: float, c: float) -> np.ndarray:
    """Ma trận xoay 3D theo thứ tự trục (z, y, x); góc a, b, c tính bằng độ."""
    ar, br, cr = np.deg2rad([a, b, c])
    rz = np.array([[1.0, 0.0, 0.0], [0.0, np.cos(ar), -np.sin(ar)], [0.0, np.sin(ar), np.cos(ar)]])
    ry = np.array([[np.cos(br), 0.0, np.sin(br)], [0.0, 1.0, 0.0], [-np.sin(br), 0.0, np.cos(br)]])
    rx = np.array([[np.cos(cr), -np.sin(cr), 0.0], [np.sin(cr), np.cos(cr), 0.0], [0.0, 0.0, 1.0]])
    return (rz @ ry @ rx).astype(np.float32)


def params_to_affine(p: np.ndarray, ndim: int) -> tuple[np.ndarray, np.ndarray]:
    """Chuyển vectơ tham số PSO (6 số cho 2D, 12 số cho 3D) thành (A, t)."""
    if ndim == 2:
        th = np.deg2rad(p[0])
        rot = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]], dtype=np.float32)
        s_mat = np.array([[p[3], p[5]], [0.0, p[4]]], dtype=np.float32)
        return rot @ s_mat, np.asarray(p[1:3], dtype=np.float32)

    s_mat = np.array([[p[6], p[9], p[10]], [0.0, p[7], p[11]], [0.0, 0.0, p[8]]], dtype=np.float32)
    return rot3(p[0], p[1], p[2]) @ s_mat, np.asarray(p[3:6], dtype=np.float32)


def bounds(shape: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
    """Biên tham số hợp lệ cho không gian tìm kiếm PSO 2D hoặc 3D."""
    if len(shape) == 2:
        s = max(4.0, 0.14 * max(shape))
        lo = np.array([-18.0, -s, -s, 0.88, 0.88, -0.12], dtype=np.float64)
        hi = np.array([18.0, s, s, 1.12, 1.12, 0.12], dtype=np.float64)
        return lo, hi

    s = max(3.0, 0.08 * max(shape))
    lo = np.array([-8.0, -8.0, -8.0, -s, -s, -s, 0.9, 0.9, 0.9, -0.08, -0.08, -0.08], dtype=np.float64)
    hi = np.array([8.0, 8.0, 8.0, s, s, s, 1.1, 1.1, 1.1, 0.08, 0.08, 0.08], dtype=np.float64)
    return lo, hi


def identity(ndim: int) -> np.ndarray:
    """Vectơ tham số ứng với phép biến đổi đồng nhất (không xoay, không dịch, tỉ lệ 1)."""
    if ndim == 2:
        return np.array([0.0, 0.0, 0.0, 1.0, 1.0, 0.0], dtype=np.float64)
    return np.array([0.0] * 6 + [1.0] * 3 + [0.0] * 3, dtype=np.float64)


def run_pso(
    fixed_path: str | Path,
    moving_path: str | Path,
    out_dir: str | Path,
    particles: int = 24,
    iterations: int = 40,
    seed: int = 7,
    w: float = 0.72,
    c1: float = 1.45,
    c2: float = 1.45,
    eval_size: int | None = None,
    save_overlay: bool = True,
) -> dict:
    """Chạy PSO Affine tối ưu 1 - NCC và lưu ảnh, ma trận affine, đường hội tụ, metrics."""
    t0 = time.time()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    fixed = normalize(read_image(fixed_path))
    moving = normalize(read_image(moving_path))
    nd = fixed.ndim
    lo, hi = bounds(fixed.shape)
    rng = np.random.default_rng(seed)

    # Tùy chọn thu nhỏ ảnh trong quá trình đánh giá cost (hữu ích khi chạy 3D trên CPU)
    if eval_size is not None and min(fixed.shape) > eval_size:
        factors = np.full(nd, float(eval_size), dtype=np.float64) / np.array(fixed.shape, dtype=np.float64)
        fixed_eval = normalize(zoom(fixed, factors, order=1))
        moving_eval = normalize(zoom(moving, factors, order=1))
        t_scale = (np.array(fixed_eval.shape, dtype=np.float32) - 1.0) / np.maximum(
            np.array(fixed.shape, dtype=np.float32) - 1.0, 1.0
        )
    else:
        fixed_eval = fixed
        moving_eval = moving
        t_scale = np.ones(nd, dtype=np.float32)

    def cost(p: np.ndarray) -> float:
        A, t = params_to_affine(p, nd)
        return 1.0 - ncc(fixed_eval, warp_affine(moving_eval, A, t * t_scale, order=1))

    x = rng.uniform(lo, hi, (int(particles), lo.size))
    x[0] = identity(nd)
    v = rng.uniform(-0.05, 0.05, x.shape) * (hi - lo)
    pbest = x.copy()
    pcost = np.array([cost(p) for p in x], dtype=np.float64)
    g = pbest[pcost.argmin()].copy()

    history: list[float] = []
    for _ in range(int(iterations)):
        r1, r2 = rng.random(x.shape), rng.random(x.shape)
        v = w * v + c1 * r1 * (pbest - x) + c2 * r2 * (g - x)
        x = np.clip(x + v, lo, hi)
        c = np.array([cost(p) for p in x], dtype=np.float64)
        better = c < pcost
        pbest[better], pcost[better] = x[better], c[better]
        g = pbest[pcost.argmin()].copy()
        history.append(float(pcost.min()))

    A, t = params_to_affine(g, nd)
    registered = normalize(warp_affine(moving, A, t, order=1))
    write_image(registered, out / "registered.nii.gz")

    seconds = time.time() - t0
    metrics = before_after(fixed, moving, registered)

    save_json(
        {
            "params": g.tolist(),
            "A": A.tolist(),
            "t": [float(val) for val in t],
            "eval_size": eval_size,
            "note": "registered[p] = moving[A @ (p - c) + c + t], c = tâm ảnh, trục theo thứ tự numpy",
        },
        out / "transform_params.json",
    )
    save_json(
        {
            "method": "pso",
            "params": {
                "particles": int(particles),
                "iterations": int(iterations),
                "seed": int(seed),
                "w": float(w),
                "c1": float(c1),
                "c2": float(c2),
                "eval_size": eval_size,
            },
            "seconds": seconds,
            "history": history,
            "metrics": metrics,
        },
        out / "metrics.json",
    )

    if save_overlay:
        save_pair_overlay(fixed, moving, registered, out / "overlay.png", method_name="PSO Affine")
        save_pso_convergence(history, out / "convergence.png")

    return {"method": "pso", "seconds": seconds, "history": history, "folding_pct": 0.0, "metrics": metrics}


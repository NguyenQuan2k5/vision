"""Sinh cặp ảnh 2D giả lập: moving = fixed bị affine + biến dạng trơn + nhiễu."""

from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from src.core.io import save_json, write_image
from src.core.metrics import normalize
from src.core.transforms import warp_affine, warp_dense


def make_fixed(size: int, rng: np.random.Generator) -> np.ndarray:
    """Tạo ảnh 2D giả lập hình elip chứa 5-8 cấu trúc sáng bên trong."""
    yy, xx = np.mgrid[-1 : 1 : size * 1j, -1 : 1 : size * 1j]
    body = (yy / 0.8) ** 2 + (xx / 0.68) ** 2
    img = 0.35 * (body <= 1)
    for _ in range(int(rng.integers(5, 9))):
        cy, cx = rng.uniform(-0.4, 0.4, 2)
        ry, rx = rng.uniform(0.07, 0.22, 2)
        img += rng.uniform(0.2, 0.8) * np.exp(-2.2 * (((yy - cy) / ry) ** 2 + ((xx - cx) / rx) ** 2))
    img = gaussian_filter(img * (body <= 1.15), 0.75)
    return normalize(img)


def random_affine(size: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Sinh ngẫu nhiên ma trận affine (2x2) và vectơ tịnh tiến (2,) theo thứ tự numpy (y, x)."""
    theta = np.deg2rad(rng.uniform(-11.0, 11.0))
    rot = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]], dtype=np.float32)
    scale_shear = np.array(
        [[rng.uniform(0.95, 1.06), rng.uniform(-0.05, 0.05)], [0.0, rng.uniform(0.95, 1.06)]],
        dtype=np.float32,
    )
    shift = max(3.0, 0.07 * size)
    return rot @ scale_shear, rng.uniform(-shift, shift, 2).astype(np.float32)


def random_smooth_disp(size: int, rng: np.random.Generator, max_mag: float) -> np.ndarray:
    """Sinh trường biến dạng cục bộ trơn có biên độ tối đa không vượt quá max_mag."""
    d = np.stack([gaussian_filter(rng.normal(size=(size, size)), size / 7.0) for _ in range(2)], axis=-1)
    peak = float(np.linalg.norm(d, axis=-1).max())
    if peak < 1e-8:
        return np.zeros((size, size, 2), dtype=np.float32)
    return (d * rng.uniform(0.45, 1.0) * max_mag / peak).astype(np.float32)


def make_pair(size: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Tạo một cặp (fixed, moving, A_gt, t_gt)."""
    fixed = make_fixed(size, rng)
    A, t = random_affine(size, rng)
    local = random_smooth_disp(size, rng, max(2.0, 0.045 * size))
    moving = warp_dense(warp_affine(fixed, A, t), local)
    moving = normalize(np.clip(moving + rng.normal(0.0, 0.015, moving.shape), 0.0, None))
    return fixed, moving, A, t


def generate_dataset(out_dir: str | Path, num_pairs: int = 20, size: int = 64, seed: int = 7) -> Path:
    """Sinh và lưu bộ dữ liệu giả lập 2D ra thư mục out_dir."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    for i in range(num_pairs):
        fixed, moving, A, t = make_pair(size, rng)
        write_image(fixed, out / f"fixed_{i:03d}.nii.gz")
        write_image(moving, out / f"moving_{i:03d}.nii.gz")
        save_json({"A": A.tolist(), "t": t.tolist()}, out / f"gt_affine_{i:03d}.json")
    return out


"""Chuẩn hóa cường độ và các thước đo đánh giá chất lượng căn chỉnh ảnh."""

from typing import Iterable

import numpy as np

OASIS_LABELS: list[int] = [2, 41, 4, 43, 10, 49, 11, 50, 12, 51, 13, 52, 17, 53, 18, 54, 26, 58]

OASIS_LABEL_NAMES: dict[int, str] = {
    2: "Left-Cerebral-WM",
    41: "Right-Cerebral-WM",
    4: "Left-Lateral-Ventricle",
    43: "Right-Lateral-Ventricle",
    10: "Left-Thalamus",
    49: "Right-Thalamus",
    11: "Left-Caudate",
    50: "Right-Caudate",
    12: "Left-Putamen",
    51: "Right-Putamen",
    13: "Left-Pallidum",
    52: "Right-Pallidum",
    17: "Left-Hippocampus",
    53: "Right-Hippocampus",
    18: "Left-Amygdala",
    54: "Right-Amygdala",
    26: "Left-Accumbens",
    58: "Right-Accumbens",
}


def normalize(x: np.ndarray) -> np.ndarray:
    """Chuẩn hóa min-max mảng bất kỳ về khoảng [0, 1] với kiểu float32."""
    arr = np.asarray(x, dtype=np.float32)
    lo, hi = float(arr.min()), float(arr.max())
    return np.zeros_like(arr) if hi - lo < 1e-8 else (arr - lo) / (hi - lo)


def mse(a: np.ndarray, b: np.ndarray) -> float:
    """Sai số toàn phương trung bình (Mean Squared Error)."""
    return float(np.mean((a - b) ** 2))


def ncc(a: np.ndarray, b: np.ndarray) -> float:
    """Hệ số tương quan chuẩn hóa (Normalized Cross-Correlation) trong [-1, 1]."""
    a0 = a - a.mean()
    b0 = b - b.mean()
    denom = float(np.sqrt((a0 * a0).sum() * (b0 * b0).sum()))
    return 0.0 if denom < 1e-8 else float((a0 * b0).sum() / denom)


def before_after(fixed: np.ndarray, moving: np.ndarray, registered: np.ndarray) -> dict:
    """Tính MSE và NCC trước và sau khi căn chỉnh."""
    return {
        "before": {"mse": mse(fixed, moving), "ncc": ncc(fixed, moving)},
        "after": {"mse": mse(fixed, registered), "ncc": ncc(fixed, registered)},
    }


def dice(a: np.ndarray, b: np.ndarray, labels: Iterable[int] = OASIS_LABELS) -> dict[int, float]:
    """Tính chỉ số Dice cho từng mã nhãn giải phẫu."""
    out: dict[int, float] = {}
    for label_id in labels:
        fa = a == label_id
        fb = b == label_id
        total = int(fa.sum() + fb.sum())
        if total > 0:
            out[int(label_id)] = 2.0 * float((fa & fb).sum()) / total
    return out


def folding_percent(disp: np.ndarray) -> float:
    """Tính phần trăm voxel bị gấp nếp không gian: det(I + ∇u) <= 0."""
    ndim = disp.shape[-1]
    jacobian = np.stack([np.stack(np.gradient(disp[..., i]), axis=-1) for i in range(ndim)], axis=-2) + np.eye(ndim)
    return float((np.linalg.det(jacobian) <= 0).mean() * 100.0)


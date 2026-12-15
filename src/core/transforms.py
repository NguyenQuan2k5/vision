"""Các phép biến đổi không gian kiểu 'kéo' (pull-based warping) theo thứ tự trục numpy."""

import numpy as np
from scipy.ndimage import map_coordinates


def grid(shape: tuple[int, ...]) -> np.ndarray:
    """Tạo lưới tọa độ voxel/pixel có shape (*shape, ndim) theo thứ tự trục numpy."""
    return np.stack(
        np.meshgrid(*[np.arange(s, dtype=np.float32) for s in shape], indexing="ij"),
        axis=-1,
    )


def _sample_coords(image: np.ndarray, src: np.ndarray, order: int = 1) -> np.ndarray:
    """Nội suy ảnh tại mảng tọa độ nguồn src có shape (*image.shape, ndim)."""
    return map_coordinates(
        image,
        np.moveaxis(src, -1, 0),
        order=order,
        mode="constant",
        cval=0.0,
    ).astype(np.float32)


def warp_dense(image: np.ndarray, disp: np.ndarray, order: int = 1) -> np.ndarray:
    """Warp dày đặc kiểu kéo: registered[p] = image[p + disp[p]].

    order=1 dùng nội suy tuyến tính cho ảnh; order=0 dùng láng giềng gần nhất cho nhãn.
    """
    src = grid(image.shape) + disp
    return _sample_coords(image, src, order=order)


def affine_to_disp(shape: tuple[int, ...], A: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Quy đổi phép biến đổi affine (A, t) quanh tâm ảnh thành trường dịch chuyển dày đặc."""
    center = (np.array(shape, dtype=np.float32) - 1.0) / 2.0
    p = grid(shape)
    return (p - center) @ np.asarray(A, dtype=np.float32).T + center + np.asarray(t, dtype=np.float32) - p


def warp_affine(image: np.ndarray, A: np.ndarray, t: np.ndarray, order: int = 1) -> np.ndarray:
    """Warp affine kiểu kéo quanh tâm ảnh: registered[p] = image[A @ (p - c) + c + t]."""
    center = (np.array(image.shape, dtype=np.float32) - 1.0) / 2.0
    src = (grid(image.shape) - center) @ np.asarray(A, dtype=np.float32).T + center + np.asarray(t, dtype=np.float32)
    return _sample_coords(image, src, order=order)


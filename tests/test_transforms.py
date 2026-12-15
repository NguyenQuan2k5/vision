"""Unit tests cho các phép warp dày đặc và warp affine theo quy ước trục numpy."""

import numpy as np

from src.core.transforms import affine_to_disp, warp_affine, warp_dense


def test_zero_disp_is_identity():
    rng = np.random.default_rng(0)
    a = rng.random((8, 9, 10), dtype=np.float32)
    disp = np.zeros(a.shape + (3,), dtype=np.float32)
    assert np.allclose(warp_dense(a, disp), a)


def test_shift_one_pixel():
    a = np.zeros((10, 10), dtype=np.float32)
    a[5, 5] = 1.0
    d = np.zeros((10, 10, 2), dtype=np.float32)
    d[..., 1] = 1.0  # mỗi pixel lấy giá trị ở bên phải 1 ô (cột x + 1)
    warped = warp_dense(a, d)
    assert warped[5, 4] == 1.0  # nên điểm sáng dịch sang trái 1 ô


def test_affine_equals_dense_2d_and_3d():
    rng = np.random.default_rng(1)
    a2 = rng.random((20, 20), dtype=np.float32)
    A2 = np.array([[0.98, -0.1], [0.1, 1.02]], dtype=np.float32)
    t2 = np.array([1.5, -2.0], dtype=np.float32)
    assert np.allclose(
        warp_affine(a2, A2, t2),
        warp_dense(a2, affine_to_disp(a2.shape, A2, t2)),
        atol=1e-5,
    )

    a3 = rng.random((12, 14, 16), dtype=np.float32)
    A3 = np.array([[1.02, 0.03, -0.02], [-0.02, 0.97, 0.04], [0.01, -0.03, 1.01]], dtype=np.float32)
    t3 = np.array([0.5, -1.0, 1.2], dtype=np.float32)
    assert np.allclose(
        warp_affine(a3, A3, t3),
        warp_dense(a3, affine_to_disp(a3.shape, A3, t3)),
        atol=1e-5,
    )


def test_label_nearest_neighbor_preserves_ids():
    lab = np.zeros((12, 12), dtype=np.float32)
    lab[3:8, 3:8] = 17.0
    d = np.zeros((12, 12, 2), dtype=np.float32)
    d[..., 0] = 0.6
    warped = warp_dense(lab, d, order=0)
    assert set(np.unique(warped)).issubset({0.0, 17.0})


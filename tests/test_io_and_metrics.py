"""Unit tests cho I/O NIfTI, chuẩn hóa, MSE, NCC, Dice và Jacobian folding."""

import numpy as np

from src.core.io import read_image, read_label, write_image
from src.core.metrics import before_after, dice, folding_percent, mse, ncc, normalize


def test_normalize_and_constant():
    arr = np.array([2.0, 4.0, 6.0], dtype=np.float32)
    norm = normalize(arr)
    assert np.allclose(norm, [0.0, 0.5, 1.0])

    const = np.full((4, 4), 5.0, dtype=np.float32)
    assert np.all(normalize(const) == 0.0)


def test_metrics_properties():
    rng = np.random.default_rng(42)
    a = rng.random((16, 16), dtype=np.float32)
    assert mse(a, a) == 0.0
    assert abs(ncc(a, a) - 1.0) < 1e-6
    # NCC bất biến với phép biến đổi tuyến tính độ sáng/tương phản
    assert abs(ncc(a, 2.0 * a + 3.0) - 1.0) < 1e-6

    res = before_after(a, a * 0.5, a)
    assert res["before"]["mse"] > 0.0
    assert res["after"]["mse"] == 0.0


def test_dice_and_folding():
    lab = np.zeros((10, 10), dtype=np.int32)
    lab[2:6, 2:6] = 10
    assert dice(lab, lab, [10]) == {10: 1.0}
    assert folding_percent(np.zeros((6, 6, 6, 3), dtype=np.float32)) == 0.0

    # Trường lật ngược trục: x_new = -x -> u(x) = -2x -> du/dx = -2 -> det = -1 <= 0
    g = np.stack(np.meshgrid(np.arange(6), np.arange(6), indexing="ij"), axis=-1).astype(np.float32)
    flip_disp = np.zeros_like(g)
    flip_disp[..., 1] = -2.0 * g[..., 1]
    assert folding_percent(flip_disp) == 100.0


def test_nifti_roundtrip(tmp_path):
    arr = np.arange(24, dtype=np.float32).reshape((2, 3, 4))
    img_path = tmp_path / "img.nii.gz"
    write_image(arr, img_path)
    loaded = read_image(img_path)
    assert loaded.shape == (2, 3, 4)
    assert np.allclose(loaded, arr)

    lab = np.array([[0, 2], [41, 1001]], dtype=np.int32)
    lab_path = tmp_path / "lab.nii.gz"
    write_image(lab, lab_path)
    loaded_lab = read_label(lab_path)
    assert loaded_lab.dtype == np.int32
    assert np.array_equal(loaded_lab, lab)


def test_read_rgb_png_to_grayscale(tmp_path):
    from PIL import Image

    rgb = np.zeros((16, 20, 3), dtype=np.uint8)
    rgb[4:12, 5:15, :] = 200
    png_path = tmp_path / "sample.png"
    Image.fromarray(rgb).save(png_path)

    arr = read_image(png_path)
    assert arr.shape == (16, 20)
    assert arr.dtype == np.float32
    assert float(arr.max()) == 200.0


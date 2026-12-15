"""Integration tests cho thuật toán Diffeomorphic Demons (2D)."""

import numpy as np

from src.core.io import write_image
from src.data_prep.synthetic_2d import make_pair
from src.methods.demons import run_demons


def test_demons_improves_ncc_on_synthetic_pair(tmp_path):
    rng = np.random.default_rng(7)
    fixed, moving, _, _ = make_pair(64, rng)
    f_path = tmp_path / "fixed.nii.gz"
    m_path = tmp_path / "moving.nii.gz"
    write_image(fixed, f_path)
    write_image(moving, m_path)

    res = run_demons(f_path, m_path, tmp_path / "out", iterations=30, sigma=1.3, save_overlay=False)
    mt = res["metrics"]
    assert mt["after"]["ncc"] > mt["before"]["ncc"]
    assert mt["after"]["mse"] < mt["before"]["mse"]
    disp = np.load(tmp_path / "out" / "deformation_field.npy")
    assert disp.shape == (64, 64, 2)


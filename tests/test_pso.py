"""Unit & integration tests cho thuật toán PSO Affine (2D & 3D)."""

import numpy as np

from src.core.io import load_json, write_image
from src.data_prep.synthetic_2d import make_pair
from src.methods.pso_affine import bounds, identity, params_to_affine, run_pso


def test_identity_and_bounds():
    for ndim, shape in ((2, (64, 64)), (3, (64, 64, 64))):
        lo, hi = bounds(shape)
        p0 = identity(ndim)
        assert np.all((p0 >= lo) & (p0 <= hi))
        A, t = params_to_affine(p0, ndim)
        assert np.allclose(A, np.eye(ndim))
        assert np.allclose(t, np.zeros(ndim))


def test_pso_monotonic_history_and_improvement(tmp_path):
    rng = np.random.default_rng(7)
    fixed, moving, gt_A, _ = make_pair(64, rng)
    f_path = tmp_path / "fixed.nii.gz"
    m_path = tmp_path / "moving.nii.gz"
    write_image(fixed, f_path)
    write_image(moving, m_path)

    res = run_pso(f_path, m_path, tmp_path / "out", particles=16, iterations=20, seed=7, save_overlay=False)
    mt = res["metrics"]
    history = res["history"]

    assert mt["after"]["ncc"] >= mt["before"]["ncc"]
    # Đường chi phí tốt nhất không bao giờ tăng
    assert all(history[i + 1] <= history[i] + 1e-12 for i in range(len(history) - 1))

    est = load_json(tmp_path / "out" / "transform_params.json")
    est_A = np.asarray(est["A"], dtype=np.float32)
    inv_gt = np.linalg.inv(gt_A)
    # Ma trận ước lượng phải gần với nghịch đảo của phép biến đổi gây méo hơn là ma trận đơn vị
    assert np.linalg.norm(est_A - inv_gt) < np.linalg.norm(np.eye(2) - inv_gt)


def test_pso_3d_with_eval_size(tmp_path):
    zz, yy, xx = np.mgrid[-1:1:32j, -1:1:32j, -1:1:32j]
    fixed = np.exp(-4.0 * (zz**2 + (yy / 0.8) ** 2 + (xx / 0.7) ** 2)).astype(np.float32)
    A_gt, t_gt = params_to_affine(np.array([4.0, -3.0, 2.0, 2.0, -1.5, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]), 3)
    from src.core.transforms import warp_affine

    moving = warp_affine(fixed, A_gt, t_gt)
    f_path = tmp_path / "f3.nii.gz"
    m_path = tmp_path / "m3.nii.gz"
    write_image(fixed, f_path)
    write_image(moving, m_path)

    res = run_pso(f_path, m_path, tmp_path / "out", particles=8, iterations=10, seed=3, eval_size=16, save_overlay=False)
    assert res["metrics"]["after"]["ncc"] > res["metrics"]["before"]["ncc"]
    assert all(res["history"][i + 1] <= res["history"][i] + 1e-12 for i in range(len(res["history"]) - 1))



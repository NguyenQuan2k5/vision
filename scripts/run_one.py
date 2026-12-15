"""CLI chạy 1 phương pháp căn chỉnh (demons hoặc pso) trên 1 cặp ảnh."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image
from scipy.ndimage import zoom

from src.core.io import load_yaml, read_image, write_image
from src.core.metrics import normalize
from src.evaluation.runner import run_single


def _prepare_inputs(fixed_path: Path, moving_path: Path, out_dir: Path, size: int | None) -> tuple[Path, Path, int]:
    """Đọc ảnh bất kỳ, kiểm tra số chiều, và tự đồng bộ kích thước nếu hai ảnh khác shape hoặc có --size."""
    f_arr = read_image(fixed_path)
    m_arr = read_image(moving_path)
    if f_arr.ndim != m_arr.ndim:
        raise ValueError(f"Hai ảnh phải cùng số chiều (2D hoặc 3D): fixed={f_arr.shape}, moving={m_arr.shape}")

    target_shape = (size,) * f_arr.ndim if size else f_arr.shape
    if f_arr.shape == target_shape and m_arr.shape == target_shape and size is None:
        return fixed_path, moving_path, f_arr.ndim

    out_dir.mkdir(parents=True, exist_ok=True)
    prepared: list[Path] = []
    for name, arr in (("input_fixed.nii.gz", f_arr), ("input_moving.nii.gz", m_arr)):
        if arr.shape != target_shape:
            factors = np.array(target_shape, dtype=np.float64) / np.array(arr.shape, dtype=np.float64)
            arr = zoom(arr, factors, order=1).astype(np.float32)
        dst = out_dir / name
        write_image(arr, dst)
        prepared.append(dst)

    print(f"Đã đồng bộ kích thước đầu vào về {target_shape}: fixed {f_arr.shape}, moving {m_arr.shape}")
    return prepared[0], prepared[1], f_arr.ndim


def main() -> None:
    ap = argparse.ArgumentParser(description="Chạy 1 phương pháp trên 1 cặp ảnh bất kỳ (.nii.gz, .mgz, .png, .jpg).")
    ap.add_argument("--method", choices=["demons", "pso"], required=True)
    ap.add_argument("--fixed", required=True)
    ap.add_argument("--moving", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", help="File YAML cấu hình tham số tùy chọn")
    ap.add_argument("--size", type=int, help="Resize cả hai ảnh về kích thước (size)^ndim trước khi căn chỉnh")
    ap.add_argument("--iterations", type=int, help="Ghi đè số vòng lặp")
    ap.add_argument("--sigma", type=float, help="Ghi đè sigma cho Demons")
    ap.add_argument("--particles", type=int, help="Ghi đè số hạt cho PSO")
    ap.add_argument("--seed", type=int, help="Ghi đè random seed cho PSO")
    ap.add_argument("--eval_size", type=int, help="Ghi đè eval_size cho PSO")
    args = ap.parse_args()

    params = load_yaml(args.config) if args.config else {}
    for key in ("iterations", "sigma", "particles", "seed", "eval_size"):
        val = getattr(args, key)
        if val is not None:
            params[key] = val

    out_dir = Path(args.out)
    f_path, m_path, ndim = _prepare_inputs(Path(args.fixed), Path(args.moving), out_dir, args.size)
    log = run_single(args.method, f_path, m_path, out_dir, params=params)

    if ndim == 2:
        reg = normalize(read_image(out_dir / "registered.nii.gz"))
        Image.fromarray(np.clip(reg * 255.0, 0, 255).astype(np.uint8)).save(out_dir / "registered.png")

    m = log["metrics"]
    print(
        f"{args.method}: NCC {m['before']['ncc']:.3f} -> {m['after']['ncc']:.3f} | "
        f"MSE {m['before']['mse']:.5f} -> {m['after']['mse']:.5f} | {log['seconds']:.2f}s"
    )


if __name__ == "__main__":
    main()


"""Xem lát cắt 3 chiều (Sagittal, Coronal, Axial) của file ảnh y tế gốc (.mgz, .nii.gz)."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib
import numpy as np

from src.core.io import read_image
from src.core.metrics import normalize


def main() -> None:
    ap = argparse.ArgumentParser(description="Xem ảnh 3D gốc (.mgz, .nii.gz) theo 3 mặt cắt.")
    ap.add_argument("--image", required=True, help="Đường dẫn tới T1.mgz hoặc file .nii.gz")
    ap.add_argument("--label", help="Tùy chọn: đường dẫn tới aparc+aseg.mgz để chồng màu nhãn")
    ap.add_argument("--out", help="Nếu truyền đường dẫn .png sẽ lưu ra file thay vì mở cửa sổ")
    ap.add_argument("--slice_offset", type=int, default=0, help="Độ lệch lát cắt so với trung tâm")
    args = ap.parse_args()

    if args.out:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    vol = read_image(args.image)
    if vol.ndim != 3:
        raise ValueError(f"Cần ảnh 3D, nhưng nhận shape={vol.shape}")

    lab = np.rint(read_image(args.label)).astype(np.int32) if args.label else None

    d, h, w = vol.shape
    iz = int(np.clip(d // 2 + args.slice_offset, 0, d - 1))
    iy = int(np.clip(h // 2 + args.slice_offset, 0, h - 1))
    ix = int(np.clip(w // 2 + args.slice_offset, 0, w - 1))

    v_norm = normalize(vol)
    slices = [
        (v_norm[iz, :, :], None if lab is None else lab[iz, :, :], f"Trục 0 (lát {iz}/{d})"),
        (v_norm[:, iy, :], None if lab is None else lab[:, iy, :], f"Trục 1 (lát {iy}/{h})"),
        (v_norm[:, :, ix], None if lab is None else lab[:, :, ix], f"Trục 2 (lát {ix}/{w})"),
    ]

    print(f"File: {args.image} | shape={vol.shape} | min={vol.min():.2f} | max={vol.max():.2f}")
    if lab is not None:
        uniq = np.unique(lab)
        print(f"Nhãn: {len(uniq)} mã duy nhất, ví dụ 20 mã đầu = {uniq[:20].tolist()}")

    fig, axs = plt.subplots(1, 3, figsize=(13, 4.3))
    for ax, (img2d, lab2d, title) in zip(axs, slices):
        ax.imshow(np.rot90(img2d), cmap="gray")
        if lab2d is not None:
            masked = np.ma.masked_where(lab2d == 0, np.rot90(lab2d))
            ax.imshow(masked, cmap="nipy_spectral", alpha=0.45, interpolation="nearest")
        ax.set_title(title, fontsize=10)
        ax.axis("off")

    fig.suptitle(Path(args.image).as_posix(), fontsize=10)
    fig.tight_layout()

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, dpi=150)
        plt.close(fig)
        print(f"Đã lưu ảnh xem trước vào {out_path}")
    else:
        plt.show()


if __name__ == "__main__":
    main()


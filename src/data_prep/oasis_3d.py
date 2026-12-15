"""Tiền xử lý dữ liệu FreeSurfer OASIS-1 (256^3 .mgz) thành các cặp NIfTI 64^3 kèm nhãn."""

from pathlib import Path

import nibabel as nib
import numpy as np
from scipy.ndimage import zoom

from src.core.io import save_json, write_image


def discover_scans(subjects_root: str | Path) -> list[Path]:
    """Tìm tất cả thư mục mri/ hợp lệ chứa cả T1.mgz và aparc+aseg.mgz, sắp xếp theo tên lần chụp."""
    root = Path(subjects_root)
    t1_files = root.rglob("T1.mgz")
    valid_mri_dirs = []
    for t1_path in t1_files:
        mri_dir = t1_path.parent
        scan_dir = mri_dir.parent
        if mri_dir.name == "mri" and scan_dir.name.startswith("OAS1_") and (mri_dir / "aparc+aseg.mgz").exists():
            valid_mri_dirs.append(mri_dir)
    # Sắp xếp theo tên ca chụp (ví dụ OAS1_0001_MR1, ..., OAS1_0457_MR1)
    return sorted(set(valid_mri_dirs), key=lambda p: (p.parent.name, str(p)))


def load_t1(path: str | Path, size: int) -> np.ndarray:
    """Chuẩn hóa cường độ T1 theo phân vị [1%, 99%] trên vùng > 0 và thu nhỏ tuyến tính về size^3."""
    x = np.nan_to_num(nib.load(str(path)).get_fdata(dtype=np.float32))
    fg = x[x > 0]
    lo, hi = np.percentile(fg, [1, 99])
    denom = max(float(hi - lo), 1e-8)
    x = np.clip((x - lo) / denom, 0.0, 1.0)
    return zoom(x, size / np.array(x.shape), order=1).astype(np.float32)


def load_label(path: str | Path, size: int) -> np.ndarray:
    """Thu nhỏ bản đồ nhãn giải phẫu bằng nội suy láng giềng gần nhất (order=0) để không trộn mã."""
    x = nib.load(str(path)).get_fdata(dtype=np.float32)
    return zoom(x, size / np.array(x.shape), order=0).astype(np.int16)


def prepare_oasis_dataset(
    subjects_root: str | Path,
    out_dir: str | Path,
    size: int = 64,
    num_pairs: int = 0,
) -> list[dict]:
    """Tạo các cặp (fixed_XXX, moving_XXX) và nhãn tương ứng từ thư mục dữ liệu OASIS gốc."""
    scans = discover_scans(subjects_root)
    max_possible = len(scans) - 1
    n = max_possible if num_pairs == 0 else num_pairs
    if not (1 <= n <= max_possible):
        raise ValueError(f"Tìm thấy {len(scans)} lần chụp hợp lệ, không đủ để tạo {n} cặp.")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []

    for i in range(n):
        f_mri, m_mri = scans[i], scans[i + 1]
        write_image(load_t1(f_mri / "T1.mgz", size), out / f"fixed_{i:03d}.nii.gz")
        write_image(load_t1(m_mri / "T1.mgz", size), out / f"moving_{i:03d}.nii.gz")
        write_image(load_label(f_mri / "aparc+aseg.mgz", size), out / f"fixed_label_{i:03d}.nii.gz")
        write_image(load_label(m_mri / "aparc+aseg.mgz", size), out / f"moving_label_{i:03d}.nii.gz")

        pair_meta = {
            "pair_id": i,
            "fixed_scan": f_mri.parent.name,
            "moving_scan": m_mri.parent.name,
            "fixed_disc": f_mri.parent.parent.name,
            "moving_disc": m_mri.parent.parent.name,
        }
        save_json(pair_meta, out / f"pair_{i:03d}.json")
        manifest.append(pair_meta)

    return manifest


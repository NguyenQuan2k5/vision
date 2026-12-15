"""Đọc/ghi ảnh y tế (.nii.gz, .mgz) và ảnh 2D thông dụng (.png, .jpg), nhãn giải phẫu, JSON và YAML."""

import json
from pathlib import Path

import nibabel as nib
import numpy as np
import SimpleITK as sitk
import yaml
from PIL import Image

RASTER_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def read_image(path: str | Path) -> np.ndarray:
    """Đọc ảnh NIfTI/MGZ/PNG/JPG thành mảng đơn kênh float32 theo thứ tự trục numpy (z, y, x) hoặc (y, x)."""
    p = Path(path)
    ext = p.suffix.lower()

    if ext in RASTER_EXTS:
        with Image.open(p) as im:
            return np.asarray(im.convert("L"), dtype=np.float32)

    if ext in {".mgz", ".mgh"}:
        return np.nan_to_num(nib.load(str(p)).get_fdata(dtype=np.float32)).astype(np.float32)

    img = sitk.ReadImage(str(p))
    arr = sitk.GetArrayFromImage(img).astype(np.float32)
    if img.GetNumberOfComponentsPerPixel() > 1 and arr.ndim >= 3:
        arr = arr[..., :3].mean(axis=-1).astype(np.float32)
    return arr


def write_image(array: np.ndarray, path: str | Path) -> None:
    """Ghi mảng numpy (float32) ra file NIfTI (.nii.gz)."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sitk.WriteImage(sitk.GetImageFromArray(np.asarray(array, np.float32)), str(out_path))


def read_label(path: str | Path) -> np.ndarray:
    """Đọc bản đồ nhãn từ NIfTI và làm tròn chính xác về số nguyên int32."""
    return np.rint(read_image(path)).astype(np.int32)


def save_json(obj: dict | list, path: str | Path) -> None:
    """Lưu đối tượng Python ra file JSON UTF-8."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def load_json(path: str | Path) -> dict | list:
    """Đọc file JSON UTF-8."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_yaml(path: str | Path) -> dict:
    """Đọc file cấu hình YAML."""
    with Path(path).open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


# Dự án Image Registration: Diffeomorphic Demons & PSO Affine

Hệ thống so sánh hai phương pháp căn chỉnh ảnh y tế cổ điển (**Diffeomorphic Demons** và **PSO Affine**) trên dữ liệu giả lập 2D và dữ liệu MRI não **OASIS-1 3D**.

## 1. Cấu trúc thư mục

- `configs/`: File YAML lưu siêu tham số riêng biệt cho 2D, 3D và benchmark.
- `data/`: Dữ liệu OASIS-1 gốc (`oasis_cs_freesurfer_disc1/`, `oasis_cs_freesurfer_disc11/`), dữ liệu giả lập 2D (`synthetic_2d/`) và dữ liệu 3D đã tiền xử lý (`processed/oasis_3d/`).
- `src/`: Mã nguồn thư viện chia làm 4 phân hệ:
  - `src/core/`: Đọc/ghi NIfTI/JSON/YAML (`io.py`), phép warp kiểu kéo (`transforms.py`), thước đo MSE/NCC/Dice/Jacobian (`metrics.py`).
  - `src/data_prep/`: Sinh dữ liệu giả lập 2D (`synthetic_2d.py`) và tiền xử lý OASIS-1 3D (`oasis_3d.py`).
  - `src/methods/`: Thuật toán `demons.py` và `pso_affine.py`.
  - `src/evaluation/`: Điều phối benchmark (`runner.py`) và sinh biểu đồ (`visualizer.py`).
- `scripts/`: Các CLI entry-points để chạy từng giai đoạn.
- `tests/`: Bộ unit test & integration test với `pytest`.
- `outputs/`: Kết quả chạy thử 2D, ablation và benchmark chính thức.
- `docs/`: Tài liệu gốc (`layoutcv.pdf`) và báo cáo tổng hợp PDF (`bao_cao_tong_hop.pdf`).

## 2. Quy ước trục tọa độ

Toàn bộ mảng numpy, trường dịch chuyển và ma trận affine tuân theo thứ tự trục **NumPy**:
- 2D: `(y, x)`
- 3D: `(z, y, x)`

Khi trích xuất trường dịch chuyển từ `SimpleITK` trong `src/methods/demons.py`, thành phần vectơ `(dx, dy[, dz])` được đảo ngược bằng `[..., ::-1]` để khớp quy ước trên.

## 3. Cài đặt môi trường (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 4. Quy trình chạy từng bước

```powershell
# 1. Chạy unit tests
python -m pytest -q tests

# 2. Sinh dữ liệu giả lập 2D (20 cặp 64x64)
python scripts/generate_synthetic.py --out data/synthetic_2d --num_pairs 20 --size 64

# 3. Chạy thử 1 cặp 2D với từng phương pháp
python scripts/run_one.py --method demons --config configs/demons_2d.yaml --fixed data/synthetic_2d/fixed_000.nii.gz --moving data/synthetic_2d/moving_000.nii.gz --out outputs/synthetic_runs/demons
python scripts/run_one.py --method pso --config configs/pso_2d.yaml --fixed data/synthetic_2d/fixed_000.nii.gz --moving data/synthetic_2d/moving_000.nii.gz --out outputs/synthetic_runs/pso

# 4. Chạy khảo sát tham số (Ablation) trên 2D
python scripts/run_ablation.py

# 5. Tiền xử lý dữ liệu OASIS-1 (256^3 -> 64^3 kèm 18 nhãn)
python scripts/prepare_oasis.py --subjects data --out data/processed/oasis_3d --size 64

# 6. Chạy thử nghiệm nhỏ (3 cặp) rồi benchmark đầy đủ
python scripts/run_benchmark.py --config configs/benchmark.yaml --out outputs/benchmark/pilot --max_pairs 3
python scripts/run_benchmark.py --config configs/benchmark.yaml --out outputs/benchmark

# 7. Xuất biểu đồ và bảng tổng hợp báo cáo
python scripts/generate_report.py --bench outputs/benchmark --data data/processed/oasis_3d

# 8. Tổng hợp kết quả thành file PDF trong thư mục docs/
python scripts/build_pdf_report.py --out docs/bao_cao_tong_hop.pdf

# 9. Chạy thử trên 2 ảnh bất kỳ bên ngoài (.png, .jpg, .mgz, .nii.gz)
python scripts/run_one.py --method pso --config configs/pso_2d.yaml --fixed path/to/fixed.png --moving path/to/moving.jpg --size 128 --out outputs/custom_2d/pso
```


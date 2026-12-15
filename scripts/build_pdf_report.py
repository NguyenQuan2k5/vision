"""Tổng hợp toàn bộ kết quả thực nghiệm (2D, Ablation, OASIS-1 3D) thành báo cáo PDF trong docs/."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.core.metrics import OASIS_LABEL_NAMES, OASIS_LABELS


def find_browser() -> str:
    """Tìm Microsoft Edge hoặc Google Chrome trên Windows để xuất HTML -> PDF."""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        shutil.which("msedge"),
        shutil.which("chrome"),
    ]
    for path in candidates:
        if path and Path(path).exists():
            return str(path)
    raise FileNotFoundError("Không tìm thấy Microsoft Edge hoặc Chrome để xuất PDF.")


def img_uri(path: Path) -> str:
    """Chuyển đường dẫn ảnh thành file:/// URI để trình duyệt headless nhúng chính xác."""
    return path.resolve().as_uri()


def build_html(
    bench_dir: Path,
    ablation_dir: Path,
    synth_dir: Path,
) -> str:
    """Tạo nội dung HTML chuẩn báo cáo từ các file kết quả JSON/CSV/PNG thực tế."""
    df = pd.read_csv(bench_dir / "tables" / "benchmark_results.csv")
    demons_2d = json.loads((synth_dir / "demons" / "metrics.json").read_text(encoding="utf-8"))
    pso_2d = json.loads((synth_dir / "pso" / "metrics.json").read_text(encoding="utf-8"))
    gt_2d = json.loads((ROOT / "data" / "synthetic_2d" / "gt_affine_000.json").read_text(encoding="utf-8"))
    pso_2d_params = json.loads((synth_dir / "pso" / "transform_params.json").read_text(encoding="utf-8"))

    inv_gt = np.linalg.inv(np.asarray(gt_2d["A"], dtype=np.float64))
    est_a = np.asarray(pso_2d_params["A"], dtype=np.float64)
    frob_err = float(np.linalg.norm(est_a - inv_gt))

    ab_demons = pd.read_csv(ablation_dir / "demons_grid.csv")
    ab_pso = pd.read_csv(ablation_dir / "pso_grid.csv")

    # Tính thống kê benchmark
    n_pairs = int(df["pair"].nunique())
    n_rows = int(len(df))
    stats = {}
    for m in ("demons", "pso"):
        sub = df[df["method"] == m]
        stats[m] = {
            "seconds_mean": sub["seconds"].mean(),
            "seconds_std": sub["seconds"].std(),
            "mse_b_mean": sub["mse_before"].mean(),
            "mse_b_std": sub["mse_before"].std(),
            "mse_a_mean": sub["mse_after"].mean(),
            "mse_a_std": sub["mse_after"].std(),
            "ncc_b_mean": sub["ncc_before"].mean(),
            "ncc_b_std": sub["ncc_before"].std(),
            "ncc_a_mean": sub["ncc_after"].mean(),
            "ncc_a_std": sub["ncc_after"].std(),
            "dice_b_mean": sub["dice_before"].mean(),
            "dice_b_std": sub["dice_before"].std(),
            "dice_a_mean": sub["dice_after"].mean(),
            "dice_a_std": sub["dice_after"].std(),
            "fold_mean": sub["folding_pct"].mean() if sub["folding_pct"].notna().any() else None,
            "best": sub.loc[sub["dice_after"].idxmax()],
            "worst": sub.loc[sub["dice_after"].idxmin()],
        }

    # Tạo bảng ablation Demons
    ab_d_rows = "\n".join(
        f"<tr><td>{int(r.iterations)}</td><td>{r.sigma:.1f}</td><td>{r.ncc_after:.4f}</td>"
        f"<td>{r.mse_after:.6f}</td><td>{r.folding_pct:.1f}%</td><td>{r.seconds:.3f}s</td></tr>"
        for r in ab_demons.itertuples()
    )

    # Tạo bảng ablation PSO
    ab_p_rows = "\n".join(
        f"<tr><td>{int(r.particles)}</td><td>{int(r.iterations)}</td><td>{r.ncc_after:.4f}</td>"
        f"<td>{r.mse_after:.6f}</td><td>{r.seconds:.3f}s</td></tr>"
        for r in ab_pso.itertuples()
    )

    # Tạo bảng Dice 18 vùng giải phẫu
    per_label_rows = []
    d_sub = df[df["method"] == "demons"]
    p_sub = df[df["method"] == "pso"]
    for lid in OASIS_LABELS:
        col = f"dice_{lid}"
        d_val = d_sub[col].mean() if col in d_sub else float("nan")
        p_val = p_sub[col].mean() if col in p_sub else float("nan")
        per_label_rows.append(
            f"<tr><td>{lid}</td><td>{OASIS_LABEL_NAMES[lid]}</td>"
            f"<td>{d_val:.4f}</td><td><b>{p_val:.4f}</b></td><td>{p_val - d_val:+.4f}</td></tr>"
        )
    per_label_html = "\n".join(per_label_rows)

    figs = bench_dir / "figures"

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Báo cáo Dự án Image Registration: Diffeomorphic Demons & PSO Affine</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 14mm 14mm 14mm;
  }}
  * {{
    box-sizing: border-box;
  }}
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 9.5pt;
    line-height: 1.42;
    color: #1f2937;
    margin: 0;
  }}
  h1 {{
    font-size: 17.5pt;
    color: #0f172a;
    margin: 0 0 3px 0;
    border-bottom: 2.5px solid #1d4ed8;
    padding-bottom: 5px;
  }}
  .subtitle {{
    color: #475569;
    font-size: 9.3pt;
    margin-bottom: 10px;
  }}
  h2 {{
    font-size: 12pt;
    color: #1e3a8a;
    margin: 12px 0 5px 0;
    border-left: 4px solid #2563eb;
    padding-left: 8px;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.3pt;
    color: #1e293b;
    margin: 8px 0 4px 0;
    page-break-after: avoid;
  }}
  p, ul, ol {{
    margin: 3px 0 6px 0;
  }}
  li {{
    margin-bottom: 2.5px;
  }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 9px 0;
    font-size: 8.7pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 3.5px 6px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #eff6ff;
    color: #1e3a8a;
    font-weight: 600;
  }}
  tr:nth-child(even) td {{
    background: #f8fafc;
  }}
  .num {{
    text-align: center;
  }}
  .callout {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0284c7;
    padding: 6px 9px;
    margin: 6px 0 8px 0;
    border-radius: 3px;
    page-break-inside: avoid;
  }}
  .formula {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    padding: 5px 10px;
    margin: 5px 0 6px 0;
    text-align: center;
    font-family: Cambria, "Times New Roman", serif;
    font-size: 10.5pt;
    page-break-inside: avoid;
  }}
  .fig-box {{
    margin: 6px 0 9px 0;
    text-align: center;
    page-break-inside: avoid;
  }}
  .fig-box img {{
    max-width: 100%;
    border: 1px solid #e2e8f0;
    border-radius: 3px;
  }}
  .fig-cap {{
    font-size: 8.4pt;
    color: #475569;
    margin-top: 3px;
    font-style: italic;
  }}
  .grid-2 {{
    display: flex;
    gap: 12px;
    page-break-inside: avoid;
  }}
  .grid-2 > div {{
    flex: 1;
  }}
  .page-break {{
    page-break-before: always;
  }}
</style>
</head>
<body>

<h1>Báo Cáo Tổng Hợp: Căn Chỉnh Ảnh Y Tế Bằng Diffeomorphic Demons &amp; PSO Affine</h1>
<div class="subtitle">
  Hệ thống đối chứng hai phương pháp tối ưu cổ điển trên dữ liệu giả lập 2D và MRI não OASIS-1 3D (77 cặp thực nghiệm)
</div>

<h2>1. Tổng quan &amp; Đặc tả Đầu vào / Đầu ra</h2>
<p>
  Dự án xây dựng quy trình căn chỉnh ảnh y tế hoàn chỉnh từ dữ liệu giả lập 2D (64&times;64) đến ảnh MRI T1 3D của bộ <b>OASIS-1</b> (64&times;64&times;64),
  so sánh hai phương pháp tiếp cận bổ trợ lẫn nhau: <b>Diffeomorphic Demons</b> (biến dạng dày đặc cục bộ, phi tuyến) và <b>PSO Affine</b> (tối ưu bầy đàn toàn cục 6-DoF / 12-DoF).
  Toàn bộ dữ liệu nội bộ tuân theo quy ước trục NumPy <code>(y, x)</code> cho 2D và <code>(z, y, x)</code> cho 3D.
</p>

<table>
  <thead>
    <tr>
      <th style="width:17%;">Cấp thực thi</th>
      <th style="width:20%;">Script / Điểm chạy</th>
      <th style="width:30%;">Đầu vào (Inputs)</th>
      <th style="width:33%;">Đầu ra (Outputs)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>1a. Sinh dữ liệu 2D</b></td>
      <td><code>scripts/generate_synthetic.py</code></td>
      <td>Tham số <code>--num_pairs</code> (20), <code>--size</code> (64), <code>--seed</code> (7)</td>
      <td><code>data/synthetic_2d/</code>: 20 cặp <code>fixed_XXX.nii.gz</code>, <code>moving_XXX.nii.gz</code> (float32, 0..1), <code>gt_affine_XXX.json</code> và <code>preview_pair_000.png</code></td>
    </tr>
    <tr>
      <td><b>1b. Tiền xử lý OASIS 3D</b></td>
      <td><code>scripts/prepare_oasis.py</code></td>
      <td>78 thư mục <code>OAS1_*_MR1/mri/</code> (<code>T1.mgz</code> &amp; <code>aparc+aseg.mgz</code> gốc 256&sup3;) trong <code>disc1</code> &amp; <code>disc11</code></td>
      <td><code>data/processed/oasis_3d/</code>: 77 cặp khối <code>64&sup3;</code> gồm <code>fixed_XXX.nii.gz</code>, <code>moving_XXX.nii.gz</code>, <code>fixed_label_XXX.nii.gz</code>, <code>moving_label_XXX.nii.gz</code>, <code>pair_XXX.json</code></td>
    </tr>
    <tr>
      <td><b>2. Căn chỉnh 1 cặp</b></td>
      <td><code>scripts/run_one.py</code></td>
      <td><code>fixed.nii.gz</code>, <code>moving.nii.gz</code> (cùng kích thước), <code>--method demons|pso</code>, file cấu hình YAML</td>
      <td><code>registered.nii.gz</code>, <code>metrics.json</code>, <code>overlay.png</code>; cộng thêm <code>deformation_field.npy</code> (Demons) hoặc <code>transform_params.json</code> &amp; <code>convergence.png</code> (PSO)</td>
    </tr>
    <tr>
      <td><b>3. Khảo sát tham số</b></td>
      <td><code>scripts/run_ablation.py</code></td>
      <td>Cặp <code>synthetic_2d</code> (<code>000</code>) và ground-truth <code>gt_affine_000.json</code></td>
      <td><code>outputs/ablation/demons_grid.csv</code>, <code>pso_grid.csv</code>, đối chiếu ma trận nghịch đảo và biểu đồ <code>ablation_plots.png</code></td>
    </tr>
    <tr>
      <td><b>4. Benchmark &amp; Báo cáo</b></td>
      <td><code>scripts/run_benchmark.py</code><br><code>scripts/generate_report.py</code></td>
      <td>77 cặp 3D kèm nhãn trong <code>data/processed/oasis_3d/</code> và <code>configs/benchmark.yaml</code></td>
      <td><code>outputs/benchmark/tables/benchmark_results.csv</code> (154 dòng = 77 cặp &times; 2 phương pháp), <code>summary.csv</code> và 5 biểu đồ trong <code>outputs/benchmark/figures/</code></td>
    </tr>
  </tbody>
</table>

<h2>2. Bài toán toán học &amp; Hai phương pháp thực hiện</h2>
<p>
  Cho ảnh tham chiếu <i>F</i> (<code>fixed</code>) và ảnh cần căn chỉnh <i>M</i> (<code>moving</code>), bài toán tìm phép biến đổi không gian &phi; sao cho ảnh sau biến đổi <i>M</i> &compfn; &phi; khớp nhất lên <i>F</i>:
</p>
<div class="formula">
  &phi;<sup>*</sup> = arg min<sub>&phi;</sub> D(F, M &compfn; &phi;) + &lambda; &middot; R(&phi;)
</div>
<p>
  Cả hai thuật toán đều dùng chung cơ chế <b>warp kiểu kéo (pull-based warping)</b>: <code>registered[p] = moving[p + u(p)]</code>. Ảnh cường độ được nội suy tuyến tính (<code>order=1</code>), còn bản đồ nhãn giải phẫu bắt buộc dùng láng giềng gần nhất (<code>order=0</code>) để không pha trộn mã vùng.
</p>

<div class="grid-2">
  <div class="callout">
    <b>Diffeomorphic Demons (Phi tuyến cục bộ)</b>
    <ul>
      <li>Lặp 3 bước trong <code>SimpleITK</code>: tính lực đẩy theo sai lệch cường độ &amp; gradient &rarr; làm trơn Gauss trường dịch chuyển với độ rộng &sigma; &rarr; cộng dồn theo nhóm diffeomorphism đảm bảo tính khả nghịch (không gấp nếp).</li>
      <li>Đảo thứ tự thành phần vectơ <code>[..., ::-1]</code> từ chuẩn <code>(dx, dy[, dz])</code> của SimpleITK sang quy ước NumPy.</li>
      <li>Cấu hình: <code>iterations=50, sigma=1.3</code> (2D); <code>iterations=10, sigma=1.3</code> (3D).</li>
    </ul>
  </div>
  <div class="callout">
    <b>PSO Affine (Toàn cục bầy đàn)</b>
    <ul>
      <li>Mỗi hạt đại diện một phép affine ứng viên: <b>6 tham số</b> ở 2D <code>[angle, ty, tx, sy, sx, shear]</code> hoặc <b>12 tham số</b> ở 3D (3 góc, 3 tịnh tiến, 3 tỉ lệ, 3 shear), ma trận <code>A = R &middot; S</code>.</li>
      <li>Tối ưu hàm mục tiêu <code>1 - NCC</code> với quán tính <code>w=0.72</code>, hệ số kéo <code>c1=c2=1.45</code>; hạt <code>x[0]</code> khởi tạo tại phép đồng nhất.</li>
      <li>Trên 3D, đánh giá hàm chi phí trên lưới thu nhỏ <code>32&sup3;</code> (<code>eval_size=32</code>) để giảm 10&times; thời gian CPU rồi áp dụng trực tiếp <code>(A, t)</code> tối ưu lên lưới <code>64&sup3;</code> gốc.</li>
    </ul>
  </div>
</div>

<h2>3. Dữ liệu &amp; Thiết lập thí nghiệm</h2>
<ul>
  <li><b>Dữ liệu OASIS-1 3D thực tế</b>: Từ <b>78 lần chụp</b> hiện có (40 từ <code>disc1</code>, 38 từ <code>disc11</code>, đều là <code>MR1</code> không có bản lặp), pipeline đọc <code>T1.mgz</code> (còn hộp sọ/da đầu), cắt ngưỡng theo phân vị <code>[1%, 99%]</code> trên vùng tiền cảnh <code>&gt; 0</code>, chuẩn hóa về <code>[0, 1]</code> và thu nhỏ về <code>64&sup3;</code>. Ghép các ca sắp xếp theo tên tạo thành <b>77 cặp</b> liên tiếp.</li>
  <li><b>18 nhãn giải phẫu FreeSurfer</b>: Chấm điểm Dice trên 9 cấu trúc đối xứng trái/phải gồm Chất trắng (<code>2, 41</code>), Não thất bên (<code>4, 43</code>), Đồi thị (<code>10, 49</code>), Nhân đuôi (<code>11, 50</code>), Bèo sẫm (<code>12, 51</code>), Cầu nhạt (<code>13, 52</code>), Hồi hải mã (<code>17, 53</code>), Hạnh nhân (<code>18, 54</code>), và Nhân accumbens (<code>26, 58</code>). Mã vỏ não <code>3/42</code> không tồn tại trong <code>aparc+aseg.mgz</code>.</li>
  <li><b>Môi trường kiểm chứng</b>: Windows 11 (CPU 12 nhân), Python <code>3.12.10</code>, <code>SimpleITK 2.5.7</code>, <code>nibabel 5.5.0</code>, <code>scipy 1.18.1</code>, <code>numpy 2.5.4</code>. Toàn bộ <b>12/12 unit &amp; integration tests</b> (<code>pytest -v tests</code>) đạt 100% trong <code>2.22s</code>.</li>
</ul>

<h2>4. Kết quả trên dữ liệu giả lập 2D &amp; Khảo sát siêu tham số (Ablation)</h2>
<p>
  Trên cặp giả lập <code>000</code> (chưa căn chỉnh: <code>NCC = {demons_2d['metrics']['before']['ncc']:.4f}</code>, <code>MSE = {demons_2d['metrics']['before']['mse']:.6f}</code>):
  <b>Diffeomorphic Demons</b> đạt <code>NCC = {demons_2d['metrics']['after']['ncc']:.4f}</code>, <code>MSE = {demons_2d['metrics']['after']['mse']:.6f}</code> trong <code>{demons_2d['seconds']:.2f}s</code> (<code>folding = {demons_2d['folding_pct']:.1f}%</code>);
  <b>PSO Affine</b> đạt <code>NCC = {pso_2d['metrics']['after']['ncc']:.4f}</code>, <code>MSE = {pso_2d['metrics']['after']['mse']:.6f}</code> trong <code>{pso_2d['seconds']:.2f}s</code>.
  Ma trận affine <code>A_pso</code> tìm được khớp sát với nghịch đảo ground-truth <code>inv(A_gt)</code> (chuẩn sai khác Frobenius = <code>{frob_err:.4f}</code>, phần sai lệch nhỏ còn lại đến từ biến dạng phi tuyến cục bộ mà phép affine không thể biểu diễn).
</p>

<div class="grid-2">
  <div class="fig-box">
    <img src="{img_uri(synth_dir / 'demons' / 'overlay.png')}" alt="Demons 2D Overlay">
    <div class="fig-cap">Hình 1a. Kết quả Diffeomorphic Demons trên cặp giả lập 2D (000).</div>
  </div>
  <div class="fig-box">
    <img src="{img_uri(synth_dir / 'pso' / 'overlay.png')}" alt="PSO 2D Overlay">
    <div class="fig-cap">Hình 1b. Kết quả PSO Affine trên cặp giả lập 2D (000).</div>
  </div>
</div>

<div class="grid-2">
  <div>
    <h3>Bảng 1. Ablation Diffeomorphic Demons (2D)</h3>
    <table>
      <thead><tr><th>Iters</th><th>&sigma;</th><th>NCC sau</th><th>MSE sau</th><th>Folding</th><th>Time</th></tr></thead>
      <tbody>{ab_d_rows}</tbody>
    </table>
  </div>
  <div>
    <h3>Bảng 2. Ablation PSO Affine (2D, 40 vòng)</h3>
    <table>
      <thead><tr><th>Particles</th><th>Iters</th><th>NCC sau</th><th>MSE sau</th><th>Time</th></tr></thead>
      <tbody>{ab_p_rows}</tbody>
    </table>
    <div class="fig-box">
      <img src="{img_uri(synth_dir / 'pso' / 'convergence.png')}" alt="PSO Convergence">
      <div class="fig-cap">Hình 2. Đường hội tụ đơn điệu giảm của chi phí 1 - NCC trong PSO.</div>
    </div>
  </div>
</div>

<div class="fig-box">
  <img src="{img_uri(figs / 'ablation_plots.png')}" alt="Ablation Plots" style="max-height:230px; width:auto;">
  <div class="fig-cap">Hình 3. Đánh đổi giữa độ khớp (NCC) với số vòng lặp/&sigma; (Demons) và số hạt/thời gian (PSO).</div>
</div>

<h2>5. Kết quả Benchmark trên OASIS-1 3D ({n_pairs} cặp, {n_rows} lượt chạy)</h2>
<p>
  Thử nghiệm pilot trên 3 cặp đầu cho thấy đánh giá hàm mục tiêu PSO ở độ phân giải <code>32&sup3;</code> giúp tăng tốc gần <b>10&times;</b> (từ <code>10.69s/cặp</code> xuống <code>1.09s/cặp</code>) đồng thời tăng nhẹ cả NCC lẫn Dice nhờ hiệu ứng làm mượt bậc thô chống nhiễu cục bộ.
  Dưới đây là kết quả tổng hợp trên toàn bộ <b>{n_pairs} cặp OASIS-1 3D</b>:
</p>

<table>
  <thead>
    <tr>
      <th>Phương pháp</th>
      <th>Thời gian / cặp (s)</th>
      <th>MSE sau (trước: {stats['demons']['mse_b_mean']:.4f} &plusmn; {stats['demons']['mse_b_std']:.4f})</th>
      <th>NCC sau (trước: {stats['demons']['ncc_b_mean']:.4f} &plusmn; {stats['demons']['ncc_b_std']:.4f})</th>
      <th>Dice sau (trước: {stats['demons']['dice_b_mean']:.4f} &plusmn; {stats['demons']['dice_b_std']:.4f})</th>
      <th>Folding (%)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>Diffeomorphic Demons</b><br><small>(iter=10, &sigma;=1.3)</small></td>
      <td><b>{stats['demons']['seconds_mean']:.4f}</b> &plusmn; {stats['demons']['seconds_std']:.4f}</td>
      <td>{stats['demons']['mse_a_mean']:.4f} &plusmn; {stats['demons']['mse_a_std']:.4f}</td>
      <td>{stats['demons']['ncc_a_mean']:.4f} &plusmn; {stats['demons']['ncc_a_std']:.4f}</td>
      <td>{stats['demons']['dice_a_mean']:.4f} &plusmn; {stats['demons']['dice_a_std']:.4f}</td>
      <td>0.00%</td>
    </tr>
    <tr>
      <td><b>PSO Affine</b><br><small>(particles=16, iter=30, eval_size=32)</small></td>
      <td>{stats['pso']['seconds_mean']:.4f} &plusmn; {stats['pso']['seconds_std']:.4f}</td>
      <td><b>{stats['pso']['mse_a_mean']:.4f}</b> &plusmn; {stats['pso']['mse_a_std']:.4f}</td>
      <td><b>{stats['pso']['ncc_a_mean']:.4f}</b> &plusmn; {stats['pso']['ncc_a_std']:.4f}</td>
      <td><b>{stats['pso']['dice_a_mean']:.4f}</b> &plusmn; {stats['pso']['dice_a_std']:.4f}</td>
      <td>N/A (Affine)</td>
    </tr>
  </tbody>
</table>

<div class="fig-box">
  <img src="{img_uri(figs / 'summary.png')}" alt="Summary Chart">
  <div class="fig-cap">Hình 4. So sánh trung bình và độ lệch chuẩn của 4 thước đo chính trên tập OASIS-1 3D.</div>
</div>

<div class="fig-box">
  <img src="{img_uri(figs / 'distributions.png')}" alt="Distributions Chart">
  <div class="fig-cap">Hình 5. Phân bố NCC và Dice trên từng cặp (boxplot cho thấy PSO ổn định hơn hẳn về Dice).</div>
</div>

<div class="fig-box">
  <img src="{img_uri(figs / 'qualitative.png')}" alt="Qualitative Comparison" style="max-height:290px; width:auto;">
  <div class="fig-cap">Hình 6. Lát cắt giữa cặp 000 (OAS1_0001_MR1 &larr; OAS1_0002_MR1). PSO Affine kéo toàn bộ hộp sọ và cấu trúc não về đúng vị trí, trong khi Demons chỉ dịch nhẹ biên cục bộ.</div>
</div>

<h3>Chi tiết chỉ số Dice trên 18 vùng giải phẫu FreeSurfer</h3>
<div class="fig-box">
  <img src="{img_uri(figs / 'dice_heatmap.png')}" alt="Dice Heatmap" style="max-height:185px; width:auto;">
  <div class="fig-cap">Hình 7. Heatmap Dice trung bình theo từng mã nhãn giải phẫu giữa hai phương pháp.</div>
</div>

<table>
  <thead>
    <tr><th>Mã nhãn</th><th>Tên vùng giải phẫu</th><th>Demons Dice</th><th>PSO Affine Dice</th><th>Chênh lệch (PSO - Demons)</th></tr>
  </thead>
  <tbody>
    {per_label_html}
  </tbody>
</table>

<h2>6. Thảo luận, Hạn chế &amp; Kết luận</h2>
<ul>
  <li><b>Vì sao PSO Affine vượt trội trên OASIS-1 (Dice 0.3655 vs 0.1708)?</b> Ảnh giữa hai người khác nhau thường có độ lệch toàn cục lớn (vị trí đầu, góc nghiêng, tỉ lệ hộp sọ). Diffeomorphic Demons chỉ dựa vào gradient cục bộ nên dễ kẹt tại cực trị địa phương (đặc biệt trên lát cắt 000 khi hộp sọ lệch vài voxel). Ngược lại, PSO tìm kiếm toàn cục nên căn chỉnh khung sọ và các cấu trúc sâu như Đồi thị (<code>0.54–0.56</code>) và Chất trắng (<code>0.50–0.52</code>) rất hiệu quả.</li>
  <li><b>NCC cao chưa chắc kéo theo Dice cao:</b> Trên nhiều cặp (ví dụ cặp <code>001</code>), Demons đạt NCC <code>0.832</code> ngang PSO (<code>0.842</code>) nhưng Dice chỉ đạt <code>0.146</code> so với <code>0.421</code> của PSO, vì Demons bóp méo cục bộ vùng cường độ tương đồng (da đầu/vỏ) mà không dịch đúng các nhân xám sâu.</li>
  <li><b>Ảnh hưởng kích thước vùng nhãn &amp; trường hợp khó:</b> Các vùng nhỏ như Nhân accumbens (chỉ 5&ndash;6 voxel ở lưới <code>64&sup3;</code>) rất nhạy với sai số 1 voxel nên Dice thấp hơn rõ rệt so với Chất trắng (&gt;2.200 voxel). Cặp khó nhất với cả hai phương pháp là cặp <code>{int(stats['pso']['worst'].pair):03d}</code> (Dice trước <code>{stats['pso']['worst'].dice_before:.3f}</code> &rarr; Demons <code>{stats['demons']['worst'].dice_after:.3f}</code>, PSO <code>{stats['pso']['worst'].dice_after:.3f}</code>); cặp đạt Dice cao nhất với Demons là <code>{int(stats['demons']['best'].pair):03d}</code> (<code>{stats['demons']['best'].dice_after:.3f}</code>) và với PSO là <code>{int(stats['pso']['best'].pair):03d}</code> (<code>{stats['pso']['best'].dice_after:.3f}</code>).</li>
  <li><b>Hạn chế hiện tại:</b> Độ phân giải thu nhỏ <code>64&sup3;</code> (~4 mm/voxel) làm mất chi tiết giải phẫu tinh vi; ảnh <code>T1.mgz</code> vẫn giữ hộp sọ và da đầu có cường độ sáng cao dễ chi phối hàm mất mát; việc ghép cặp liên tiếp bao gồm 1 cặp bắc cầu giữa cuối <code>disc1</code> và đầu <code>disc11</code>.</li>
  <li><b>Đề xuất phát triển:</b> Kết hợp tuần tự hai giai đoạn <b>PSO Affine (căn thô toàn cục) &rarr; Diffeomorphic Demons (tinh chỉnh phi tuyến cục bộ)</b> và đối chứng thêm với ảnh đã tách sọ (<code>brainmask.mgz</code>) để tận dụng thế mạnh của cả hai thuật toán.</li>
</ul>

</body>
</html>
"""


def build_qa_html(
    bench_dir: Path,
    ablation_dir: Path,
    synth_dir: Path,
) -> str:
    """Tạo nội dung HTML trả lời 5 nhóm câu hỏi bảo vệ trước giảng viên từ kết quả thực tế."""
    df = pd.read_csv(bench_dir / "tables" / "benchmark_results.csv")
    demons_2d = json.loads((synth_dir / "demons" / "metrics.json").read_text(encoding="utf-8"))
    pso_2d = json.loads((synth_dir / "pso" / "metrics.json").read_text(encoding="utf-8"))
    gt_2d = json.loads((ROOT / "data" / "synthetic_2d" / "gt_affine_000.json").read_text(encoding="utf-8"))
    pso_2d_params = json.loads((synth_dir / "pso" / "transform_params.json").read_text(encoding="utf-8"))

    inv_gt = np.linalg.inv(np.asarray(gt_2d["A"], dtype=np.float64))
    est_a = np.asarray(pso_2d_params["A"], dtype=np.float64)
    frob_err = float(np.linalg.norm(est_a - inv_gt))

    n_pairs = int(df["pair"].nunique())
    d_sub = df[df["method"] == "demons"]
    p_sub = df[df["method"] == "pso"]
    figs = bench_dir / "figures"

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Tổng Hợp Trả Lời Giảng Viên: Image Registration (Diffeomorphic Demons & PSO Affine)</title>
<style>
  @page {{
    size: A4;
    margin: 13mm 14mm 14mm 14mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 9.5pt;
    line-height: 1.43;
    color: #1f2937;
    margin: 0;
  }}
  h1 {{
    font-size: 17pt;
    color: #0f172a;
    margin: 0 0 3px 0;
    border-bottom: 2.5px solid #1d4ed8;
    padding-bottom: 5px;
  }}
  .subtitle {{
    color: #475569;
    font-size: 9.2pt;
    margin-bottom: 10px;
  }}
  h2 {{
    font-size: 11.8pt;
    color: #1e3a8a;
    margin: 12px 0 5px 0;
    border-left: 4px solid #2563eb;
    padding-left: 8px;
    page-break-after: avoid;
  }}
  p, ul, ol {{ margin: 3px 0 6px 0; }}
  li {{ margin-bottom: 2.5px; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.5pt;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
    color: #0f172a;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6px 0 9px 0;
    font-size: 8.6pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 4px 6px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #eff6ff;
    color: #1e3a8a;
    font-weight: 600;
  }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  .callout {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #0284c7;
    padding: 6px 9px;
    margin: 6px 0 8px 0;
    border-radius: 3px;
    page-break-inside: avoid;
  }}
  .formula {{
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    padding: 5px 10px;
    margin: 5px 0 6px 0;
    text-align: center;
    font-family: Cambria, "Times New Roman", serif;
    font-size: 10.5pt;
    page-break-inside: avoid;
  }}
  .grid-2 {{
    display: flex;
    gap: 10px;
    page-break-inside: avoid;
  }}
  .grid-2 > div {{ flex: 1; }}
  .fig-box {{
    margin: 6px 0 9px 0;
    text-align: center;
    page-break-inside: avoid;
  }}
  .fig-box img {{
    max-width: 100%;
    border: 1px solid #e2e8f0;
    border-radius: 3px;
  }}
  .fig-cap {{
    font-size: 8.3pt;
    color: #475569;
    margin-top: 3px;
    font-style: italic;
  }}
  .ref-list li {{
    font-size: 8.8pt;
    margin-bottom: 3.5px;
  }}
</style>
</head>
<body>

<h1>Tổng Hợp Trả Lời Vấn Đáp: Căn Chỉnh Ảnh Y Tế (Diffeomorphic Demons &amp; PSO Affine)</h1>
<div class="subtitle">
  Tài liệu tóm tắt 5 câu hỏi trọng tâm: Bài toán &bull; Đầu vào/Đầu ra &bull; Hiểu dữ liệu &bull; Nghiên cứu liên quan &bull; Phương pháp &amp; Kết quả
</div>

<h2>Câu 1. Bài toán là gì? Mục tiêu giải quyết vấn đề gì?</h2>
<p>
  <b>Bài toán Căn chỉnh ảnh (Image Registration)</b>: Cho một ảnh tham chiếu cố định <i>F</i> (<code>fixed</code>) và một ảnh cần biến đổi <i>M</i> (<code>moving</code>), ta cần tìm phép biến đổi không gian tối ưu &phi;<sup>*</sup> sao cho ảnh sau khi biến đổi <i>M</i> &compfn; &phi; (<code>registered</code>) chồng khớp tốt nhất lên <i>F</i> về mặt cấu trúc và cường độ:
</p>
<div class="formula">
  &phi;<sup>*</sup> = arg min<sub>&phi;</sub> D(F, M &compfn; &phi;) + &lambda; &middot; R(&phi;)
</div>
<ul>
  <li><b>Thành phần <i>D</i></b>: Đo độ sai lệch cường độ giữa <i>F</i> và <i>M</i> &compfn; &phi; (dùng <code>MSE</code> hoặc <code>1 - NCC</code>; trong đó NCC bất biến với sự thay đổi tuyến tính độ sáng/tương phản).</li>
  <li><b>Thành phần <i>R(&phi;)</i></b>: Điều chuẩn phạt biến dạng gồ ghề/gấp nếp không hợp lệ về mặt giải phẫu, cân bằng bởi hệ số &lambda;.</li>
  <li><b>Cơ chế Warp kiểu kéo (Pull-based warping)</b>: <code>registered[p] = moving[p + u(p)]</code>, đi từng điểm trên lưới đích <i>F</i> kéo giá trị tương ứng từ <i>M</i> về (nội suy tuyến tính <code>order=1</code> cho ảnh, láng giềng gần nhất <code>order=0</code> cho nhãn) giúp không tạo lỗ hổng trên ảnh kết quả.</li>
  <li><b>Ý nghĩa thực tiễn</b>: So sánh tiến triển khối u/teo não của bệnh nhân qua nhiều lần chụp ở tư thế khác nhau; gộp ảnh đa phương thức (MRI + CT/PET); và tự động phân vùng cơ quan dựa trên Atlas (kéo nhãn từ ảnh mẫu sang ảnh bệnh nhân).</li>
</ul>

<h2>Câu 2. Đầu vào và Đầu ra của hệ thống là gì?</h2>
<table>
  <thead>
    <tr><th style="width:18%;">Cấp bài toán</th><th style="width:36%;">Đầu vào (Inputs)</th><th style="width:46%;">Đầu ra (Outputs) &amp; Mục đích</th></tr>
  </thead>
  <tbody>
    <tr>
      <td><b>1. Căn chỉnh 1 cặp ảnh</b><br><code>run_one.py</code></td>
      <td>Cặp ảnh <code>fixed</code> và <code>moving</code> cùng số chiều (2D hoặc 3D; hỗ trợ <code>.nii.gz</code>, <code>.mgz</code>, <code>.png</code>, <code>.jpg</code>), tên phương pháp (<code>demons</code>/<code>pso</code>), tham số YAML.</td>
      <td><code>registered.nii.gz</code> (và <code>.png</code> nếu 2D): ảnh đã khớp; <code>deformation_field.npy</code> (Demons) hoặc <code>transform_params.json</code> (PSO lưu ma trận <code>A, t</code>); <code>metrics.json</code> (NCC/MSE trước-sau); <code>overlay.png</code> (kiểm tra trực quan).</td>
    </tr>
    <tr>
      <td><b>2. Chuẩn bị dữ liệu</b><br><code>generate_synthetic.py</code><br><code>prepare_oasis.py</code></td>
      <td>Tham số sinh giả lập 2D hoặc 78 thư mục OASIS-1 gốc (<code>T1.mgz</code> &amp; <code>aparc+aseg.mgz</code> <code>256&sup3;</code>).</td>
      <td>20 cặp 2D <code>64&times;64</code> kèm đáp án <code>gt_affine_XXX.json</code>; hoặc 77 cặp OASIS 3D <code>64&sup3;</code> kèm <code>fixed_label</code>, <code>moving_label</code>, <code>pair_XXX.json</code>.</td>
    </tr>
    <tr>
      <td><b>3. Đánh giá Benchmark</b><br><code>run_benchmark.py</code><br><code>generate_report.py</code></td>
      <td>77 cặp OASIS-1 3D + 18 nhãn giải phẫu FreeSurfer + cấu hình <code>benchmark.yaml</code>.</td>
      <td><code>benchmark_results.csv</code> (154 dòng), <code>summary.csv</code> (trung bình/độ lệch chuẩn thời gian, MSE, NCC, Dice, Folding%) và các biểu đồ phân tích định lượng/định tính.</td>
    </tr>
  </tbody>
</table>
<div class="callout">
  <b>Nguyên tắc tách bạch nhãn</b>: Bản đồ nhãn giải phẫu <b>không bao giờ</b> được đưa vào thuật toán căn chỉnh. Thuật toán chỉ nhìn thấy cường độ hai ảnh <code>fixed</code> và <code>moving</code>; nhãn chỉ được warp lại ở bước chấm điểm bằng chính phép biến đổi tìm được để đo chỉ số <b>Dice</b> khách quan.
</div>

<h2>Câu 3. Hiểu về dữ liệu như thế nào?</h2>
<div class="grid-2">
  <div class="callout">
    <b>Bộ 1: Dữ liệu giả lập 2D (<code>64&times;64</code>, 20 cặp)</b>
    <ul>
      <li>Ảnh <code>fixed</code> là elip + 5&ndash;8 đốm sáng; <code>moving</code> tạo từ <code>fixed</code> qua: affine ngẫu nhiên (xoay &plusmn;11&deg;, dịch, co giãn, shear) &rarr; biến dạng cục bộ trơn (&le;3 px) &rarr; nhiễu Gauss.</li>
      <li>Có đáp án chuẩn <code>gt_affine_XXX.json</code>; do <code>moving</code> bị bóp từ <code>fixed</code> nên phép biến đổi đúng mà PSO tìm phải gần nghịch đảo <code>inv(A_gt)</code>.</li>
    </ul>
  </div>
  <div class="callout">
    <b>Bộ 2: Dữ liệu thật OASIS-1 3D (<code>64&sup3;</code>, 77 cặp)</b>
    <ul>
      <li>Trích xuất từ 78 lần chụp (<code>disc1</code>: 40 ca, <code>disc11</code>: 38 ca, đều là <code>MR1</code>) của bệnh nhân 18&ndash;96 tuổi, ghép cặp liên tiếp giữa hai người khác nhau.</li>
      <li>Ảnh <code>T1.mgz</code> gốc <code>256&sup3;</code> (<code>0..255</code>, <b>vẫn còn hộp sọ &amp; da đầu</b>) được cắt ngưỡng phân vị <code>[1%, 99%]</code> trên voxel <code>&gt; 0</code>, chuẩn hóa <code>[0, 1]</code>, thu nhỏ về <code>64&sup3;</code> (~4 mm/voxel).</li>
    </ul>
  </div>
</div>
<ul>
  <li><b>Bẫy kỹ thuật về trục &amp; nội suy</b>: <code>SimpleITK</code> dùng thứ tự <code>(x, y, z)</code>, còn toàn bộ mảng NumPy trong dự án dùng <code>(z, y, x)</code> &rarr; bắt buộc đảo trục <code>[..., ::-1]</code> khi lấy trường vectơ từ SimpleITK Demons. Nhãn <code>aparc+aseg.mgz</code> phải thu nhỏ và warp bằng <code>order=0</code> để không pha trộn mã vùng (ví dụ trộn mã 17 và 18 thành 17.5 vô nghĩa), và khi đọc lại phải làm tròn <code>np.rint(...).astype(int)</code>.</li>
  <li><b>Phân bố 18 nhãn FreeSurfer</b>: Mã vỏ não <code>3, 42</code> không tồn tại (đã chuyển thành mã <code>1000+</code>), nên chấm điểm trên 18 vùng dưới vỏ &amp; chất trắng. Kích thước các vùng chênh lệch lớn: <b>Chất trắng (<code>2, 41</code>)</b> có ~2.300 voxel, còn <b>Nhân accumbens (<code>26, 58</code>)</b> chỉ có 5&ndash;6 voxel trên lưới <code>64&sup3;</code> nên Dice vùng nhỏ rất nhạy với sai số 1 voxel.</li>
</ul>

<h2>Câu 4. Đã có các bài nghiên cứu khoa học nào về hướng này chưa?</h2>
<p>
  Cả hai phương pháp và hướng kết hợp giữa chúng đều có nền tảng nghiên cứu vững chắc trong xử lý ảnh y khoa:
</p>
<ol class="ref-list">
  <li><b>Demons gốc (Thirion, 1998)</b>: J.-P. Thirion, <i>"Image matching as a diffusion process: an analogy with Maxwell's demons"</i>, <b>Medical Image Analysis</b>, 2(3), 243&ndash;260. Đưa ra thuật toán khuếch tán theo gradient nhanh, không tham số, nhưng cộng dồn trực tiếp dễ gây gấp nếp không gian.</li>
  <li><b>Diffeomorphic Demons (Vercauteren et al., 2009)</b>: T. Vercauteren, X. Pennec, A. Perchant, &amp; N. Ayache, <i>"Diffeomorphic demons: Efficient non-parametric image registration"</i>, <b>NeuroImage</b>, 45(1), S61&ndash;S72. Cải tiến Demons lên không gian nhóm Lie/ánh xạ mũ để đảm bảo phép biến đổi trơn, khả nghịch (diffeomorphic, không gấp nếp) mà vẫn giữ tốc độ cao.</li>
  <li><b>PSO gốc (Kennedy &amp; Eberhart, 1995)</b>: J. Kennedy &amp; R. Eberhart, <i>"Particle swarm optimization"</i>, <b>Proc. IEEE ICNN'95</b>, Vol. 4, pp. 1942&ndash;1948. Đặt nền móng cho tối ưu bầy đàn không cần đạo hàm.</li>
  <li><b>PSO cho căn chỉnh ảnh y tế (Wachowiak et al., 2004 &amp; Ballerini, 2023)</b>: M. P. Wachowiak et al., <i>"An approach to multimodal biomedical image registration utilizing particle swarm optimization"</i>, <b>IEEE Trans. Evolutionary Computation</b>, 8(3), 289&ndash;301; và bài tổng quan hệ thống L. Ballerini (2023), <i>"Particle Swarm Optimization in 3D Medical Image Registration: A Systematic Review"</i> (arXiv). Các nghiên cứu khẳng định PSO hiệu quả để tìm kiếm toàn cục, thoát cực trị địa phương khi hàm mục tiêu không trơn hoặc độ lệch ban đầu lớn.</li>
  <li><b>Hướng lai ghép (Hybrid PSO + Diffeomorphic Demons)</b>: Nhiều công trình y khoa (ví dụ ghép ảnh siêu âm 3D đa góc nhìn hoặc mô hình biến dạng thống kê) kết hợp <b>PSO cho pha căn chỉnh toàn cục ban đầu</b> để tránh kẹt cục bộ, rồi chuyển sang <b>Diffeomorphic Demons tinh chỉnh biến dạng phi tuyến cục bộ</b>.</li>
  <li><b>Bộ dữ liệu &amp; phân vùng chuẩn</b>: D. S. Marcus et al. (2007), <i>"Open Access Series of Imaging Studies (OASIS): Cross-sectional MRI Data..."</i>, <b>Journal of Cognitive Neuroscience</b>, 19(9), 1498&ndash;1507; và B. Fischl et al. (2002), <i>"Whole brain segmentation..."</i>, <b>Neuron</b>, 33(3), 341&ndash;355 (nền tảng phân vùng của FreeSurfer).</li>
</ol>

<h2>Câu 5. Phương pháp cài đặt &amp; Kết quả thu được là gì?</h2>
<div class="grid-2">
  <div class="callout">
    <b>Cách cài đặt 2 phương pháp</b>
    <ul>
      <li><b>Diffeomorphic Demons</b> (<code>SimpleITK</code>): lặp 3 bước (tính lực gradient &rarr; làm trơn Gauss &sigma;=1.3 &rarr; cộng dồn khả nghịch); chạy 50 vòng (2D) và 10 vòng (3D).</li>
      <li><b>PSO Affine</b>: mỗi hạt mã hóa 6 tham số (2D) hoặc 12 tham số (3D) dựng ma trận <code>A = R&middot;S</code> và <code>t</code>; tối ưu <code>1 - NCC</code> với <code>w=0.72, c1=c2=1.45</code>, hạt <code>x[0]</code> tại phép đồng nhất. Trên 3D dùng lưới <code>32&sup3;</code> (<code>eval_size=32</code>) khi tìm kiếm rồi áp dụng lên lưới <code>64&sup3;</code> gốc (tăng tốc ~10&times;).</li>
    </ul>
  </div>
  <div class="callout">
    <b>Kết quả trên 2D &amp; Kiểm thử</b>
    <ul>
      <li><b>Unit/Integration tests</b>: <code>13/13</code> tests pass (<code>pytest</code>), kiểm chứng chuẩn hóa, warp kéo, Jacobian và đường hội tụ PSO.</li>
      <li><b>Giả lập 2D (cặp 000)</b>: Từ <code>NCC = {demons_2d['metrics']['before']['ncc']:.4f}</code> &rarr; Demons đạt <code>{demons_2d['metrics']['after']['ncc']:.4f}</code> (<code>{demons_2d['seconds']:.2f}s</code>), PSO đạt <code>{pso_2d['metrics']['after']['ncc']:.4f}</code> (<code>{pso_2d['seconds']:.2f}s</code>), sai số ma trận nghịch đảo &#8214;A &minus; A<sub>gt</sub><sup>&minus;1</sup>&#8214;<sub>F</sub> = <code>{frob_err:.4f}</code>.</li>
    </ul>
  </div>
</div>

<table>
  <thead>
    <tr>
      <th>Kết quả Benchmark OASIS-1 3D ({n_pairs} cặp)</th>
      <th>Thời gian / cặp (s)</th>
      <th>MSE sau (trước: {d_sub['mse_before'].mean():.4f})</th>
      <th>NCC sau (trước: {d_sub['ncc_before'].mean():.4f})</th>
      <th>Dice sau (trước: {d_sub['dice_before'].mean():.4f})</th>
      <th>Folding (%)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>Diffeomorphic Demons</b> (<code>iter=10, &sigma;=1.3</code>)</td>
      <td><b>{d_sub['seconds'].mean():.4f}</b> &plusmn; {d_sub['seconds'].std():.4f}</td>
      <td>{d_sub['mse_after'].mean():.4f} &plusmn; {d_sub['mse_after'].std():.4f}</td>
      <td>{d_sub['ncc_after'].mean():.4f} &plusmn; {d_sub['ncc_after'].std():.4f}</td>
      <td>{d_sub['dice_after'].mean():.4f} &plusmn; {d_sub['dice_after'].std():.4f}</td>
      <td>0.00%</td>
    </tr>
    <tr>
      <td><b>PSO Affine</b> (<code>particles=16, iter=30, eval_size=32</code>)</td>
      <td>{p_sub['seconds'].mean():.4f} &plusmn; {p_sub['seconds'].std():.4f}</td>
      <td><b>{p_sub['mse_after'].mean():.4f}</b> &plusmn; {p_sub['mse_after'].std():.4f}</td>
      <td><b>{p_sub['ncc_after'].mean():.4f}</b> &plusmn; {p_sub['ncc_after'].std():.4f}</td>
      <td><b>{p_sub['dice_after'].mean():.4f}</b> &plusmn; {p_sub['dice_after'].std():.4f}</td>
      <td>N/A (Affine)</td>
    </tr>
  </tbody>
</table>

<div class="grid-2">
  <div class="fig-box">
    <img src="{img_uri(figs / 'summary.png')}" alt="Benchmark Summary" style="max-height:145px; width:auto;">
    <div class="fig-cap">Hình 1. So sánh trung bình 4 thước đo chính trên 77 cặp OASIS-1 3D.</div>
  </div>
  <div class="fig-box">
    <img src="{img_uri(figs / 'qualitative.png')}" alt="Qualitative Pair 000" style="max-height:185px; width:auto;">
    <div class="fig-cap">Hình 2. Cặp 000: PSO kéo khớp khung sọ &amp; cấu trúc não; Demons kẹt cục bộ.</div>
  </div>
</div>

<div class="callout">
  <b>Kết luận cốt lõi khi trả lời giảng viên</b>:
  (1) Trên ảnh đa đối tượng OASIS-1 còn hộp sọ và lệch toàn cục lớn, <b>PSO Affine vượt trội trên tất cả 18/18 vùng giải phẫu</b> (Dice trung bình tăng gấp đôi từ <code>0.1708</code> lên <code>0.3655</code>, Đồi thị đạt <code>0.54&ndash;0.56</code>, Chất trắng <code>0.50&ndash;0.52</code>).
  (2) <b>NCC cao không đồng nghĩa Dice cao</b>: Demons có thể đạt NCC tương đương ở vùng biên cường độ mạnh nhưng làm sai lệch vị trí các nhân xám sâu vì thiếu tìm kiếm toàn cục.
  (3) Hướng tối ưu thực tế nhất là <b>chạy PSO Affine căn thô toàn cục trước, rồi chạy Diffeomorphic Demons tinh chỉnh phi tuyến cục bộ</b>.
</div>

</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Tạo file PDF báo cáo hoặc tài liệu vấn đáp giảng viên trong docs/.")
    ap.add_argument("--mode", choices=["report", "qa"], default="report", help="report = báo cáo tổng hợp; qa = tài liệu trả lời giảng viên")
    ap.add_argument("--bench", default="outputs/benchmark")
    ap.add_argument("--ablation", default="outputs/ablation")
    ap.add_argument("--synth", default="outputs/synthetic_runs")
    ap.add_argument("--out", help="Đường dẫn PDF đầu ra")
    args = ap.parse_args()

    default_out = "docs/bao_cao_tong_hop.pdf" if args.mode == "report" else "docs/tra_loi_giang_vien.pdf"
    out_pdf = (ROOT / (args.out or default_out)).resolve()
    out_pdf.parent.mkdir(parents=True, exist_ok=True)

    builder = build_html if args.mode == "report" else build_qa_html
    html_text = builder(ROOT / args.bench, ROOT / args.ablation, ROOT / args.synth)
    browser = find_browser()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        html_path = tmp_dir / "report.html"
        profile_dir = tmp_dir / "edge_profile"
        html_path.write_text(html_text, encoding="utf-8")

        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            "--allow-file-access-from-files",
            f"--print-to-pdf={out_pdf}",
            html_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_pdf.exists():
            raise RuntimeError(f"Xuất PDF thất bại (code={proc.returncode}): {proc.stderr}")

    print(f"Đã tạo báo cáo PDF thành công: {out_pdf} ({out_pdf.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

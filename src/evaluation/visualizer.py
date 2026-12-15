"""Trực quan hóa kết quả: overlay trước/sau, đường hội tụ PSO, ablation và biểu đồ benchmark."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.core.io import read_image
from src.core.metrics import OASIS_LABEL_NAMES, normalize

METHODS = ["demons", "pso"]
METHOD_LABELS = {"demons": "Diffeomorphic Demons", "pso": "PSO Affine"}


def mid_slice(vol: np.ndarray) -> np.ndarray:
    """Lấy lát cắt giữa theo trục 0 nếu là ảnh 3D, hoặc giữ nguyên nếu là ảnh 2D."""
    return vol if vol.ndim == 2 else vol[vol.shape[0] // 2]


def make_overlay(fixed: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Tạo ảnh RGB chồng lớp: kênh đỏ = fixed, kênh xanh lá = ảnh đối chiếu."""
    f = np.clip(normalize(fixed), 0.0, 1.0)
    o = np.clip(normalize(other), 0.0, 1.0)
    return np.clip(np.stack([f, o, 0.5 * (f + o)], axis=-1), 0.0, 1.0)


def save_pair_overlay(
    fixed: np.ndarray,
    moving: np.ndarray,
    registered: np.ndarray,
    out_path: str | Path,
    method_name: str = "registered",
) -> Path:
    """Lưu hình so sánh 4 khung: fixed, moving, registered, và overlay trước/sau."""
    f2 = mid_slice(normalize(fixed))
    m2 = mid_slice(normalize(moving))
    r2 = mid_slice(normalize(registered))

    fig, axs = plt.subplots(1, 5, figsize=(16, 3.3))
    panels = [
        (f2, "Fixed", "gray"),
        (m2, "Moving", "gray"),
        (make_overlay(f2, m2), "Overlay: Trước", None),
        (r2, f"Registered ({method_name})", "gray"),
        (make_overlay(f2, r2), "Overlay: Sau", None),
    ]
    for ax, (img, title, cmap) in zip(axs, panels):
        ax.imshow(img, cmap=cmap)
        ax.set_title(title, fontsize=10)
        ax.axis("off")

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def save_pso_convergence(history: list[float], out_path: str | Path) -> Path:
    """Vẽ đường hội tụ 1 - NCC tốt nhất của PSO qua từng vòng lặp."""
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(range(1, len(history) + 1), history, marker="o", markersize=3, linewidth=1.8)
    ax.set_xlabel("Vòng lặp PSO")
    ax.set_ylabel("Best Cost (1 - NCC)")
    ax.set_title("Đường hội tụ PSO Affine")
    ax.grid(True, linestyle="--", alpha=0.4)

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def generate_benchmark_figures(bench_dir: str | Path, data_dir: str | Path) -> list[Path]:
    """Sinh 4 hình báo cáo chuẩn từ benchmark_results.csv: summary, distributions, dice_heatmap, qualitative."""
    bench = Path(bench_dir)
    csv_path = bench / "tables" / "benchmark_results.csv"
    if not csv_path.exists():
        csv_path = bench / "benchmark_results.csv"
    df = pd.read_csv(csv_path)

    figs = bench / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    present_methods = [m for m in METHODS if m in df["method"].unique()]

    # 1. summary.png
    metric_specs = [
        ("seconds", "Thời gian / cặp (s)"),
        ("mse_after", "MSE sau (thấp tốt)"),
        ("ncc_after", "NCC sau (cao tốt)"),
        ("dice_after", "Dice sau (cao tốt)"),
    ]
    fig, axs = plt.subplots(1, 4, figsize=(16, 3.8))
    colors = ["#2b6cb0", "#dd6b20"]
    for ax, (col, title) in zip(axs, metric_specs):
        g = df.groupby("method")[col].agg(["mean", "std"]).reindex(present_methods)
        labels = [METHOD_LABELS.get(m, m) for m in g.index]
        ax.bar(labels, g["mean"], yerr=g["std"].fillna(0.0), capsize=4, color=colors[: len(g)])
        ax.set_title(title, fontsize=10)
        ax.tick_params(axis="x", rotation=15)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    p_sum = figs / "summary.png"
    fig.savefig(p_sum, dpi=150)
    plt.close(fig)
    created.append(p_sum)

    # 2. distributions.png
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.0))
    for ax, (col, title) in zip(axs, [("ncc_after", "Phân bố NCC sau căn chỉnh"), ("dice_after", "Phân bố Dice trung bình")]):
        data_series = [df[df["method"] == m][col].dropna().values for m in present_methods]
        ax.boxplot(data_series, tick_labels=[METHOD_LABELS.get(m, m) for m in present_methods])
        ax.set_title(title, fontsize=10)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
    fig.tight_layout()
    p_dist = figs / "distributions.png"
    fig.savefig(p_dist, dpi=150)
    plt.close(fig)
    created.append(p_dist)

    # 3. dice_heatmap.png
    dice_cols = [c for c in df.columns if c.startswith("dice_") and c[5:].isdigit()]
    if dice_cols:
        heat = df.groupby("method")[dice_cols].mean().reindex(present_methods)
        fig, ax = plt.subplots(figsize=(14, 3.4))
        im = ax.imshow(heat.values, vmin=0.0, vmax=1.0, aspect="auto", cmap="viridis")
        x_labels = [f"{c[5:]}\n({OASIS_LABEL_NAMES.get(int(c[5:]), '')})" for c in dice_cols]
        ax.set_xticks(range(len(dice_cols)))
        ax.set_xticklabels(x_labels, rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(present_methods)))
        ax.set_yticklabels([METHOD_LABELS.get(m, m) for m in present_methods])
        for r_idx in range(heat.shape[0]):
            for c_idx in range(heat.shape[1]):
                val = heat.values[r_idx, c_idx]
                if not np.isnan(val):
                    ax.text(c_idx, r_idx, f"{val:.2f}", ha="center", va="center", color="white" if val < 0.6 else "black", fontsize=7)
        ax.set_title("Chỉ số Dice trung bình theo từng vùng giải phẫu FreeSurfer")
        fig.colorbar(im, ax=ax, shrink=0.85)
        fig.tight_layout()
        p_heat = figs / "dice_heatmap.png"
        fig.savefig(p_heat, dpi=150)
        plt.close(fig)
        created.append(p_heat)

    # 4. qualitative.png (cặp đầu tiên trong benchmark)
    pair_id = int(df["pair"].iloc[0])
    data_root = Path(data_dir)
    fixed = mid_slice(normalize(read_image(data_root / f"fixed_{pair_id:03d}.nii.gz")))
    moving = mid_slice(normalize(read_image(data_root / f"moving_{pair_id:03d}.nii.gz")))

    n_cols = 1 + len(present_methods)
    fig, axs = plt.subplots(2, n_cols, figsize=(4.2 * n_cols, 7.2))
    axs[0, 0].imshow(fixed, cmap="gray")
    axs[0, 0].set_title(f"Fixed (pair {pair_id:03d})")
    axs[1, 0].imshow(make_overlay(fixed, moving))
    axs[1, 0].set_title("Overlay: Trước căn chỉnh")

    runs_root = bench / "runs" if (bench / "runs").exists() else bench / "test_runs"
    for j, m in enumerate(present_methods, start=1):
        reg_path = runs_root / m / f"pair_{pair_id:03d}" / "registered.nii.gz"
        reg = mid_slice(normalize(read_image(reg_path)))
        axs[0, j].imshow(reg, cmap="gray")
        axs[0, j].set_title(METHOD_LABELS.get(m, m))
        axs[1, j].imshow(make_overlay(fixed, reg))
        axs[1, j].set_title(f"Overlay: {METHOD_LABELS.get(m, m)}")

    for ax in axs.ravel():
        ax.axis("off")
    fig.tight_layout()
    p_qual = figs / "qualitative.png"
    fig.savefig(p_qual, dpi=150)
    plt.close(fig)
    created.append(p_qual)

    return created


def generate_ablation_figures(ablation_dir: str | Path, figures_dir: str | Path) -> list[Path]:
    """Vẽ biểu đồ khảo sát siêu tham số từ demons_grid.csv và pso_grid.csv."""
    ab_dir = Path(ablation_dir)
    out_dir = Path(figures_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    demons_csv = ab_dir / "demons_grid.csv"
    pso_csv = ab_dir / "pso_grid.csv"
    if not demons_csv.exists() and not pso_csv.exists():
        return created

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2))

    if demons_csv.exists():
        ddf = pd.read_csv(demons_csv)
        for sigma_val, grp in ddf.groupby("sigma"):
            grp = grp.sort_values("iterations")
            axs[0].plot(grp["iterations"], grp["ncc_after"], marker="o", label=f"sigma={sigma_val}")
        axs[0].set_xlabel("Số vòng lặp (iterations)")
        axs[0].set_ylabel("NCC sau căn chỉnh")
        axs[0].set_title("Ablation Diffeomorphic Demons (2D)")
        axs[0].legend()
        axs[0].grid(True, linestyle="--", alpha=0.4)

    if pso_csv.exists():
        pdf = pd.read_csv(pso_csv).sort_values("particles")
        ax2 = axs[1].twinx()
        l1 = axs[1].plot(pdf["particles"], pdf["ncc_after"], marker="o", color="#2b6cb0", label="NCC sau")
        l2 = ax2.plot(pdf["particles"], pdf["seconds"], marker="s", linestyle="--", color="#dd6b20", label="Thời gian (s)")
        axs[1].set_xlabel("Số hạt (particles)")
        axs[1].set_ylabel("NCC sau căn chỉnh", color="#2b6cb0")
        ax2.set_ylabel("Thời gian chạy (s)", color="#dd6b20")
        axs[1].set_title("Ablation PSO Affine: Đánh đổi Chất lượng vs Tốc độ")
        lines = l1 + l2
        axs[1].legend(lines, [line.get_label() for line in lines], loc="center right")
        axs[1].grid(True, linestyle="--", alpha=0.4)

    fig.tight_layout()
    p_ab = out_dir / "ablation_plots.png"
    fig.savefig(p_ab, dpi=150)
    plt.close(fig)
    created.append(p_ab)
    return created


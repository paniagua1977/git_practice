"""
EDA Report Generator
Loads a CSV or Excel file, performs exploratory data analysis,
creates visualizations, and exports everything to a PDF.
"""

import os
import sys
import warnings
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_pdf import PdfPages
import seaborn as sns

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", palette="muted")

# ── helpers ──────────────────────────────────────────────────────────────────

def pick_file() -> str:
    root = tk.Tk()
    root.withdraw()
    path = filedialog.askopenfilename(
        title="Select a CSV or Excel file",
        filetypes=[
            ("CSV files", "*.csv"),
            ("Excel files", "*.xlsx *.xls"),
            ("All files", "*.*"),
        ],
    )
    root.destroy()
    if not path:
        print("No file selected. Exiting.")
        sys.exit(0)
    return path


def pick_output_path() -> str:
    root = tk.Tk()
    root.withdraw()

    name = simpledialog.askstring(
        "PDF name",
        "Enter a name for the PDF report (without .pdf):",
        initialvalue="eda_report",
        parent=root,
    )
    if not name:
        name = "eda_report"
    name = name.strip().replace(" ", "_")
    if not name.endswith(".pdf"):
        name += ".pdf"

    folder = filedialog.askdirectory(title="Choose folder to save the PDF")
    root.destroy()
    if not folder:
        folder = os.getcwd()

    return os.path.join(folder, name)


def load_data(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        # Try CSV as fallback
        df = pd.read_csv(path)
    return df


# ── page builders ─────────────────────────────────────────────────────────────

def _fig_title(title: str, subtitle: str = "") -> plt.Figure:
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor("#F5F5F5")
    fig.text(0.5, 0.55, title, ha="center", va="center",
             fontsize=28, fontweight="bold", color="#2C3E50")
    if subtitle:
        fig.text(0.5, 0.45, subtitle, ha="center", va="center",
                 fontsize=14, color="#7F8C8D")
    return fig


def page_overview(df: pd.DataFrame, source_name: str) -> plt.Figure:
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
    date_cols = df.select_dtypes(include=["datetime"]).columns.tolist()

    lines = [
        f"Source file : {source_name}",
        f"Rows        : {df.shape[0]:,}",
        f"Columns     : {df.shape[1]:,}",
        f"Numeric cols: {len(num_cols)}",
        f"Categoric cols: {len(cat_cols)}",
        f"Datetime cols : {len(date_cols)}",
        f"Total missing : {df.isnull().sum().sum():,}  "
        f"({df.isnull().sum().sum() / df.size * 100:.1f}% of all cells)",
        f"Duplicate rows: {df.duplicated().sum():,}",
    ]

    fig, ax = plt.subplots(figsize=(11, 8.5))
    fig.patch.set_facecolor("#F5F5F5")
    ax.set_facecolor("#F5F5F5")
    ax.axis("off")
    ax.set_title("Dataset Overview", fontsize=18, fontweight="bold",
                 color="#2C3E50", pad=20)
    for i, line in enumerate(lines):
        ax.text(0.05, 0.85 - i * 0.09, line, transform=ax.transAxes,
                fontsize=12, color="#2C3E50", family="monospace")
    return fig


def page_dtypes_missing(df: pd.DataFrame) -> list[plt.Figure]:
    figs = []

    # --- dtype table ---
    col_data = []
    for col in df.columns:
        missing = df[col].isnull().sum()
        pct = missing / len(df) * 100
        col_data.append([col, str(df[col].dtype), f"{missing:,}", f"{pct:.1f}%"])

    chunk = 30  # rows per page
    for start in range(0, len(col_data), chunk):
        block = col_data[start: start + chunk]
        fig, ax = plt.subplots(figsize=(11, 8.5))
        fig.patch.set_facecolor("#F5F5F5")
        ax.axis("off")
        title = "Column Types & Missing Values"
        if start:
            title += f" (cont.)"
        ax.set_title(title, fontsize=16, fontweight="bold", color="#2C3E50", pad=14)
        tbl = ax.table(
            cellText=block,
            colLabels=["Column", "dtype", "Missing", "Missing %"],
            loc="center",
            cellLoc="left",
        )
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(9)
        tbl.scale(1, 1.4)
        # style header
        for j in range(4):
            tbl[0, j].set_facecolor("#2C3E50")
            tbl[0, j].set_text_props(color="white", fontweight="bold")
        figs.append(fig)

    # --- missing-value heatmap (only if there are any) ---
    if df.isnull().any().any():
        cols_with_missing = df.columns[df.isnull().any()].tolist()
        sample = df[cols_with_missing].head(100)
        fig, ax = plt.subplots(figsize=(11, max(4, len(cols_with_missing) * 0.4 + 2)))
        fig.patch.set_facecolor("#F5F5F5")
        sns.heatmap(sample.isnull(), cbar=False, ax=ax,
                    cmap=["#ECF0F1", "#E74C3C"], yticklabels=False)
        ax.set_title("Missing Value Pattern (first 100 rows, affected columns only)",
                     fontsize=13, fontweight="bold", color="#2C3E50")
        plt.tight_layout()
        figs.append(fig)

    return figs


def page_descriptive_stats(df: pd.DataFrame) -> list[plt.Figure]:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return []

    desc = num_df.describe().T.reset_index()
    desc.columns = ["Column"] + list(desc.columns[1:])
    desc = desc.round(3)

    chunk = 20
    figs = []
    rows = [desc.iloc[i].tolist() for i in range(len(desc))]
    headers = desc.columns.tolist()

    for start in range(0, len(rows), chunk):
        block = rows[start: start + chunk]
        fig, ax = plt.subplots(figsize=(11, 8.5))
        fig.patch.set_facecolor("#F5F5F5")
        ax.axis("off")
        title = "Descriptive Statistics (Numeric Columns)"
        if start:
            title += " (cont.)"
        ax.set_title(title, fontsize=16, fontweight="bold", color="#2C3E50", pad=14)
        tbl = ax.table(
            cellText=block,
            colLabels=headers,
            loc="center",
            cellLoc="center",
        )
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(8)
        tbl.scale(1, 1.4)
        for j in range(len(headers)):
            tbl[0, j].set_facecolor("#2C3E50")
            tbl[0, j].set_text_props(color="white", fontweight="bold")
        figs.append(fig)

    return figs


def page_histograms(df: pd.DataFrame) -> list[plt.Figure]:
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num_cols:
        return []

    figs = []
    cols_per_page = 6
    for start in range(0, len(num_cols), cols_per_page):
        batch = num_cols[start: start + cols_per_page]
        ncols = 2
        nrows = (len(batch) + 1) // 2
        fig, axes = plt.subplots(nrows, ncols, figsize=(11, 3 * nrows + 1))
        fig.patch.set_facecolor("#F5F5F5")
        axes = np.array(axes).flatten()

        for idx, col in enumerate(batch):
            ax = axes[idx]
            data = df[col].dropna()
            ax.hist(data, bins=30, color="#3498DB", edgecolor="white", alpha=0.85)
            ax.set_title(col, fontsize=10, fontweight="bold", color="#2C3E50")
            ax.set_xlabel("")
            ax.set_ylabel("Count", fontsize=8)
            ax.tick_params(labelsize=7)
            # add mean / median lines
            if len(data):
                ax.axvline(data.mean(), color="#E74C3C", lw=1.4,
                           linestyle="--", label=f"mean={data.mean():.2f}")
                ax.axvline(data.median(), color="#2ECC71", lw=1.4,
                           linestyle=":", label=f"median={data.median():.2f}")
                ax.legend(fontsize=6)

        for j in range(len(batch), len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Distributions of Numeric Columns", fontsize=14,
                     fontweight="bold", color="#2C3E50", y=1.01)
        plt.tight_layout()
        figs.append(fig)

    return figs


def page_boxplots(df: pd.DataFrame) -> list[plt.Figure]:
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not num_cols:
        return []

    figs = []
    cols_per_page = 6
    for start in range(0, len(num_cols), cols_per_page):
        batch = num_cols[start: start + cols_per_page]
        ncols = 2
        nrows = (len(batch) + 1) // 2
        fig, axes = plt.subplots(nrows, ncols, figsize=(11, 3 * nrows + 1))
        fig.patch.set_facecolor("#F5F5F5")
        axes = np.array(axes).flatten()

        for idx, col in enumerate(batch):
            ax = axes[idx]
            data = df[col].dropna()
            ax.boxplot(data, vert=True, patch_artist=True,
                       boxprops=dict(facecolor="#3498DB", color="#2C3E50"),
                       medianprops=dict(color="#E74C3C", linewidth=2),
                       whiskerprops=dict(color="#2C3E50"),
                       capprops=dict(color="#2C3E50"),
                       flierprops=dict(marker="o", markerfacecolor="#E74C3C",
                                       markersize=3, alpha=0.4))
            ax.set_title(col, fontsize=10, fontweight="bold", color="#2C3E50")
            ax.tick_params(labelsize=7)

        for j in range(len(batch), len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Box Plots – Numeric Columns", fontsize=14,
                     fontweight="bold", color="#2C3E50", y=1.01)
        plt.tight_layout()
        figs.append(fig)

    return figs


def page_correlation(df: pd.DataFrame) -> list[plt.Figure]:
    num_df = df.select_dtypes(include=[np.number]).dropna(axis=1, how="all")
    if num_df.shape[1] < 2:
        return []

    corr = num_df.corr()
    size = max(7, min(11, corr.shape[0] * 0.8))
    fig, ax = plt.subplots(figsize=(size, size * 0.8))
    fig.patch.set_facecolor("#F5F5F5")
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr, mask=mask, annot=True, fmt=".2f", cmap="coolwarm",
        center=0, linewidths=0.5, ax=ax,
        annot_kws={"size": max(6, 10 - corr.shape[0] // 4)},
    )
    ax.set_title("Correlation Matrix", fontsize=14, fontweight="bold",
                 color="#2C3E50", pad=14)
    plt.tight_layout()
    return [fig]


def page_categorical(df: pd.DataFrame) -> list[plt.Figure]:
    cat_cols = df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
    if not cat_cols:
        return []

    figs = []
    cols_per_page = 4
    for start in range(0, len(cat_cols), cols_per_page):
        batch = cat_cols[start: start + cols_per_page]
        ncols = 2
        nrows = (len(batch) + 1) // 2
        fig, axes = plt.subplots(nrows, ncols, figsize=(11, 4 * nrows + 1))
        fig.patch.set_facecolor("#F5F5F5")
        axes = np.array(axes).flatten()

        for idx, col in enumerate(batch):
            ax = axes[idx]
            vc = df[col].value_counts().head(15)
            colors = sns.color_palette("muted", len(vc))
            ax.barh(vc.index.astype(str)[::-1], vc.values[::-1], color=colors)
            ax.set_title(col, fontsize=10, fontweight="bold", color="#2C3E50")
            ax.set_xlabel("Count", fontsize=8)
            ax.tick_params(labelsize=7)

        for j in range(len(batch), len(axes)):
            axes[j].set_visible(False)

        fig.suptitle("Top Categories (Categorical Columns)", fontsize=14,
                     fontweight="bold", color="#2C3E50", y=1.01)
        plt.tight_layout()
        figs.append(fig)

    return figs


def page_skew_kurt(df: pd.DataFrame) -> list[plt.Figure]:
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return []

    sk = num_df.skew().reset_index()
    sk.columns = ["Column", "Skewness"]
    ku = num_df.kurt().reset_index()
    ku.columns = ["Column", "Kurtosis"]
    merged = sk.merge(ku, on="Column").round(4)

    fig, axes = plt.subplots(1, 2, figsize=(11, max(4, len(merged) * 0.35 + 2)))
    fig.patch.set_facecolor("#F5F5F5")

    for ax, metric in zip(axes, ["Skewness", "Kurtosis"]):
        data = merged.sort_values(metric)
        colors = ["#E74C3C" if v > 1 or v < -1 else "#3498DB"
                  for v in data[metric]]
        ax.barh(data["Column"], data[metric], color=colors)
        ax.axvline(0, color="#2C3E50", lw=1)
        ax.set_title(metric, fontsize=12, fontweight="bold", color="#2C3E50")
        ax.tick_params(labelsize=8)

    fig.suptitle("Skewness & Kurtosis  (red = |value| > 1)",
                 fontsize=13, fontweight="bold", color="#2C3E50")
    plt.tight_layout()
    return [fig]


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    print("EDA Report Generator")
    print("=" * 40)
    print("Step 1: Select your data file...")
    file_path = pick_file()
    print(f"  Loaded: {file_path}")

    print("Step 2: Name the PDF and choose save location...")
    out_path = pick_output_path()
    print(f"  Will save to: {out_path}")

    print("Step 3: Loading data...")
    df = load_data(file_path)
    print(f"  Shape: {df.shape[0]:,} rows × {df.shape[1]:,} columns")

    print("Step 4: Building report pages...")
    source_name = os.path.basename(file_path)

    all_figs: list[plt.Figure] = []
    all_figs.append(_fig_title("Exploratory Data Analysis Report", source_name))
    all_figs.append(page_overview(df, source_name))
    all_figs.extend(page_dtypes_missing(df))
    all_figs.extend(page_descriptive_stats(df))
    all_figs.extend(page_skew_kurt(df))
    all_figs.extend(page_histograms(df))
    all_figs.extend(page_boxplots(df))
    all_figs.extend(page_correlation(df))
    all_figs.extend(page_categorical(df))

    print(f"  Generated {len(all_figs)} pages.")

    print("Step 5: Writing PDF...")
    os.makedirs(os.path.dirname(out_path) if os.path.dirname(out_path) else ".", exist_ok=True)
    with PdfPages(out_path) as pdf:
        for fig in all_figs:
            pdf.savefig(fig, bbox_inches="tight", facecolor=fig.get_facecolor())
            plt.close(fig)

        # PDF metadata
        d = pdf.infodict()
        d["Title"] = "EDA Report"
        d["Subject"] = source_name
        d["Creator"] = "eda_report.py"

    print(f"\nDone! Report saved to:\n  {out_path}")

    # Show a confirmation dialog
    root = tk.Tk()
    root.withdraw()
    messagebox.showinfo("Report Ready", f"PDF saved to:\n{out_path}")
    root.destroy()


if __name__ == "__main__":
    main()

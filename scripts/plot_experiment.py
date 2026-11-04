#!/usr/bin/env python3

import sys
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats as sp_stats
from pathlib import Path


# Helper functions for data

def saturation_pressure(T):
    return 6.1078 * np.exp(17.27 * T / (T + 237.3))


def theoretical_rh(T, T_ref, RH_ref):
    e_actual = (RH_ref / 100.0) * saturation_pressure(T_ref)
    return np.clip((e_actual / saturation_pressure(T)) * 100.0, 0.0, 100.0)


# Style Params

COLOURS = {
    "temp":    "#e53935",
    "hum":     "#1e88e5",
    "theory":  "#43a047",
    "resid":   "#8e24aa",
    "reg":     "#f4511e",
    "run2":    "#00897b",
    "run3":    "#f57c00",
    "corrected": "#6d4c41",
}

plt.rcParams.update({
    "font.family":    "sans-serif",
    "font.size":      11,
    "figure.dpi":     150,
    "axes.grid":      True,
    "grid.alpha":     0.3,
    "grid.linestyle": "--",
})

RUN_COLOURS = [COLOURS["hum"], COLOURS["run2"], COLOURS["run3"]]


def _clean_spines(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# Data functions

def load_and_clean(csv_path, start_min=None, end_min=None):
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip().str.lower()
    df = df[df["temperature_c"] != "ERR"].copy()
    df["temperature_c"] = pd.to_numeric(df["temperature_c"], errors="coerce")
    df["humidity_pct"]  = pd.to_numeric(df["humidity_pct"],  errors="coerce")
    df["time_s"]        = pd.to_numeric(df["time_s"],        errors="coerce")
    df = df.dropna().reset_index(drop=True)
    df["time_min"] = df["time_s"] / 60.0

    if start_min is not None:
        df = df[df["time_min"] >= start_min].copy()
    if end_min is not None:
        df = df[df["time_min"] <= end_min].copy()

    if not df.empty:
        df["time_min"] = df["time_min"] - df["time_min"].iloc[0]

    return df.reset_index(drop=True)


def detect_disturbances(df, threshold=1.5):
    deltas = df["temperature_c"].diff().abs()
    hits   = df[deltas > threshold]
    return [(row["time_min"], deltas[idx]) for idx, row in hits.iterrows()]


def reference_conditions(df):
    ref = df.head(5)
    return float(ref["temperature_c"].median()), float(ref["humidity_pct"].median())


# Artifact correction

def correct_artifact_steps(df, step_threshold=1.5):
    T  = df["temperature_c"].values.astype(float)
    RH = df["humidity_pct"].values.astype(float)

    corrected_T  = T.copy()
    corrected_RH = RH.copy()
    cum_T, cum_RH = 0.0, 0.0
    corrections = []

    for i in range(len(T) - 1):
        step_T  = T[i + 1]  - T[i]
        step_RH = RH[i + 1] - RH[i]

        if abs(step_T) > step_threshold:
            cum_T  -= step_T
            cum_RH -= step_RH
            corrections.append({
                "time_min":         float(df["time_min"].iloc[i + 1]),
                "step_T":           float(step_T),
                "step_RH":          float(step_RH),
                "cumulative_offset_T":  float(cum_T),
                "cumulative_offset_RH": float(cum_RH),
            })

        corrected_T[i + 1]  = T[i + 1]  + cum_T
        corrected_RH[i + 1] = RH[i + 1] + cum_RH

    df_corr = df.copy()
    df_corr["temperature_c"] = corrected_T
    df_corr["humidity_pct"]  = corrected_RH

    return df_corr, corrections


def print_correction_log(corrections, label=""):
    if not corrections:
        print("  No artifact steps detected.")
        return
    tag = f" ({label})" if label else ""
    print(f"  Artifact corrections applied{tag}:")
    for c in corrections:
        print(f"    t={c['time_min']:.2f} min  "
              f"step_T={c['step_T']:+.1f}°C  step_RH={c['step_RH']:+.1f}%  "
              f"→ cumulative offset T={c['cumulative_offset_T']:+.2f}°C  "
              f"RH={c['cumulative_offset_RH']:+.2f}%")


# Statistical analysis

def compute_stats(df, T_ref, RH_ref):
    T  = df["temperature_c"].values.astype(float)
    RH = df["humidity_pct"].values.astype(float)
    n  = len(T)

    slope, intercept, r_value, p_value, slope_se = sp_stats.linregress(T, RH)
    intercept_se = slope_se * np.sqrt(np.mean(T ** 2))

    pearson_r, pearson_p = sp_stats.pearsonr(T, RH)

    T_mid = (T.min() + T.max()) / 2.0
    dT = 0.01
    theory_slope = (theoretical_rh(T_mid + dT, T_ref, RH_ref)
                  - theoretical_rh(T_mid - dT, T_ref, RH_ref)) / (2 * dT)

    RH_theory  = theoretical_rh(T, T_ref, RH_ref)
    residuals  = RH - RH_theory
    ss_res     = np.sum(residuals ** 2)
    ss_tot     = np.sum((RH - RH.mean()) ** 2)
    r_sq_theory = 1.0 - ss_res / ss_tot
    rmse        = np.sqrt(np.mean(residuals ** 2))

    t_stat, t_p = sp_stats.ttest_1samp(residuals, 0.0)

    ba_means     = (RH + RH_theory) / 2.0
    ba_diffs     = residuals
    ba_mean      = float(np.mean(ba_diffs))
    ba_sd        = float(np.std(ba_diffs, ddof=1))
    ba_loa_upper = ba_mean + 1.96 * ba_sd
    ba_loa_lower = ba_mean - 1.96 * ba_sd

    return {
        "n": n,
        "slope": float(slope), "slope_se": float(slope_se),
        "intercept": float(intercept), "intercept_se": float(intercept_se),
        "r_sq_linear": float(r_value ** 2),
        "pearson_r": float(pearson_r), "pearson_p": float(pearson_p),
        "theory_slope": float(theory_slope),
        "r_sq_theory": float(r_sq_theory), "rmse": float(rmse),
        "mean_residual": float(np.mean(residuals)),
        "std_residual":  float(np.std(residuals, ddof=1)),
        "t_stat": float(t_stat), "t_p": float(t_p),
        "ba_mean": ba_mean, "ba_sd": ba_sd,
        "ba_loa_upper": ba_loa_upper, "ba_loa_lower": ba_loa_lower,
        "ba_means": ba_means,
        "T": T, "RH": RH, "RH_theory": RH_theory, "residuals": residuals,
    }


def _fmt_p(p):
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


def print_stats(s, label=""):
    title = f"Statistical Analysis{' — ' + label if label else ''}"
    print(f"\n{'=' * (len(title) + 4)}")
    print(f"  {title}")
    print(f"{'=' * (len(title) + 4)}")
    print(f"  Readings analysed       : {s['n']}")
    print()
    print("  Linear Regression (measured RH vs Temperature):")
    print(f"    Slope                 : {s['slope']:+.3f} ± {s['slope_se']:.3f} %/°C")
    print(f"    Intercept             : {s['intercept']:+.2f} ± {s['intercept_se']:.2f} %")
    print(f"    R² (regression)       : {s['r_sq_linear']:.4f}")
    print(f"    Pearson r             : {s['pearson_r']:.4f}  (p {_fmt_p(s['pearson_p'])})")
    print()
    print("  Comparison with Psychrometric Theory:")
    print(f"    Theoretical slope     : {s['theory_slope']:+.3f} %/°C")
    print(f"    Slope difference      : {s['slope'] - s['theory_slope']:+.3f} %/°C")
    print(f"    R² (vs theory)        : {s['r_sq_theory']:.4f}")
    print(f"    RMSE                  : {s['rmse']:.2f} %")
    print(f"    Mean residual         : {s['mean_residual']:+.2f} %")
    print(f"    Residual std dev      : {s['std_residual']:.2f} %")
    print(f"    One-sample t-test     : t = {s['t_stat']:.3f},  p {_fmt_p(s['t_p'])}")
    print(f"    (H₀: mean residual = 0 — DHT11 agrees with theory on average)")
    print()
    print("  Bland-Altman (DHT11 vs psychrometric theory):")
    print(f"    Mean difference       : {s['ba_mean']:+.2f} %")
    print(f"    SD of differences     : {s['ba_sd']:.2f} %")
    print(f"    95% LoA               : {s['ba_loa_lower']:+.2f} % to {s['ba_loa_upper']:+.2f} %")
    print()

# Plots helper functions

def plot_temperature(ax, df, label="Measured"):
    ax.plot(df["time_min"], df["temperature_c"],
            color=COLOURS["temp"], linewidth=1.5, label=label)
    ax.set_xlabel("Time (min)"); ax.set_ylabel("Temperature (°C)")
    ax.set_title("Temperature Over Time"); ax.legend(framealpha=0.8)
    _clean_spines(ax)


def plot_humidity(ax, df, label="Measured"):
    ax.plot(df["time_min"], df["humidity_pct"],
            color=COLOURS["hum"], linewidth=1.5, label=label)
    ax.set_xlabel("Time (min)"); ax.set_ylabel("Relative Humidity (%)")
    ax.set_title("Relative Humidity Over Time"); ax.legend(framealpha=0.8)
    _clean_spines(ax)


def plot_dual_axis(ax, df):
    ax2 = ax.twinx()
    l1, = ax.plot(df["time_min"], df["temperature_c"],
                  color=COLOURS["temp"], linewidth=1.5, label="Temperature (°C)")
    l2, = ax2.plot(df["time_min"], df["humidity_pct"],
                   color=COLOURS["hum"], linewidth=1.5,
                   linestyle="--", label="Humidity (%)")
    ax.set_xlabel("Time (min)")
    ax.set_ylabel("Temperature (°C)", color=COLOURS["temp"])
    ax2.set_ylabel("Relative Humidity (%)", color=COLOURS["hum"])
    ax.tick_params(axis="y", colors=COLOURS["temp"])
    ax2.tick_params(axis="y", colors=COLOURS["hum"])
    ax.set_title("Temperature & Relative Humidity Over Time")
    ax.spines["top"].set_visible(False); ax2.spines["top"].set_visible(False)
    ax.legend(handles=[l1, l2], loc="upper left", framealpha=0.8)


def plot_regression(ax, df, stats, T_ref, RH_ref, title_suffix=""):
    T_range   = np.linspace(stats["T"].min() - 0.5, stats["T"].max() + 0.5, 300)
    RH_theory = theoretical_rh(T_range, T_ref, RH_ref)
    RH_fit    = stats["slope"] * T_range + stats["intercept"]

    ax.scatter(stats["T"], stats["RH"],
               color=COLOURS["hum"], s=14, alpha=0.55, zorder=3, label="Measured")
    ax.plot(T_range, RH_theory, color=COLOURS["theory"],
            linewidth=2.0, zorder=2, label="Theoretical (psychrometric)")
    ax.plot(T_range, RH_fit, color=COLOURS["reg"],
            linewidth=1.5, linestyle="--", zorder=2,
            label=f"Linear fit  (slope {stats['slope']:+.2f} %/°C,  R²={stats['r_sq_linear']:.3f})")
    ax.set_xlabel("Temperature (°C)"); ax.set_ylabel("Relative Humidity (%)")
    ax.set_title(f"RH vs Temperature: Measured, Theoretical & Regression{title_suffix}")
    ax.legend(framealpha=0.8, fontsize=9); _clean_spines(ax)


def plot_residuals(ax, stats, title_suffix=""):
    ax.axhline(0, color="black", linewidth=1.0, linestyle="--", zorder=1)
    ax.scatter(stats["T"], stats["residuals"],
               color=COLOURS["resid"], s=14, alpha=0.55, zorder=2)
    ax.set_xlabel("Temperature (°C)")
    ax.set_ylabel("Residual RH (measured − theoretical) [%]")
    ax.set_title(f"Residuals: Deviation from Theoretical Prediction{title_suffix}")
    ax.text(0.03, 0.96,
            f"Mean:    {stats['mean_residual']:+.2f} %\n"
            f"Std dev: {stats['std_residual']:.2f} %\n"
            f"t-test:  p {_fmt_p(stats['t_p'])}",
            transform=ax.transAxes, verticalalignment="top", fontsize=9,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#cccccc", alpha=0.9))
    _clean_spines(ax)


def plot_bland_altman(ax, stats, title_suffix=""):
    ax.scatter(stats["ba_means"], stats["residuals"],
               color=COLOURS["hum"], s=14, alpha=0.55, zorder=3)
    ax.axhline(stats["ba_mean"], color=COLOURS["temp"], linewidth=1.5,
               label=f"Mean diff:  {stats['ba_mean']:+.2f}%")
    ax.axhline(stats["ba_loa_upper"], color=COLOURS["resid"],
               linewidth=1.2, linestyle="--",
               label=f"95% LoA: {stats['ba_loa_lower']:+.2f}% to {stats['ba_loa_upper']:+.2f}%")
    ax.axhline(stats["ba_loa_lower"], color=COLOURS["resid"],
               linewidth=1.2, linestyle="--")
    ax.axhline(0, color="black", linewidth=0.8, linestyle=":", alpha=0.5)
    ax.axhspan(stats["ba_loa_lower"], stats["ba_loa_upper"],
               alpha=0.05, color=COLOURS["resid"])
    ax.set_xlabel("Mean of Measured & Theoretical RH (%)")
    ax.set_ylabel("Measured − Theoretical RH (%)")
    ax.set_title(f"Bland-Altman: DHT11 Agreement with Psychrometric Theory{title_suffix}")
    ax.legend(framealpha=0.8, fontsize=9); _clean_spines(ax)

def plot_correction_comparison(out, df_orig, df_corr, stats_orig, stats_corr,
                               T_ref_orig, RH_ref_orig, T_ref_corr, RH_ref_corr):
    """
    Four-panel figure comparing original (uncorrected) and artifact-corrected data:
      Top left  — time series before/after correction (temperature)
      Top right — time series before/after correction (humidity)
      Bottom left  — RH vs T scatter: original vs corrected vs theoretical
      Bottom right — residuals: original vs corrected
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Artifact Correction: Before vs After", fontsize=14)

    # Temperature time series
    ax = axes[0, 0]
    ax.plot(df_orig["time_min"], df_orig["temperature_c"],
            color=COLOURS["temp"], linewidth=1.2, alpha=0.5, label="Original")
    ax.plot(df_corr["time_min"], df_corr["temperature_c"],
            color=COLOURS["corrected"], linewidth=1.5, label="Corrected")
    ax.set_xlabel("Time (min)"); ax.set_ylabel("Temperature (°C)")
    ax.set_title("Temperature Over Time"); ax.legend(framealpha=0.8)
    _clean_spines(ax)

    # Humidity time series
    ax = axes[0, 1]
    ax.plot(df_orig["time_min"], df_orig["humidity_pct"],
            color=COLOURS["hum"], linewidth=1.2, alpha=0.5, label="Original")
    ax.plot(df_corr["time_min"], df_corr["humidity_pct"],
            color=COLOURS["corrected"], linewidth=1.5, label="Corrected")
    ax.set_xlabel("Time (min)"); ax.set_ylabel("Relative Humidity (%)")
    ax.set_title("Relative Humidity Over Time"); ax.legend(framealpha=0.8)
    _clean_spines(ax)

    # RH vs T — original, corrected, theoretical
    ax = axes[1, 0]
    T_all  = np.concatenate([stats_orig["T"], stats_corr["T"]])
    T_range = np.linspace(T_all.min() - 0.5, T_all.max() + 0.5, 300)

    # Draw two separate theory curves (ref conditions differ between original and corrected)
    ax.plot(T_range, theoretical_rh(T_range, T_ref_orig, RH_ref_orig),
            color=COLOURS["theory"], linewidth=2.0, label="Theoretical")
    ax.scatter(stats_orig["T"], stats_orig["RH"],
               color=COLOURS["hum"], s=12, alpha=0.4, label="Original (pre-dip only)")
    ax.scatter(stats_corr["T"], stats_corr["RH"],
               color=COLOURS["corrected"], s=12, alpha=0.6, label="Corrected (full run)")
    ax.set_xlabel("Temperature (°C)"); ax.set_ylabel("Relative Humidity (%)")
    ax.set_title("RH vs Temperature"); ax.legend(framealpha=0.8, fontsize=9)
    _clean_spines(ax)

    # Residuals — original vs corrected
    ax = axes[1, 1]
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--", zorder=1)
    ax.scatter(stats_orig["T"], stats_orig["residuals"],
               color=COLOURS["hum"], s=12, alpha=0.4, label="Original (pre-dip only)")
    ax.scatter(stats_corr["T"], stats_corr["residuals"],
               color=COLOURS["corrected"], s=12, alpha=0.6, label="Corrected (full run)")
    ax.axhline(stats_orig["mean_residual"], color=COLOURS["hum"],
               linewidth=1.2, linestyle="--", alpha=0.7)
    ax.axhline(stats_corr["mean_residual"], color=COLOURS["corrected"],
               linewidth=1.2, linestyle="--", alpha=0.7)
    ax.set_xlabel("Temperature (°C)")
    ax.set_ylabel("Residual RH (measured − theoretical) [%]")
    ax.set_title("Residuals: Original vs Corrected")
    ax.legend(framealpha=0.8, fontsize=9); _clean_spines(ax)

    fig.tight_layout()
    p = out / "09_artifact_correction_comparison.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    print(f"Saved {p.name}")


# Comparison helper functions

def compare_runs(runs):
    labels = [r[0] for r in runs]
    stats  = [r[1] for r in runs]

    print("\n" + "=" * 60)
    print("  Cross-Run Reproducibility Comparison")
    print("=" * 60)

    col_w = 12
    header = f"  {'Metric':<26}" + "".join(f"{l:>{col_w}}" for l in labels)
    print(header)
    print(f"  {'─' * (26 + col_w * len(labels))}")

    metrics = [
        ("n readings",           lambda s: str(s["n"])),
        ("Slope (%/°C)",         lambda s: f"{s['slope']:+.3f}"),
        ("Theory slope (%/°C)",  lambda s: f"{s['theory_slope']:+.3f}"),
        ("R² (regression)",      lambda s: f"{s['r_sq_linear']:.4f}"),
        ("R² (vs theory)",       lambda s: f"{s['r_sq_theory']:.4f}"),
        ("RMSE (%)",             lambda s: f"{s['rmse']:.2f}"),
        ("Mean residual (%)",    lambda s: f"{s['mean_residual']:+.2f}"),
        ("95% LoA lower (%)",   lambda s: f"{s['ba_loa_lower']:+.2f}"),
        ("95% LoA upper (%)",   lambda s: f"{s['ba_loa_upper']:+.2f}"),
    ]
    for name, fn in metrics:
        row = f"  {name:<26}" + "".join(f"{fn(s):>{col_w}}" for s in stats)
        print(row)

    print()
    print("  Pairwise two-sample t-tests on residuals:")
    print("  (H₀: same mean residual — runs are reproducible)")
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            t, p = sp_stats.ttest_ind(stats[i]["residuals"], stats[j]["residuals"])
            print(f"    {labels[i]} vs {labels[j]}: "
                  f"t = {t:.3f},  p {_fmt_p(p)}")
    print()


def plot_comparison_panel(runs, out):
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(14, 5))

    for (label, s), colour in zip(runs, RUN_COLOURS):
        ax_left.scatter(s["T"], s["residuals"],
                        color=colour, s=14, alpha=0.6, label=label)
        ax_left.axhline(s["mean_residual"], color=colour,
                        linewidth=1.5, linestyle="--", alpha=0.8)

    ax_left.axhline(0, color="black", linewidth=0.8, linestyle=":")
    ax_left.set_xlabel("Temperature (°C)")
    ax_left.set_ylabel("Residual RH (measured − theoretical) [%]")
    ax_left.set_title("Residuals: Cross-Run Comparison")
    ax_left.legend(framealpha=0.8)
    _clean_spines(ax_left)

    # Stats table
    labels = [r[0] for r in runs]
    stats  = [r[1] for r in runs]
    col_w  = 10

    rows = (
        [("Metric",) + tuple(labels)]
        + [("─" * 22,) + ("─" * col_w,) * len(labels)]
        + [(name, *[fn(s) for s in stats]) for name, fn in [
            ("n readings",           lambda s: str(s["n"])),
            ("Slope (%/°C)",         lambda s: f"{s['slope']:+.3f}"),
            ("Theory slope (%/°C)",  lambda s: f"{s['theory_slope']:+.3f}"),
            ("R² regression",        lambda s: f"{s['r_sq_linear']:.4f}"),
            ("R² vs theory",         lambda s: f"{s['r_sq_theory']:.4f}"),
            ("RMSE (%)",             lambda s: f"{s['rmse']:.2f}"),
            ("Mean residual (%)",    lambda s: f"{s['mean_residual']:+.2f}"),
            ("95% LoA lower (%)",    lambda s: f"{s['ba_loa_lower']:+.2f}"),
            ("95% LoA upper (%)",    lambda s: f"{s['ba_loa_upper']:+.2f}"),
        ]]
    )
    table_text = "\n".join(
        f"{r[0]:<24}" + "".join(f"{v:>{col_w}}" for v in r[1:])
        for r in rows
    )

    # Pairwise t-test lines
    t_lines = ["\n", "Pairwise t-tests on residuals:"]
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            t, p = sp_stats.ttest_ind(stats[i]["residuals"], stats[j]["residuals"])
            t_lines.append(f"  {labels[i]} vs {labels[j]}: "
                           f"t={t:.2f}, p {_fmt_p(p)}")
    table_text += "\n".join(t_lines)

    ax_right.axis("off")
    ax_right.text(0.03, 0.97, table_text,
                  transform=ax_right.transAxes, verticalalignment="top",
                  fontsize=8.5, fontfamily="monospace",
                  bbox=dict(boxstyle="round,pad=0.5", facecolor="#f8f8f8",
                            edgecolor="#cccccc", alpha=0.95))
    ax_right.set_title("Statistical Comparison")

    fig.suptitle("Cross-Run Reproducibility Analysis", fontsize=13)
    fig.tight_layout()
    p = out / "08_cross_run_comparison.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig)
    print(f"Saved {p.name}")

def main():
    parser = argparse.ArgumentParser(
        description="Psychrometric experiment plotter and statistical analyser.")
    parser.add_argument("csv_file")
    parser.add_argument("--start",           type=float, default=None, metavar="MIN")
    parser.add_argument("--end",             type=float, default=None, metavar="MIN")
    parser.add_argument("--correct",         action="store_true",
                        help="Apply artifact step correction and generate comparison plots")
    parser.add_argument("--compare",         type=str,   default=None, metavar="CSV")
    parser.add_argument("--compare-start",   type=float, default=None, metavar="MIN")
    parser.add_argument("--compare-end",     type=float, default=None, metavar="MIN")
    parser.add_argument("--compare2",        type=str,   default=None, metavar="CSV")
    parser.add_argument("--compare2-start",  type=float, default=None, metavar="MIN")
    parser.add_argument("--compare2-end",    type=float, default=None, metavar="MIN")
    args = parser.parse_args()

    out = Path.cwd()

    # =========================================================================
    # Primary run
    # =========================================================================

    csv_path = Path(args.csv_file)
    if not csv_path.exists():
        print(f"Error: {csv_path} not found."); sys.exit(1)

    df = load_and_clean(csv_path, args.start, args.end)
    if df.empty:
        print("Error: no valid data after loading/trimming."); sys.exit(1)

    for t, d in detect_disturbances(df):
        print(f"WARNING (primary): disturbance at t={t:.2f} min (Δ{d:.1f}°C)")

    T_ref, RH_ref = reference_conditions(df)
    stats = compute_stats(df, T_ref, RH_ref)

    print(f"\nPrimary CSV  : {csv_path.name}")
    print(f"Readings     : {stats['n']}  over {df['time_min'].max():.1f} min")
    print(f"Temp range   : {stats['T'].min():.1f}–{stats['T'].max():.1f}°C")
    print(f"RH range     : {stats['RH'].min():.1f}–{stats['RH'].max():.1f}%")
    print_stats(stats, label=csv_path.stem)

    # Standard plots
    for fn, fname in [
        (lambda ax: plot_temperature(ax, df),    "01_temperature_over_time.png"),
        (lambda ax: plot_humidity(ax, df),        "02_humidity_over_time.png"),
        (lambda ax: plot_dual_axis(ax, df),       "03_dual_axis_over_time.png"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 4))
        fn(ax); fig.tight_layout()
        p = out / fname; fig.savefig(p, bbox_inches="tight")
        plt.close(fig); print(f"Saved {p.name}")

    fig, ax = plt.subplots(figsize=(7, 5))
    plot_regression(ax, df, stats, T_ref, RH_ref)
    fig.tight_layout(); p = out / "04_rh_vs_temperature_regression.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig); print(f"Saved {p.name}")

    fig, ax = plt.subplots(figsize=(7, 4))
    plot_residuals(ax, stats)
    fig.tight_layout(); p = out / "05_residuals.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig); print(f"Saved {p.name}")

    fig, ax = plt.subplots(figsize=(7, 5))
    plot_bland_altman(ax, stats)
    fig.tight_layout(); p = out / "06_bland_altman.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig); print(f"Saved {p.name}")

    # Summary panel
    fig = plt.figure(figsize=(14, 10))
    gs  = gridspec.GridSpec(2, 2, figure=fig, hspace=0.45, wspace=0.35)
    plot_dual_axis(fig.add_subplot(gs[0, :]), df)
    plot_regression(fig.add_subplot(gs[1, 0]), df, stats, T_ref, RH_ref)
    plot_bland_altman(fig.add_subplot(gs[1, 1]), stats)
    fig.suptitle("DHT11 Psychrometric Experiment — Summary", fontsize=14)
    p = out / "07_summary_panel.png"
    fig.savefig(p, bbox_inches="tight"); plt.close(fig); print(f"Saved {p.name}")

    # =========================================================================
    # Artifact correction (optional secondary analysis)
    # =========================================================================

    if args.correct:
        print("\n--- Artifact Correction (secondary analysis) ---")
        # Apply correction to the FULL uncleaned dataset, then analyse
        df_full = load_and_clean(csv_path)
        df_corr, corrections = correct_artifact_steps(df_full)
        print_correction_log(corrections, label=csv_path.stem)

        T_ref_c, RH_ref_c = reference_conditions(df_corr)
        stats_corr = compute_stats(df_corr, T_ref_c, RH_ref_c)
        print_stats(stats_corr, label=f"{csv_path.stem} [corrected]")

        plot_correction_comparison(out, df_full, df_corr,
                                   stats, stats_corr,
                                   T_ref, RH_ref, T_ref_c, RH_ref_c)

    # =========================================================================
    # Cross-run comparison (optional)
    # =========================================================================

    runs = [(csv_path.stem, stats)]

    for csv_arg, start_arg, end_arg in [
        (args.compare,  args.compare_start,  args.compare_end),
        (args.compare2, args.compare2_start, args.compare2_end),
    ]:
        if not csv_arg:
            continue
        p2 = Path(csv_arg)
        if not p2.exists():
            print(f"Warning: {p2} not found, skipping."); continue
        df2 = load_and_clean(p2, start_arg, end_arg)
        if df2.empty:
            print(f"Warning: no valid data in {p2} after trimming."); continue
        for t, d in detect_disturbances(df2):
            print(f"WARNING ({p2.name}): disturbance at t={t:.2f} min (Δ{d:.1f}°C)")
        T2, RH2 = reference_conditions(df2)
        s2 = compute_stats(df2, T2, RH2)
        print_stats(s2, label=p2.stem)
        runs.append((p2.stem, s2))

    if len(runs) > 1:
        compare_runs(runs)
        plot_comparison_panel(runs, out)

    print("\nDone. All outputs saved to the current working directory.")


if __name__ == "__main__":
    main()

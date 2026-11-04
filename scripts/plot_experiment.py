#!/usr/bin/env python3

import sys
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.ticker import ScalarFormatter
from scipy import stats as sp_stats
from pathlib import Path


# Language support (figure labels + console output)

LANG = "en"

STRINGS = {
    "en": {
        # --- figure labels ---
        "measured":        "Measured",
        "time_min":        "Time (min)",
        "temp_c":          "Temperature (°C)",
        "rh_pct":          "Relative Humidity (%)",
        "humidity_leg":    "Humidity (%)",
        "t_temp":          "Temperature Over Time",
        "t_hum":           "Relative Humidity Over Time",
        "t_dual":          "Temperature & Relative Humidity Over Time",
        "theory_psy":      "Theoretical (psychrometric)",
        "lin_fit":         "Linear fit  (slope {slope} %/°C,  R²={r2})",
        "t_reg":           "RH vs Temperature: Measured, Theoretical & Regression",
        "resid_y":         "Residual RH (measured − theoretical) [%]",
        "t_resid":         "Residuals: Deviation from Theoretical Prediction",
        "resid_box":       "Mean:    {mean} %\nStd dev: {sd} %\nt-test:  p {p}",
        "ba_mean":         "Mean diff:  {v}%",
        "ba_loa":          "95% LoA: {lo}% to {hi}%",
        "ba_x":            "Mean of Measured & Theoretical RH (%)",
        "ba_y":            "Measured − Theoretical RH (%)",
        "t_ba":            "Bland-Altman: DHT11 Agreement with Psychrometric Theory",
        "fig_summary":     "DHT11 Psychrometric Experiment — Summary",
        "fig_corr":        "Artifact Correction: Before vs After",
        "original":        "Original",
        "corrected":       "Corrected",
        "theoretical":     "Theoretical",
        "orig_predip":     "Original (pre-dip only)",
        "corr_full":       "Corrected (full run)",
        "t_rh_vs_t":       "RH vs Temperature",
        "t_resid_corr":    "Residuals: Original vs Corrected",
        "t_resid_cross":   "Residuals: Cross-Run Comparison",
        "stat_comp":       "Statistical Comparison",
        "fig_cross":       "Cross-Run Reproducibility Analysis",
        "pairwise_fig":    "Pairwise t-tests on residuals:",
        "metric":          "Metric",
        "m_n":             "n readings",
        "m_slope":         "Slope (%/°C)",
        "m_tslope":        "Theory slope (%/°C)",
        "m_r2reg":         "R² (regression)",
        "m_r2th":          "R² (vs theory)",
        "m_r2reg_fig":     "R² regression",
        "m_r2th_fig":      "R² vs theory",
        "m_rmse":          "RMSE (%)",
        "m_mean":          "Mean residual (%)",
        "m_lo":            "95% LoA lower (%)",
        "m_hi":            "95% LoA upper (%)",
        # --- console output ---
        "saved":           "Saved {name}",
        "err_nofile":      "Error: {path} not found.",
        "err_nodata":      "Error: no valid data after loading/trimming.",
        "warn_dist_p":     "WARNING (primary): disturbance at t={t} min (Δ{d}°C)",
        "warn_dist":       "WARNING ({name}): disturbance at t={t} min (Δ{d}°C)",
        "warn_nofile":     "Warning: {path} not found, skipping.",
        "warn_nodata":     "Warning: no valid data in {path} after trimming.",
        "primary_csv":     "Primary CSV  : {name}",
        "readings":        "Readings     : {n}  over {m} min",
        "temp_range":      "Temp range   : {lo}–{hi}°C",
        "rh_range":        "RH range     : {lo}–{hi}%",
        "corr_header":     "--- Artifact Correction (secondary analysis) ---",
        "corr_label":      "{stem} [corrected]",
        "corr_none":       "  No artifact steps detected.",
        "corr_applied":    "  Artifact corrections applied{tag}:",
        "corr_line":       "    t={t} min  step_T={sT}°C  step_RH={sRH}%  "
                           "→ cumulative offset T={cT}°C  RH={cRH}%",
        "stat_title":      "Statistical Analysis",
        "s_readings":      "Readings analysed",
        "s_linreg":        "  Linear Regression (measured RH vs Temperature):",
        "s_slope":         "Slope",
        "s_intercept":     "Intercept",
        "s_r2reg":         "R² (regression)",
        "s_pearson":       "Pearson r",
        "s_theory_hdr":    "  Comparison with Psychrometric Theory:",
        "s_tslope":        "Theoretical slope",
        "s_slope_diff":    "Slope difference",
        "s_r2th":          "R² (vs theory)",
        "s_rmse":          "RMSE",
        "s_mean_res":      "Mean residual",
        "s_sd_res":        "Residual std dev",
        "s_ttest":         "One-sample t-test",
        "s_h0":            "    (H₀: mean residual = 0 — DHT11 agrees with theory on average)",
        "s_ba_hdr":        "  Bland-Altman (DHT11 vs psychrometric theory):",
        "s_ba_mean":       "Mean difference",
        "s_ba_sd":         "SD of differences",
        "s_ba_loa":        "95% LoA",
        "s_to":            "to",
        "cmp_title":       "Cross-Run Reproducibility Comparison",
        "cmp_pair_hdr":    "  Pairwise two-sample t-tests on residuals:",
        "cmp_h0":          "  (H₀: same mean residual — runs are reproducible)",
        "done":            "Done. All outputs saved to the current working directory.",
    },
    "ro": {
        # --- figure labels ---
        "measured":        "Măsurat",
        "time_min":        "Timp (min)",
        "temp_c":          "Temperatură (°C)",
        "rh_pct":          "Umiditate relativă (%)",
        "humidity_leg":    "Umiditate (%)",
        "t_temp":          "Temperatura în timp",
        "t_hum":           "Umiditatea relativă în timp",
        "t_dual":          "Temperatura și umiditatea relativă în timp",
        "theory_psy":      "Teoretic (psihrometric)",
        "lin_fit":         "Regresie liniară  (panta {slope} %/°C,  R²={r2})",
        "t_reg":           "UR vs. temperatură: măsurată, teoretică și regresie",
        "resid_y":         "Reziduu UR (măsurat − teoretic) [%]",
        "t_resid":         "Reziduuri: abaterea de la predicția teoretică",
        "resid_box":       "Medie:   {mean} %\nSD:        {sd} %\nTest t:  p {p}",
        "ba_mean":         "Dif. medie:  {v}%",
        "ba_loa":          "Limite acord 95%: {lo}% la {hi}%",
        "ba_x":            "Media UR măsurate și teoretice (%)",
        "ba_y":            "UR măsurată − teoretică (%)",
        "t_ba":            "Bland-Altman: concordanța DHT11 cu teoria psihrometrică",
        "fig_summary":     "Experiment psihrometric DHT11 — Sumar",
        "fig_corr":        "Corecția artefactelor: înainte vs. după",
        "original":        "Original",
        "corrected":       "Corectat",
        "theoretical":     "Teoretic",
        "orig_predip":     "Original (doar înainte de salt)",
        "corr_full":       "Corectat (sesiune completă)",
        "t_rh_vs_t":       "UR vs. temperatură",
        "t_resid_corr":    "Reziduuri: original vs. corectat",
        "t_resid_cross":   "Reziduuri: comparație între sesiuni",
        "stat_comp":       "Comparație statistică",
        "fig_cross":       "Analiza reproductibilității între sesiuni",
        "pairwise_fig":    "Teste t pe perechi (reziduuri):",
        "metric":          "Indicator",
        "m_n":             "n citiri",
        "m_slope":         "Pantă (%/°C)",
        "m_tslope":        "Pantă teoretică (%/°C)",
        "m_r2reg":         "R² (regresie)",
        "m_r2th":          "R² (față de teorie)",
        "m_r2reg_fig":     "R² regresie",
        "m_r2th_fig":      "R² vs. teorie",
        "m_rmse":          "RMSE (%)",
        "m_mean":          "Reziduu mediu (%)",
        "m_lo":            "Lim. acord 95% inf. (%)",
        "m_hi":            "Lim. acord 95% sup. (%)",
        # --- console output ---
        "saved":           "Salvat {name}",
        "err_nofile":      "Eroare: {path} nu a fost găsit.",
        "err_nodata":      "Eroare: nu există date valide după încărcare/trunchiere.",
        "warn_dist_p":     "AVERTISMENT (principal): perturbație la t={t} min (Δ{d}°C)",
        "warn_dist":       "AVERTISMENT ({name}): perturbație la t={t} min (Δ{d}°C)",
        "warn_nofile":     "Avertisment: {path} nu a fost găsit, se omite.",
        "warn_nodata":     "Avertisment: nu există date valide în {path} după trunchiere.",
        "primary_csv":     "CSV principal: {name}",
        "readings":        "Citiri       : {n}  pe {m} min",
        "temp_range":      "Plaja temp.  : {lo}–{hi}°C",
        "rh_range":        "Plaja UR     : {lo}–{hi}%",
        "corr_header":     "--- Corecția artefactelor (analiză secundară) ---",
        "corr_label":      "{stem} [corectat]",
        "corr_none":       "  Nu au fost detectate salturi de tip artefact.",
        "corr_applied":    "  Corecții de artefact aplicate{tag}:",
        "corr_line":       "    t={t} min  salt_T={sT}°C  salt_UR={sRH}%  "
                           "→ offset cumulat T={cT}°C  UR={cRH}%",
        "stat_title":      "Analiză statistică",
        "s_readings":      "Citiri analizate",
        "s_linreg":        "  Regresie liniară (UR măsurată vs. temperatură):",
        "s_slope":         "Pantă",
        "s_intercept":     "Intercept",
        "s_r2reg":         "R² (regresie)",
        "s_pearson":       "Pearson r",
        "s_theory_hdr":    "  Comparație cu teoria psihrometrică:",
        "s_tslope":        "Pantă teoretică",
        "s_slope_diff":    "Diferență pante",
        "s_r2th":          "R² (față de teorie)",
        "s_rmse":          "RMSE",
        "s_mean_res":      "Reziduu mediu",
        "s_sd_res":        "SD reziduuri",
        "s_ttest":         "Test t (1 eșantion)",
        "s_h0":            "    (H₀: reziduul mediu = 0 — DHT11 concordă în medie cu teoria)",
        "s_ba_hdr":        "  Bland-Altman (DHT11 vs. teoria psihrometrică):",
        "s_ba_mean":       "Diferență medie",
        "s_ba_sd":         "SD diferențe",
        "s_ba_loa":        "Limite acord 95%",
        "s_to":            "la",
        "cmp_title":       "Comparație de reproductibilitate între sesiuni",
        "cmp_pair_hdr":    "  Teste t pe două eșantioane (perechi), aplicate reziduurilor:",
        "cmp_h0":          "  (H₀: același reziduu mediu — sesiunile sunt reproductibile)",
        "done":            "Gata. Toate rezultatele au fost salvate în directorul curent.",
    },
}


def tr(key, **fields):
    s = STRINGS[LANG][key]
    return s.format(**fields) if fields else s


def n(x, spec=""):
    """Format a number; decimal comma in Romanian."""
    s = format(x, spec)
    return s.replace(".", ",") if LANG == "ro" else s


def _kv(indent, label, value):
    """Aligned 'label : value' console row (colon always at column 26)."""
    return f"{' ' * indent}{label:<{26 - indent}}: {value}"


class _DecimalCommaFormatter(ScalarFormatter):
    def __call__(self, x, pos=None):
        return super().__call__(x, pos).replace(".", ",")


def save_fig(fig, path):
    """Save and close a figure (decimal comma on the axis ticks in Romanian)."""
    if LANG == "ro":
        for ax in fig.axes:
            for axis in (ax.xaxis, ax.yaxis):
                axis.set_major_formatter(_DecimalCommaFormatter())
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(tr("saved", name=Path(path).name))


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
        print(tr("corr_none"))
        return
    tag = f" ({label})" if label else ""
    print(tr("corr_applied", tag=tag))
    for c in corrections:
        print(tr("corr_line",
                 t=n(c['time_min'], '.2f'),
                 sT=n(c['step_T'], '+.1f'), sRH=n(c['step_RH'], '+.1f'),
                 cT=n(c['cumulative_offset_T'], '+.2f'),
                 cRH=n(c['cumulative_offset_RH'], '+.2f')))


# Statistical analysis

def compute_stats(df, T_ref, RH_ref):
    T  = df["temperature_c"].values.astype(float)
    RH = df["humidity_pct"].values.astype(float)
    n_ = len(T)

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
        "n": n_,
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
    return n("< 0.001") if p < 0.001 else f"= {n(p, '.3f')}"


def print_stats(s, label=""):
    title = f"{tr('stat_title')}{' — ' + label if label else ''}"
    print(f"\n{'=' * (len(title) + 4)}")
    print(f"  {title}")
    print(f"{'=' * (len(title) + 4)}")
    print(_kv(2, tr("s_readings"), s['n']))
    print()
    print(tr("s_linreg"))
    print(_kv(4, tr("s_slope"),
              f"{n(s['slope'], '+.3f')} ± {n(s['slope_se'], '.3f')} %/°C"))
    print(_kv(4, tr("s_intercept"),
              f"{n(s['intercept'], '+.2f')} ± {n(s['intercept_se'], '.2f')} %"))
    print(_kv(4, tr("s_r2reg"), n(s['r_sq_linear'], '.4f')))
    print(_kv(4, tr("s_pearson"),
              f"{n(s['pearson_r'], '.4f')}  (p {_fmt_p(s['pearson_p'])})"))
    print()
    print(tr("s_theory_hdr"))
    print(_kv(4, tr("s_tslope"), f"{n(s['theory_slope'], '+.3f')} %/°C"))
    print(_kv(4, tr("s_slope_diff"),
              f"{n(s['slope'] - s['theory_slope'], '+.3f')} %/°C"))
    print(_kv(4, tr("s_r2th"), n(s['r_sq_theory'], '.4f')))
    print(_kv(4, tr("s_rmse"), f"{n(s['rmse'], '.2f')} %"))
    print(_kv(4, tr("s_mean_res"), f"{n(s['mean_residual'], '+.2f')} %"))
    print(_kv(4, tr("s_sd_res"), f"{n(s['std_residual'], '.2f')} %"))
    print(_kv(4, tr("s_ttest"),
              f"t = {n(s['t_stat'], '.3f')},  p {_fmt_p(s['t_p'])}"))
    print(tr("s_h0"))
    print()
    print(tr("s_ba_hdr"))
    print(_kv(4, tr("s_ba_mean"), f"{n(s['ba_mean'], '+.2f')} %"))
    print(_kv(4, tr("s_ba_sd"), f"{n(s['ba_sd'], '.2f')} %"))
    print(_kv(4, tr("s_ba_loa"),
              f"{n(s['ba_loa_lower'], '+.2f')} % {tr('s_to')} "
              f"{n(s['ba_loa_upper'], '+.2f')} %"))
    print()

# Plots helper functions

def plot_temperature(ax, df, label=None):
    label = label if label is not None else tr("measured")
    ax.plot(df["time_min"], df["temperature_c"],
            color=COLOURS["temp"], linewidth=1.5, label=label)
    ax.set_xlabel(tr("time_min")); ax.set_ylabel(tr("temp_c"))
    ax.set_title(tr("t_temp")); ax.legend(framealpha=0.8)
    _clean_spines(ax)


def plot_humidity(ax, df, label=None):
    label = label if label is not None else tr("measured")
    ax.plot(df["time_min"], df["humidity_pct"],
            color=COLOURS["hum"], linewidth=1.5, label=label)
    ax.set_xlabel(tr("time_min")); ax.set_ylabel(tr("rh_pct"))
    ax.set_title(tr("t_hum")); ax.legend(framealpha=0.8)
    _clean_spines(ax)


def plot_dual_axis(ax, df):
    ax2 = ax.twinx()
    l1, = ax.plot(df["time_min"], df["temperature_c"],
                  color=COLOURS["temp"], linewidth=1.5, label=tr("temp_c"))
    l2, = ax2.plot(df["time_min"], df["humidity_pct"],
                   color=COLOURS["hum"], linewidth=1.5,
                   linestyle="--", label=tr("humidity_leg"))
    ax.set_xlabel(tr("time_min"))
    ax.set_ylabel(tr("temp_c"), color=COLOURS["temp"])
    ax2.set_ylabel(tr("rh_pct"), color=COLOURS["hum"])
    ax.tick_params(axis="y", colors=COLOURS["temp"])
    ax2.tick_params(axis="y", colors=COLOURS["hum"])
    ax.set_title(tr("t_dual"))
    ax.spines["top"].set_visible(False); ax2.spines["top"].set_visible(False)
    ax.legend(handles=[l1, l2], loc="upper left", framealpha=0.8)


def plot_regression(ax, df, stats, T_ref, RH_ref, title_suffix=""):
    T_range   = np.linspace(stats["T"].min() - 0.5, stats["T"].max() + 0.5, 300)
    RH_theory = theoretical_rh(T_range, T_ref, RH_ref)
    RH_fit    = stats["slope"] * T_range + stats["intercept"]

    ax.scatter(stats["T"], stats["RH"],
               color=COLOURS["hum"], s=14, alpha=0.55, zorder=3, label=tr("measured"))
    ax.plot(T_range, RH_theory, color=COLOURS["theory"],
            linewidth=2.0, zorder=2, label=tr("theory_psy"))
    ax.plot(T_range, RH_fit, color=COLOURS["reg"],
            linewidth=1.5, linestyle="--", zorder=2,
            label=tr("lin_fit", slope=n(stats['slope'], '+.2f'),
                     r2=n(stats['r_sq_linear'], '.3f')))
    ax.set_xlabel(tr("temp_c")); ax.set_ylabel(tr("rh_pct"))
    ax.set_title(f"{tr('t_reg')}{title_suffix}")
    ax.legend(framealpha=0.8, fontsize=9); _clean_spines(ax)


def plot_residuals(ax, stats, title_suffix=""):
    ax.axhline(0, color="black", linewidth=1.0, linestyle="--", zorder=1)
    ax.scatter(stats["T"], stats["residuals"],
               color=COLOURS["resid"], s=14, alpha=0.55, zorder=2)
    ax.set_xlabel(tr("temp_c"))
    ax.set_ylabel(tr("resid_y"))
    ax.set_title(f"{tr('t_resid')}{title_suffix}")
    ax.text(0.03, 0.96,
            tr("resid_box", mean=n(stats['mean_residual'], '+.2f'),
               sd=n(stats['std_residual'], '.2f'), p=_fmt_p(stats['t_p'])),
            transform=ax.transAxes, verticalalignment="top", fontsize=9,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor="#cccccc", alpha=0.9))
    _clean_spines(ax)


def plot_bland_altman(ax, stats, title_suffix=""):
    ax.scatter(stats["ba_means"], stats["residuals"],
               color=COLOURS["hum"], s=14, alpha=0.55, zorder=3)
    ax.axhline(stats["ba_mean"], color=COLOURS["temp"], linewidth=1.5,
               label=tr("ba_mean", v=n(stats['ba_mean'], '+.2f')))
    ax.axhline(stats["ba_loa_upper"], color=COLOURS["resid"],
               linewidth=1.2, linestyle="--",
               label=tr("ba_loa", lo=n(stats['ba_loa_lower'], '+.2f'),
                        hi=n(stats['ba_loa_upper'], '+.2f')))
    ax.axhline(stats["ba_loa_lower"], color=COLOURS["resid"],
               linewidth=1.2, linestyle="--")
    ax.axhline(0, color="black", linewidth=0.8, linestyle=":", alpha=0.5)
    ax.axhspan(stats["ba_loa_lower"], stats["ba_loa_upper"],
               alpha=0.05, color=COLOURS["resid"])
    ax.set_xlabel(tr("ba_x"))
    ax.set_ylabel(tr("ba_y"))
    ax.set_title(f"{tr('t_ba')}{title_suffix}")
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
    fig.suptitle(tr("fig_corr"), fontsize=14)

    # Temperature time series
    ax = axes[0, 0]
    ax.plot(df_orig["time_min"], df_orig["temperature_c"],
            color=COLOURS["temp"], linewidth=1.2, alpha=0.5, label=tr("original"))
    ax.plot(df_corr["time_min"], df_corr["temperature_c"],
            color=COLOURS["corrected"], linewidth=1.5, label=tr("corrected"))
    ax.set_xlabel(tr("time_min")); ax.set_ylabel(tr("temp_c"))
    ax.set_title(tr("t_temp")); ax.legend(framealpha=0.8)
    _clean_spines(ax)

    # Humidity time series
    ax = axes[0, 1]
    ax.plot(df_orig["time_min"], df_orig["humidity_pct"],
            color=COLOURS["hum"], linewidth=1.2, alpha=0.5, label=tr("original"))
    ax.plot(df_corr["time_min"], df_corr["humidity_pct"],
            color=COLOURS["corrected"], linewidth=1.5, label=tr("corrected"))
    ax.set_xlabel(tr("time_min")); ax.set_ylabel(tr("rh_pct"))
    ax.set_title(tr("t_hum")); ax.legend(framealpha=0.8)
    _clean_spines(ax)

    # RH vs T - original, corrected, theoretical
    ax = axes[1, 0]
    T_all  = np.concatenate([stats_orig["T"], stats_corr["T"]])
    T_range = np.linspace(T_all.min() - 0.5, T_all.max() + 0.5, 300)

    # Draw two separate theory curves (ref conditions differ between original and corrected)
    ax.plot(T_range, theoretical_rh(T_range, T_ref_orig, RH_ref_orig),
            color=COLOURS["theory"], linewidth=2.0, label=tr("theoretical"))
    ax.scatter(stats_orig["T"], stats_orig["RH"],
               color=COLOURS["hum"], s=12, alpha=0.4, label=tr("orig_predip"))
    ax.scatter(stats_corr["T"], stats_corr["RH"],
               color=COLOURS["corrected"], s=12, alpha=0.6, label=tr("corr_full"))
    ax.set_xlabel(tr("temp_c")); ax.set_ylabel(tr("rh_pct"))
    ax.set_title(tr("t_rh_vs_t")); ax.legend(framealpha=0.8, fontsize=9)
    _clean_spines(ax)

    # Residuals - original vs corrected
    ax = axes[1, 1]
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--", zorder=1)
    ax.scatter(stats_orig["T"], stats_orig["residuals"],
               color=COLOURS["hum"], s=12, alpha=0.4, label=tr("orig_predip"))
    ax.scatter(stats_corr["T"], stats_corr["residuals"],
               color=COLOURS["corrected"], s=12, alpha=0.6, label=tr("corr_full"))
    ax.axhline(stats_orig["mean_residual"], color=COLOURS["hum"],
               linewidth=1.2, linestyle="--", alpha=0.7)
    ax.axhline(stats_corr["mean_residual"], color=COLOURS["corrected"],
               linewidth=1.2, linestyle="--", alpha=0.7)
    ax.set_xlabel(tr("temp_c"))
    ax.set_ylabel(tr("resid_y"))
    ax.set_title(tr("t_resid_corr"))
    ax.legend(framealpha=0.8, fontsize=9); _clean_spines(ax)

    fig.tight_layout()
    save_fig(fig, out / "09_artifact_correction_comparison.png")


# Comparison helper functions

def compare_runs(runs):
    labels = [r[0] for r in runs]
    stats  = [r[1] for r in runs]

    print("\n" + "=" * 60)
    print(f"  {tr('cmp_title')}")
    print("=" * 60)

    col_w = 12
    header = f"  {tr('metric'):<26}" + "".join(f"{l:>{col_w}}" for l in labels)
    print(header)
    print(f"  {'-' * (26 + col_w * len(labels))}")

    metrics = [
        (tr("m_n"),      lambda s: str(s["n"])),
        (tr("m_slope"),  lambda s: n(s['slope'], '+.3f')),
        (tr("m_tslope"), lambda s: n(s['theory_slope'], '+.3f')),
        (tr("m_r2reg"),  lambda s: n(s['r_sq_linear'], '.4f')),
        (tr("m_r2th"),   lambda s: n(s['r_sq_theory'], '.4f')),
        (tr("m_rmse"),   lambda s: n(s['rmse'], '.2f')),
        (tr("m_mean"),   lambda s: n(s['mean_residual'], '+.2f')),
        (tr("m_lo"),     lambda s: n(s['ba_loa_lower'], '+.2f')),
        (tr("m_hi"),     lambda s: n(s['ba_loa_upper'], '+.2f')),
    ]
    for name, fn in metrics:
        row = f"  {name:<26}" + "".join(f"{fn(s):>{col_w}}" for s in stats)
        print(row)

    print()
    print(tr("cmp_pair_hdr"))
    print(tr("cmp_h0"))
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            t, p = sp_stats.ttest_ind(stats[i]["residuals"], stats[j]["residuals"])
            print(f"    {labels[i]} vs {labels[j]}: "
                  f"t = {n(t, '.3f')},  p {_fmt_p(p)}")
    print()


def plot_comparison_panel(runs, out):
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(14, 5))

    for (label, s), colour in zip(runs, RUN_COLOURS):
        ax_left.scatter(s["T"], s["residuals"],
                        color=colour, s=14, alpha=0.6, label=label)
        ax_left.axhline(s["mean_residual"], color=colour,
                        linewidth=1.5, linestyle="--", alpha=0.8)

    ax_left.axhline(0, color="black", linewidth=0.8, linestyle=":")
    ax_left.set_xlabel(tr("temp_c"))
    ax_left.set_ylabel(tr("resid_y"))
    ax_left.set_title(tr("t_resid_cross"))
    ax_left.legend(framealpha=0.8)
    _clean_spines(ax_left)

    # Stats table
    labels = [r[0] for r in runs]
    stats  = [r[1] for r in runs]
    col_w  = 10

    rows = (
        [(tr("metric"),) + tuple(labels)]
        + [("-" * 22,) + ("-" * col_w,) * len(labels)]
        + [(name, *[fn(s) for s in stats]) for name, fn in [
            (tr("m_n"),         lambda s: str(s["n"])),
            (tr("m_slope"),     lambda s: n(s['slope'], '+.3f')),
            (tr("m_tslope"),    lambda s: n(s['theory_slope'], '+.3f')),
            (tr("m_r2reg_fig"), lambda s: n(s['r_sq_linear'], '.4f')),
            (tr("m_r2th_fig"),  lambda s: n(s['r_sq_theory'], '.4f')),
            (tr("m_rmse"),      lambda s: n(s['rmse'], '.2f')),
            (tr("m_mean"),      lambda s: n(s['mean_residual'], '+.2f')),
            (tr("m_lo"),        lambda s: n(s['ba_loa_lower'], '+.2f')),
            (tr("m_hi"),        lambda s: n(s['ba_loa_upper'], '+.2f')),
        ]]
    )
    table_text = "\n".join(
        f"{r[0]:<24}" + "".join(f"{v:>{col_w}}" for v in r[1:])
        for r in rows
    )

    # Pairwise t-test lines
    t_lines = ["\n", tr("pairwise_fig")]
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            t, p = sp_stats.ttest_ind(stats[i]["residuals"], stats[j]["residuals"])
            t_lines.append(f"  {labels[i]} vs {labels[j]}: "
                           f"t={n(t, '.2f')}, p {_fmt_p(p)}")
    table_text += "\n".join(t_lines)

    ax_right.axis("off")
    ax_right.text(0.03, 0.97, table_text,
                  transform=ax_right.transAxes, verticalalignment="top",
                  fontsize=8.5, fontfamily="monospace",
                  bbox=dict(boxstyle="round,pad=0.5", facecolor="#f8f8f8",
                            edgecolor="#cccccc", alpha=0.95))
    ax_right.set_title(tr("stat_comp"))

    fig.suptitle(tr("fig_cross"), fontsize=13)
    fig.tight_layout()
    save_fig(fig, out / "08_cross_run_comparison.png")

def main():
    global LANG

    parser = argparse.ArgumentParser(
        description="Psychrometric experiment plotter and statistical analyser.")
    parser.add_argument("csv_file")
    parser.add_argument("--lang",            choices=sorted(STRINGS), default="en",
                        help="Language of figure labels and console output "
                             "(default: en)")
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

    LANG = args.lang
    out = Path.cwd()

    csv_path = Path(args.csv_file)
    if not csv_path.exists():
        print(tr("err_nofile", path=csv_path)); sys.exit(1)

    df = load_and_clean(csv_path, args.start, args.end)
    if df.empty:
        print(tr("err_nodata")); sys.exit(1)

    for t, d in detect_disturbances(df):
        print(tr("warn_dist_p", t=n(t, '.2f'), d=n(d, '.1f')))

    T_ref, RH_ref = reference_conditions(df)
    stats = compute_stats(df, T_ref, RH_ref)

    print("\n" + tr("primary_csv", name=csv_path.name))
    print(tr("readings", n=stats['n'], m=n(df['time_min'].max(), '.1f')))
    print(tr("temp_range", lo=n(stats['T'].min(), '.1f'), hi=n(stats['T'].max(), '.1f')))
    print(tr("rh_range", lo=n(stats['RH'].min(), '.1f'), hi=n(stats['RH'].max(), '.1f')))
    print_stats(stats, label=csv_path.stem)

    # Standard plots
    for fn, fname in [
        (lambda ax: plot_temperature(ax, df),    "01_temperature_over_time.png"),
        (lambda ax: plot_humidity(ax, df),        "02_humidity_over_time.png"),
        (lambda ax: plot_dual_axis(ax, df),       "03_dual_axis_over_time.png"),
    ]:
        fig, ax = plt.subplots(figsize=(8, 4))
        fn(ax); fig.tight_layout()
        save_fig(fig, out / fname)

    fig, ax = plt.subplots(figsize=(7, 5))
    plot_regression(ax, df, stats, T_ref, RH_ref)
    fig.tight_layout()
    save_fig(fig, out / "04_rh_vs_temperature_regression.png")

    fig, ax = plt.subplots(figsize=(7, 4))
    plot_residuals(ax, stats)
    fig.tight_layout()
    save_fig(fig, out / "05_residuals.png")

    fig, ax = plt.subplots(figsize=(7, 5))
    plot_bland_altman(ax, stats)
    fig.tight_layout()
    save_fig(fig, out / "06_bland_altman.png")

    # Summary panel
    fig = plt.figure(figsize=(14, 10))
    gs  = gridspec.GridSpec(2, 2, figure=fig, hspace=0.45, wspace=0.35)
    plot_dual_axis(fig.add_subplot(gs[0, :]), df)
    plot_regression(fig.add_subplot(gs[1, 0]), df, stats, T_ref, RH_ref)
    plot_bland_altman(fig.add_subplot(gs[1, 1]), stats)
    fig.suptitle(tr("fig_summary"), fontsize=14)
    save_fig(fig, out / "07_summary_panel.png")


    if args.correct:
        print("\n" + tr("corr_header"))
        # Apply correction to the FULL uncleaned dataset, then analyse
        df_full = load_and_clean(csv_path)
        df_corr, corrections = correct_artifact_steps(df_full)
        print_correction_log(corrections, label=csv_path.stem)

        T_ref_c, RH_ref_c = reference_conditions(df_corr)
        stats_corr = compute_stats(df_corr, T_ref_c, RH_ref_c)
        print_stats(stats_corr, label=tr("corr_label", stem=csv_path.stem))

        plot_correction_comparison(out, df_full, df_corr,
                                   stats, stats_corr,
                                   T_ref, RH_ref, T_ref_c, RH_ref_c)


    runs = [(csv_path.stem, stats)]

    for csv_arg, start_arg, end_arg in [
        (args.compare,  args.compare_start,  args.compare_end),
        (args.compare2, args.compare2_start, args.compare2_end),
    ]:
        if not csv_arg:
            continue
        p2 = Path(csv_arg)
        if not p2.exists():
            print(tr("warn_nofile", path=p2)); continue
        df2 = load_and_clean(p2, start_arg, end_arg)
        if df2.empty:
            print(tr("warn_nodata", path=p2)); continue
        for t, d in detect_disturbances(df2):
            print(tr("warn_dist", name=p2.name, t=n(t, '.2f'), d=n(d, '.1f')))
        T2, RH2 = reference_conditions(df2)
        s2 = compute_stats(df2, T2, RH2)
        print_stats(s2, label=p2.stem)
        runs.append((p2.stem, s2))

    if len(runs) > 1:
        compare_runs(runs)
        plot_comparison_panel(runs, out)

    print("\n" + tr("done"))


if __name__ == "__main__":
    main()
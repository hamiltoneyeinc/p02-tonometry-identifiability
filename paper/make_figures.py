#!/usr/bin/env python3
"""Generate the two figures of paper/paper.typ as vector PDFs with matching 300-DPI PNGs.

Run from the repository root: python3 paper/make_figures.py

Both figures plot stored results from evidence/results.json. check_receipts() first recomputes the
geometric constants, the mesh convergence indices, the two-reading Jacobian, its uncertainty, and the
noise amplification from the stored solver forces. It stops the run if any value disagrees with the
receipts. No finite-element solve is repeated. Figures are drawn at their placed width, so font sizes
print at true size.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "paper" / "figures"


def load_gci_three_mesh():
    """Load convergence.py by path.

    The package initializer fgo/ocularfe/__init__.py imports scleral_haptic, which is not part of the
    public tree, so "import fgo.ocularfe" fails here.
    """
    path = ROOT / "fgo" / "ocularfe" / "convergence.py"
    spec = importlib.util.spec_from_file_location("p02_convergence", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.gci_three_mesh


gci_three_mesh = load_gci_three_mesh()
results = json.loads((ROOT / "evidence" / "results.json").read_text(encoding="utf-8"))
expected = json.loads((ROOT / "evidence" / "expected.json").read_text(encoding="utf-8"))
rows = results["sweep_rows"]

WIDTH = 6.80  # placed width in inches (letter page, 0.85 in side margins)

# Study inputs, as set in sim/run_p02_study.py
PA_PER_MMHG = 133.322387415
R_306_MM = 1.53
AREA_306_MM2 = math.pi * R_306_MM**2
A_306 = AREA_306_MM2 * PA_PER_MMHG / 1000.0  # geometric pressure sensitivity (mN/mmHg)
DP_HALF, DE_HALF = 4.0, 0.08  # central-difference half steps (mmHg, MPa)
FORCE_PER_RADIUS = 80.0  # assumed ceiling on force change per contact radius (mN/mm)
MESH_LABELS = ("8×8×1", "16×16×2", "32×32×4")
CAPS = (  # CCT (mm), modulus (MPa), label
    (0.65, 0.45, "Stiff, thick"),
    (0.55, 0.30, "Nominal"),
    (0.45, 0.20, "Soft, thin"),
)

BLACK = "#000000"
GRID = "#5a6772"
# Okabe-Ito colors
BLUE = "#0072B2"
GREEN = "#009E73"
ORANGE = "#E69F00"
VERMILLION = "#D55E00"
# One color and marker per modulus, shared by both panels of Figure 1
MODULUS_STYLE = {
    0.20: dict(color=BLUE, marker="o", markersize=4.2),
    0.30: dict(color=GREEN, marker="s", markersize=4.0),
    0.45: dict(color=VERMILLION, marker="^", markersize=4.8),
}
MARK = dict(linewidth=1.5, markeredgecolor=BLACK, markeredgewidth=0.4)
MASK = dict(facecolor="white", edgecolor="none", pad=1.0)

# Stop if Liberation Sans is missing instead of silently substituting another font.
font_manager.findfont("Liberation Sans", fallback_to_default=False)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Liberation Sans", "DejaVu Sans"],
    "mathtext.fontset": "dejavusans",
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.titlepad": 6,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5,
    "text.color": BLACK,
    "axes.edgecolor": BLACK,
    "axes.labelcolor": BLACK,
    "xtick.color": BLACK,
    "ytick.color": BLACK,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "xtick.major.size": 3,
    "ytick.major.size": 3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.axisbelow": True,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def require(condition, message):
    if not condition:
        raise ValueError(f"Receipt check failed: {message}")


def stored(key):
    """Numeric value of a headline receipt, which is stored as a rounded string."""
    return float(results[key])


def sweep_row(cct_mm, e_mpa, iop_mmhg):
    hits = [row for row in rows if (row["cct_mm"], row["E_mpa"], row["iop_mmHg"]) == (cct_mm, e_mpa, iop_mmhg)]
    require(len(hits) == 1, f"one sweep row at CCT {cct_mm}, E {e_mpa}, IOP {iop_mmhg}")
    return hits[0]


def check_geometry():
    frozen = expected["frozen_analytical_predictions"]
    require(math.isclose(AREA_306_MM2, frozen["goldmann_area_mm2"], rel_tol=1e-12), "frozen applanation area")
    require(math.isclose(A_306, frozen["goldmann_mN_per_mmHg"], rel_tol=1e-12), "frozen pressure sensitivity")
    return {
        "goldmann_area_mm2": f"{AREA_306_MM2:.4f}",
        "goldmann_mmHg_per_mN": f"{1.0 / A_306:.4f}",
        "imbert_fick_15_306_mN": f"{15.0 * A_306:.2f}",
    }


def check_convergence():
    texts = {}
    for tag in ("306", "360"):
        saved = results[f"gci_{tag}"]
        fresh = gci_three_mesh(saved["f_coarse"], saved["f_medium"], saved["f_fine"], r21=2.0, r32=2.0)
        require(fresh["status"] == saved["status"] == "converged", f"convergence status at {tag}")
        for key, value in saved.items():
            if isinstance(value, float):
                require(math.isclose(fresh[key], value, rel_tol=1e-9), f"gci_{tag}.{key}")
        offset = abs(fresh["f_medium"] - fresh["f_extrap"]) / fresh["f_extrap"]
        texts.update({
            f"mesh_{tag}_coarse_mN": f"{fresh['f_coarse']:.3f}",
            f"mesh_{tag}_med_mN": f"{fresh['f_medium']:.3f}",
            f"mesh_{tag}_fine_mN": f"{fresh['f_fine']:.3f}",
            f"mesh_{tag}_extrap_mN": f"{fresh['f_extrap']:.3f}",
            f"mesh_{tag}_obs_order": f"{fresh['observed_order']:.2f}",
            f"mesh_{tag}_asym_ratio": f"{fresh['asymptotic_ratio']:.4f}",
            f"mesh_{tag}_rel21_pct": f"{100 * fresh['rel_change_21']:.3f}",
            f"mesh_{tag}_gci_pct": f"{100 * fresh['gci_fine_rel']:.3f}",
            f"mesh_{tag}_gci_p2_pct": f"{100 * 1.25 * fresh['rel_change_21'] / 3.0:.3f}",
            f"mesh_{tag}_gci_med_pct": f"{100 * fresh['gci_med_rel']:.3f}",
            f"mesh_{tag}_med_extrap_err_pct": f"{100 * offset:.3f}",
        })
    return texts


def check_sweep():
    require(len(rows) == 36, f"expected 36 sweep rows, found {len(rows)}")
    for row in rows:
        bias = row["force_mN"] - row["iop_mmHg"] * A_306
        require(math.isclose(bias, row["structural_bias_mN"], rel_tol=1e-9), f"structural bias of {row}")
    thin, thick = sweep_row(0.45, 0.30, 15.0), sweep_row(0.65, 0.30, 15.0)
    span = next(check["value"] for check in results["checks"] if check["check_id"] == "ccx_iso_gat_distinct_iop_witness")
    endpoints = stored("iso_soft_thin_iop_mmHg") - stored("iso_stiff_thick_iop_mmHg")
    require(abs(span - endpoints) < 0.011, "equal-force span against its two rounded endpoints")
    return {
        "iso_target_force_mN": f"{sweep_row(0.55, 0.30, 25.0)['force_mN']:.2f}",
        "iso_iop_span_mmHg": f"{span:.2f}",
        "curv_7p8_bias_mN": f"{sweep_row(0.55, 0.30, 15.0)['structural_bias_mN']:.2f}",
        "cct_slope_mmHg_per_100um": f"{(thick['force_mN'] - thin['force_mN']) / 2.0 / A_306:.2f}",
        "max_contact_radius_rel_err_pct": f"{100 * max(abs(row['r_c_mm'] - R_306_MM) / R_306_MM for row in rows):.3f}",
    }


def check_jacobian():
    runs = results["jacobian_runs"]

    def slope(name, half_step):
        return (runs[f"{name}_hi"]["force_mN"] - runs[f"{name}_lo"]["force_mN"]) / (2.0 * half_step)

    def slope_error(name, half_step):
        residual = runs[f"{name}_hi"]["r_c_abs_err_mm"] + runs[f"{name}_lo"]["r_c_abs_err_mm"]
        return FORCE_PER_RADIUS * residual / (2.0 * half_step)

    a1, a2 = slope("f306_p", DP_HALF), slope("f360_p", DP_HALF)
    c1, c2 = slope("f306_e", DE_HALF), slope("f360_e", DE_HALF)
    da1, da2 = slope_error("f306_p", DP_HALF), slope_error("f360_p", DP_HALF)
    dc1, dc2 = slope_error("f306_e", DE_HALF), slope_error("f360_e", DE_HALF)
    det = a1 * c2 - a2 * c1
    spread = abs(c2) * da1 + abs(a1) * dc2 + abs(c1) * da2 + abs(a2) * dc1 + da1 * dc2 + da2 * dc1
    total = abs(c1) + abs(c2)
    return {
        "dual_a1_mN_per_mmHg": f"{a1:.3f}",
        "dual_a2_mN_per_mmHg": f"{a2:.3f}",
        "dual_c1_mN_per_MPa": f"{c1:.2f}",
        "dual_c2_mN_per_MPa": f"{c2:.2f}",
        "dual_det": f"{det:.3f}",
        "dual_det_abs": f"{abs(det):.3f}",
        "dual_det_uncert": f"{spread:.3f}",
        "dual_det_snr": f"{abs(det) / spread:.1f}",
        "dual_noise_amp_mmHg_per_mN": f"{total / abs(det):.2f}",
        "dual_noise_amp_lo": f"{(total - dc1 - dc2) / (abs(det) + spread):.2f}",
        "dual_noise_amp_hi": f"{(total + dc1 + dc2) / (abs(det) - spread):.2f}",
        "jac_max_contact_radius_rel_err_pct": f"{100 * max(run['r_c_rel_err'] for run in runs.values()):.4f}",
    }


def check_receipts():
    """Stop unless the stored solver forces reproduce every derived headline value."""
    texts = {**check_geometry(), **check_convergence(), **check_sweep(), **check_jacobian()}
    for key, text in texts.items():
        require(text == results[key], f"{key}: computed {text}, stored {results[key]}")
    require(all(check["passed"] for check in results["checks"]), "all numerical gates passed")
    print(f"Receipts agree: {len(texts)} recomputed headline values, {len(rows)} sweep rows")


def add_axes_inches(fig, left, bottom, width, height):
    """Add axes at a position given in inches."""
    fig_w, fig_h = fig.get_size_inches()
    return fig.add_axes([left / fig_w, bottom / fig_h, width / fig_w, height / fig_h])


def add_grid(ax):
    ax.grid(linestyle="--", linewidth=0.5, color=GRID, alpha=0.3)


def reference_line(ax, value, label, style):
    """Draw a horizontal reference with its label just outside the right edge of the axes."""
    ax.axhline(value, linestyle=style, linewidth=0.9, color=BLACK, zorder=2)
    ax.annotate(label, (1, value), xycoords=("axes fraction", "data"), xytext=(4, 0), textcoords="offset points",
                ha="left", va="center", annotation_clip=False)


def save(fig, name):
    """Write the vector PDF embedded in the paper and a matching 300-DPI PNG."""
    OUT.mkdir(parents=True, exist_ok=True)
    pdf_path, png_path = OUT / f"{name}.pdf", OUT / f"{name}.png"
    fig.savefig(pdf_path, metadata={"CreationDate": None})
    fig.savefig(png_path, dpi=300)
    plt.close(fig)
    print(f"Generated {pdf_path.relative_to(ROOT)} and {png_path.relative_to(ROOT)}")


def fig1_equal_force():
    fig = plt.figure(figsize=(WIDTH, 3.00))

    # (a) Dry force against true IOP. Dashed segments join the sweep to the equal-force solutions.
    ax = add_axes_inches(fig, 0.55, 0.48, 2.35, 2.15)
    target = sweep_row(0.55, 0.30, 25.0)["force_mN"]
    stiff = (stored("iso_stiff_thick_iop_mmHg"), stored("iso_stiff_thick_force_mN"))
    soft = (stored("iso_soft_thin_iop_mmHg"), stored("iso_soft_thin_force_mN"))
    for cct, modulus, label in CAPS:
        points = sorted((row["iop_mmHg"], row["force_mN"]) for row in rows
                        if row["cct_mm"] == cct and row["E_mpa"] == modulus)
        ax.plot(*zip(*points), label=label, zorder=4, **MODULUS_STYLE[modulus], **MARK)
        if label == "Stiff, thick":
            ax.plot(*zip(stiff, points[0]), linestyle="--", linewidth=1.2, color=VERMILLION, zorder=3)
        if label == "Soft, thin":
            ax.plot(*zip(points[-1], soft), linestyle="--", linewidth=1.2, color=BLUE, zorder=3)
    ax.plot([6, 36], [6 * A_306, 36 * A_306], linestyle="-.", linewidth=1.0, color=BLACK, zorder=3,
            label="Pressure only")
    reference_line(ax, target, f"{results['iso_target_force_mN']} mN", ":")
    equal = (stiff, (25.0, target), soft)
    ax.plot(*zip(*equal), linestyle="none", marker="D", markersize=5, color=BLACK, zorder=6)
    for (iop, _), height in zip(equal, (33.2, 42.5, 42.5)):
        ax.text(iop, height, f"{iop:.2f}", ha="center", va="center", zorder=5)
    ax.set_xlim(5, 39)
    ax.set_xticks([10, 20, 30])
    ax.set_ylim(0, 60)
    ax.set_yticks([0, 20, 40, 60])
    ax.set_xlabel("True IOP (mmHg)")
    ax.set_ylabel("Dry force at 3.06 mm (mN)")
    ax.set_title("(a) Equal force, different pressure")
    add_grid(ax)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, fancybox=False,
              handlelength=2.2, handletextpad=0.5, labelspacing=0.25, borderpad=0.2, borderaxespad=0.2)

    # (b) Structural bias against thickness. Colors encode the modulus as in (a).
    ax = add_axes_inches(fig, 4.10, 0.48, 2.05, 2.15)
    for modulus, style in MODULUS_STYLE.items():
        points = sorted((1000 * row["cct_mm"], row["structural_bias_mN"]) for row in rows
                        if row["E_mpa"] == modulus and row["iop_mmHg"] == 15.0)
        ax.plot(*zip(*points), zorder=4, clip_on=False, **style, **MARK)
        ax.annotate(f"{modulus:.2f} MPa", points[-1], xytext=(6, 0), textcoords="offset points", ha="left",
                    va="center", color=style["color"], annotation_clip=False)
    ax.set_xlim(440, 655)
    ax.set_xticks([450, 550, 650])
    ax.set_ylim(0, 35)
    ax.set_yticks([0, 10, 20, 30])
    ax.set_xlabel("Central corneal thickness (µm)")
    ax.set_ylabel("Dry structural bias (mN)")
    ax.set_title("(b) Structural bias at 15 mmHg")
    add_grid(ax)
    save(fig, "fig1_equal_force")


def fig2_convergence_noise():
    fig = plt.figure(figsize=(WIDTH, 2.75))

    # (a) Three uniformly refined corneal meshes at each applanation diameter
    ax = add_axes_inches(fig, 0.55, 0.48, 2.20, 1.95)
    for tag, label, height, style in (
        ("360", "3.60 mm", 38.8, dict(color=ORANGE, marker="s", markersize=4.0)),
        ("306", "3.06 mm", 29.8, dict(color=BLUE, marker="o", markersize=4.2)),
    ):
        saved = results[f"gci_{tag}"]
        ax.plot(range(3), [saved["f_coarse"], saved["f_medium"], saved["f_fine"]], zorder=4, **style, **MARK)
        reference_line(ax, saved["f_extrap"], f"{results[f'mesh_{tag}_extrap_mN']} mN", "--")
        ax.text(1.5, height, label, ha="center", va="center", zorder=5)
    ax.set_xlim(-0.35, 2.35)
    ax.set_xticks(range(3), MESH_LABELS)
    ax.set_ylim(26, 42)
    ax.set_yticks([28, 32, 36, 40])
    ax.set_xlabel("Corneal mesh (working mesh 16×16×2)")
    ax.set_ylabel("Dry force (mN)")
    ax.set_title("(a) Three-mesh refinement")
    add_grid(ax)

    # (b) Worst-case recovery error under an equal force-error bound on every reading
    ax = add_axes_inches(fig, 4.10, 0.48, 2.50, 1.95)
    dual, low, high = (stored(f"dual_noise_amp_{suffix}") for suffix in ("mmHg_per_mN", "lo", "hi"))
    single = 1.0 / A_306
    ax.fill_between([0, 1], [0, low], [0, high], color=VERMILLION, alpha=0.25, linewidth=0, zorder=2)
    ax.plot([0, 1], [0, dual], color=VERMILLION, linewidth=1.6, zorder=3)
    ax.plot([0, 1], [0, single], color=BLUE, linestyle="--", linewidth=1.6, zorder=3)
    ax.plot([0.5], [0.5 * dual], linestyle="none", marker="o", markersize=4.5, color=BLACK, zorder=5)
    ax.text(0.55, 6.15, f"{0.5 * dual:.2f} mmHg", ha="left", va="center", bbox=MASK, zorder=2.5)
    ax.text(0.04, 13.2, f"Dual: {dual:.2f} mmHg/mN", ha="left", va="center", color=VERMILLION, bbox=MASK, zorder=2.5)
    ax.text(0.98, 2.4, f"Single: {single:.2f} mmHg/mN", ha="right", va="center", color=BLUE, bbox=MASK, zorder=2.5)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.50, 0.75, 1.00], ["0", "0.25", "0.50", "0.75", "1.00"])
    ax.set_ylim(0, 16)
    ax.set_yticks([0, 5, 10, 15])
    ax.set_xlabel("Force error bound per reading (mN)")
    ax.set_ylabel("Worst-case IOP error (mmHg)")
    ax.set_title("(b) Noise cost of two readings")
    add_grid(ax)
    save(fig, "fig2_convergence_noise")


if __name__ == "__main__":
    check_receipts()
    fig1_equal_force()
    fig2_convergence_noise()

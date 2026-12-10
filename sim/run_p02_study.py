"""P02 sandboxed CalculiX CAX8 corneal cap + JAX identifiability study and publication figures.

Runs ALL CalculiX finite-element decks inside /opt/formalgen-optics/bin/sandbox-sim.sh.
All sweep, curvature, iso-GAT, and dual-applanation Jacobian runs execute on the verified
16x16x2 (64 CAX8 elements) working mesh bounded by the uniform r=2.0 (8x8x1 -> 16x16x2 -> 32x32x4)
Celik/NASA 3-mesh GCI study. Tolerances are strictly frozen in projects/p02/expected.json.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

import jax
jax.config.update("jax_enable_x64", True)
import jax.numpy as jnp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fgo.ocularfe import (
    gci_three_mesh,
    generate_pressure_coupon_deck,
    generate_thin_sphere_deck,
    parse_displacements,
    parse_total_rf,
    run_ccx_sandboxed,
    solve_applanation_to_target_radius,
)

PA_PER_MMHG = 133.322387415
R_306_MM = 1.53
R_360_MM = 1.80
AREA_306_MM2 = math.pi * R_306_MM**2
AREA_360_MM2 = math.pi * R_360_MM**2
A_306_MN_PER_MMHG = AREA_306_MM2 * PA_PER_MMHG / 1000.0
A_360_MN_PER_MMHG = AREA_360_MM2 * PA_PER_MMHG / 1000.0
MAX_WORKERS = 4
WORK_NC, WORK_NT = 16, 2


def jax_single_interval(a: float, b_lo: float, b_hi: float, eps: float, F: float) -> tuple[float, float, float, float]:
    """Independent float64 JAX computation of sharp compatible IOP interval and minimax midpoint."""
    a_j = jnp.float64(a)
    lo = (jnp.float64(F) - jnp.float64(b_hi) - jnp.float64(eps)) / a_j
    hi = (jnp.float64(F) - jnp.float64(b_lo) + jnp.float64(eps)) / a_j
    mid = 0.5 * (lo + hi)
    half_w = 0.5 * (hi - lo)
    return float(lo), float(hi), float(mid), float(half_w)


def jax_dual_invert(a1: float, a2: float, c1: float, c2: float, F1: float, F2: float, eps1: float, eps2: float) -> dict:
    """Independent float64 JAX 2x2 Cramer recovery and worst-case noise bound."""
    J = jnp.array([[a1, c1], [a2, c2]], dtype=jnp.float64)
    det = float(jnp.linalg.det(J))
    sol = jnp.linalg.solve(J, jnp.array([F1, F2], dtype=jnp.float64))
    bound = (abs(c2) * eps1 + abs(c1) * eps2) / abs(det)
    return {"P_hat": float(sol[0]), "eta_hat": float(sol[1]), "det": det, "noise_bound": float(bound)}


def find_iso_gat_iop(
    target_force_mN: float,
    cct_mm: float,
    E_mpa: float,
    r_ant_mm: float = 7.80,
    iop_lo: float = 5.0,
    iop_hi: float = 35.0,
    tol_mN: float = 0.06,
) -> dict:
    """Secant/bisection search on the verified 16x16x2 mesh for true IOP matching target_force_mN at 3.06 mm."""
    lo, hi = iop_lo, iop_hi
    res_lo = solve_applanation_to_target_radius(1.53, r_ant_mm, cct_mm, lo, E_mpa, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 0.002, 5, 1)
    res_hi = solve_applanation_to_target_radius(1.53, r_ant_mm, cct_mm, hi, E_mpa, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 0.002, 5, 1)
    assert res_lo["finished"] and res_hi["finished"], (res_lo, res_hi)
    f_lo, f_hi = res_lo["force_mN"], res_hi["force_mN"]
    best = res_lo if abs(f_lo - target_force_mN) < abs(f_hi - target_force_mN) else res_hi
    best_iop = lo if best is res_lo else hi
    for _ in range(7):
        if abs(best["force_mN"] - target_force_mN) <= tol_mN:
            break
        if f_hi > f_lo + 1e-6 and f_lo <= target_force_mN <= f_hi:
            alpha = max(0.15, min(0.85, (target_force_mN - f_lo) / (f_hi - f_lo)))
            mid = lo + alpha * (hi - lo)
        else:
            mid = 0.5 * (lo + hi)
        rm = solve_applanation_to_target_radius(1.53, r_ant_mm, cct_mm, mid, E_mpa, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 0.002, 5, 1)
        assert rm["finished"], rm
        if abs(rm["force_mN"] - target_force_mN) < abs(best["force_mN"] - target_force_mN):
            best, best_iop = rm, mid
        if abs(rm["force_mN"] - target_force_mN) <= tol_mN:
            break
        if rm["force_mN"] < target_force_mN:
            lo, f_lo = mid, rm["force_mN"]
        else:
            hi, f_hi = mid, rm["force_mN"]
    return {"iop_mmHg": best_iop, "force_mN": best["force_mN"], "contact_radius_mm": best["contact_radius_mm"]}


def _count_lean_theorems(lean_path: Path) -> int:
    return len(re.findall(r"^\s*theorem\s+\w+", lean_path.read_text(encoding="utf-8"), flags=re.M))


def run_p02_study(expected_path: Path, out_dir: Path) -> dict:
    in_dir = expected_path.parent
    ws_root = in_dir.parent.parent
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    tol = expected["tolerances"]
    preds = expected["frozen_analytical_predictions"]
    out_dir.mkdir(parents=True, exist_ok=True)
    fg_summary = json.loads((in_dir / "formalgen_cert/driver_summary.json").read_text(encoding="utf-8"))

    core_p02_theorems = _count_lean_theorems(ws_root / "lean/OptoFormalCore/Identifiability.lean")
    bridge_p02_theorems = _count_lean_theorems(ws_root / "lean/Projects/P02.lean")

    imbert_15 = 15.0 * A_306_MN_PER_MMHG
    imbert_15_360 = 15.0 * A_360_MN_PER_MMHG
    frozen_analytic_err = max(
        abs(AREA_306_MM2 - preds["goldmann_area_mm2"]),
        abs((1.0 / A_306_MN_PER_MMHG) - preds["goldmann_mmHg_per_mN"]),
        abs(A_306_MN_PER_MMHG - preds["goldmann_mN_per_mmHg"]),
        abs(imbert_15 - preds["imbert_fick_15mmHg_3p06mm_mN"]),
        abs(imbert_15_360 - preds["imbert_fick_15mmHg_3p60mm_mN"]),
    )

    contact_rel_errs: list[float] = []

    def track_rc(res: dict, target: float) -> dict:
        assert res["finished"], res
        contact_rel_errs.append(abs(res["contact_radius_mm"] - target) / target)
        return res

    # 1-3. Analytic CalculiX Benchmarks (Coupon, Lame Hemisphere, Thin-Membrane Imbert-Fick Limit)
    d_c, m_c = generate_pressure_coupon_deck()
    d_s, m_s = generate_thin_sphere_deck()
    with ThreadPoolExecutor(max_workers=3) as ex:
        fc = ex.submit(run_ccx_sandboxed, "p02_coupon", d_c, 180, 1)
        fs = ex.submit(run_ccx_sandboxed, "p02_lame", d_s, 180, 1)
        fmem = ex.submit(
            solve_applanation_to_target_radius,
            1.53, 7.80, 0.05, 15.0, 2.0, 0.45, 16, 16, 2, True, 0.002, 5, 1,
        )
        r_c = fc.result()
        r_s = fs.result()
        r_mem = track_rc(fmem.result(), 1.53)

    assert r_c["finished"], r_c["stderr_tail"]
    rf_coupon_mN = abs(parse_total_rf(r_c["dat_text"], "BOT")[-1][2]) * 180.0 * 1000.0
    coupon_rel_err = abs(rf_coupon_mN - m_c["exact_force_mN"]) / m_c["exact_force_mN"]

    assert r_s["finished"], r_s["stderr_tail"]
    uy_in = next(iter(parse_displacements(r_s["dat_text"], "APEX_IN")[-1][1].values()))[1]
    uy_out = next(iter(parse_displacements(r_s["dat_text"], "APEX_OUT")[-1][1].values()))[1]
    lame_in_err = abs(uy_in - m_s["u_lame_inner_mm"]) / m_s["u_lame_inner_mm"]
    lame_out_err = abs(uy_out - m_s["u_lame_outer_mm"]) / m_s["u_lame_outer_mm"]
    membrane_rel_err = abs(r_mem["force_mN"] - imbert_15) / imbert_15

    # 4. Uniform r=2.0 Celik/NASA 3-Mesh GCI Study (8x8x1 -> 16x16x2 -> 32x32x4; 16 -> 64 -> 256 CAX8 elements)
    # Exact tol_rel = 1e-4 eliminates contact-radius bracketing noise from mesh convergence!
    gci_specs = [(r_t, nc, nt) for r_t in (1.53, 1.80) for (nc, nt) in [(8, 1), (16, 2), (32, 4)]]
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        gci_futs = [
            ex.submit(solve_applanation_to_target_radius, r_t, 7.80, 0.55, 15.0, 0.30, 0.45, nc, nc, nt, True, 1e-4, 8, 1)
            for (r_t, nc, nt) in gci_specs
        ]
        gci_raw = [track_rc(f.result(), spec[0]) for f, spec in zip(gci_futs, gci_specs)]

    gci_meshes_306 = [
        {"ne_contact": nc, "ne_thk": nt, "n_elems": 2 * nc * nt, "force_mN": r["force_mN"], "r_c_mm": r["contact_radius_mm"]}
        for (_, nc, nt), r in zip(gci_specs[:3], gci_raw[:3])
    ]
    gci_meshes_360 = [
        {"ne_contact": nc, "ne_thk": nt, "n_elems": 2 * nc * nt, "force_mN": r["force_mN"], "r_c_mm": r["contact_radius_mm"]}
        for (_, nc, nt), r in zip(gci_specs[3:], gci_raw[3:])
    ]
    gci_306 = gci_three_mesh(gci_meshes_306[0]["force_mN"], gci_meshes_306[1]["force_mN"], gci_meshes_306[2]["force_mN"], r21=2.0, r32=2.0)
    gci_360 = gci_three_mesh(gci_meshes_360[0]["force_mN"], gci_meshes_360[1]["force_mN"], gci_meshes_360[2]["force_mN"], r21=2.0, r32=2.0)
    rel_21_306 = gci_306["rel_change_21"]
    rel_21_360 = gci_360["rel_change_21"]
    gci_fine_306 = gci_306["gci_fine_rel"]
    gci_fine_360 = gci_360["gci_fine_rel"]
    gci_med_306 = gci_306["gci_med_rel"]
    gci_med_360 = gci_360["gci_med_rel"]
    # Conservative formal 2nd-order GCI (p=2, r=2) reported alongside observed superconvergent order
    gci_fine_p2_306 = 1.25 * rel_21_306 / (2.0**2 - 1.0)
    gci_fine_p2_360 = 1.25 * rel_21_360 / (2.0**2 - 1.0)
    med_extrap_err_306 = abs(gci_meshes_306[1]["force_mN"] - gci_306["f_extrap"]) / abs(gci_306["f_extrap"])
    med_extrap_err_360 = abs(gci_meshes_360[1]["force_mN"] - gci_360["f_extrap"]) / abs(gci_360["f_extrap"])

    # 5. Nonlinear Corneal Cap Sweep (IOP x CCT x E) + Curvature Sensitivity on verified 16x16x2 working mesh
    sweep_specs = [(cct, E_m, iop) for cct in (0.45, 0.55, 0.65) for E_m in (0.20, 0.30, 0.45) for iop in (10.0, 15.0, 20.0, 25.0)]
    curv_specs = [7.40, 7.80, 8.20]
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        sw_futs = [
            ex.submit(solve_applanation_to_target_radius, 1.53, 7.80, cct, iop, E_m, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 0.002, 5, 1)
            for (cct, E_m, iop) in sweep_specs
        ]
        cv_futs = [
            ex.submit(solve_applanation_to_target_radius, 1.53, r_ant, 0.55, 15.0, 0.30, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 0.002, 5, 1)
            for r_ant in curv_specs
        ]
        sweep_rows = []
        for (cct, E_m, iop), f in zip(sweep_specs, sw_futs):
            rm = track_rc(f.result(), 1.53)
            sweep_rows.append({
                "cct_mm": cct,
                "E_mpa": E_m,
                "iop_mmHg": iop,
                "mesh": f"{WORK_NC}x{WORK_NC}x{WORK_NT}",
                "force_mN": rm["force_mN"],
                "r_c_mm": rm["contact_radius_mm"],
                "structural_bias_mN": rm["force_mN"] - iop * A_306_MN_PER_MMHG,
            })
        curv_rows = []
        for r_ant, f in zip(curv_specs, cv_futs):
            rm = track_rc(f.result(), 1.53)
            curv_rows.append({"r_ant_mm": r_ant, "mesh": f"{WORK_NC}x{WORK_NC}x{WORK_NT}", "force_mN": rm["force_mN"], "r_c_mm": rm["contact_radius_mm"], "structural_bias_mN": rm["force_mN"] - imbert_15})

    # 6. Iso-GAT Witness + 7. High-SNR Dual-Applanation Jacobian (tol_rel=1e-4, dP=+/-4 mmHg, dE=+/-0.08 MPa) on verified 16x16x2 mesh
    base_row = next(r for r in sweep_rows if r["cct_mm"] == 0.55 and r["E_mpa"] == 0.30 and r["iop_mmHg"] == 25.0)
    f_target = base_row["force_mN"]
    dP_half = 4.0   # 11.0 vs 19.0 mmHg (full span 8.0 mmHg)
    dE_half = 0.08  # 0.22 vs 0.38 MPa (full span 0.16 MPa)
    jac_specs = [
        ("f306_p_hi", 1.53, 15.0 + dP_half, 0.30),
        ("f306_p_lo", 1.53, 15.0 - dP_half, 0.30),
        ("f360_p_hi", 1.80, 15.0 + dP_half, 0.30),
        ("f360_p_lo", 1.80, 15.0 - dP_half, 0.30),
        ("f306_e_hi", 1.53, 15.0, 0.30 + dE_half),
        ("f306_e_lo", 1.53, 15.0, 0.30 - dE_half),
        ("f360_e_hi", 1.80, 15.0, 0.30 + dE_half),
        ("f360_e_lo", 1.80, 15.0, 0.30 - dE_half),
    ]
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        f_iso_stiff = ex.submit(find_iso_gat_iop, f_target, 0.65, 0.45, 7.80, 4.0, 15.0, 0.06)
        f_iso_soft = ex.submit(find_iso_gat_iop, f_target, 0.45, 0.20, 7.80, 25.0, 42.0, 0.06)
        jac_futs = {
            name: (r_t, ex.submit(solve_applanation_to_target_radius, r_t, 7.80, 0.55, iop, E_m, 0.45, WORK_NC, WORK_NC, WORK_NT, True, 1e-4, 8, 1))
            for (name, r_t, iop, E_m) in jac_specs
        }
        iso_stiff_thick = f_iso_stiff.result()
        iso_soft_thin = f_iso_soft.result()
        contact_rel_errs.append(abs(iso_stiff_thick["contact_radius_mm"] - 1.53) / 1.53)
        contact_rel_errs.append(abs(iso_soft_thin["contact_radius_mm"] - 1.53) / 1.53)
        jac_runs = {}
        for name, (r_t, fut) in jac_futs.items():
            res_j = track_rc(fut.result(), r_t)
            jac_runs[name] = {
                "target_r_mm": r_t,
                "r_c_mm": res_j["contact_radius_mm"],
                "r_c_abs_err_mm": abs(res_j["contact_radius_mm"] - r_t),
                "r_c_rel_err": abs(res_j["contact_radius_mm"] - r_t) / r_t,
                "force_mN": res_j["force_mN"],
            }

    iso_iop_span = iso_soft_thin["iop_mmHg"] - iso_stiff_thick["iop_mmHg"]
    iso_force_diff = max(abs(iso_stiff_thick["force_mN"] - f_target), abs(iso_soft_thin["force_mN"] - f_target))

    # Central finite-difference Jacobian + conservative worst-case bracketing uncertainty propagation!
    # Conservative force-radius sensitivity ceiling: 80 mN/mm (exceeds empirical ~34 mN/mm at 3.06 mm and ~45 mN/mm at 3.60 mm)
    DF_DR_CONSERVATIVE_MN_PER_MM = 80.0
    def df_err(name: str) -> float:
        return DF_DR_CONSERVATIVE_MN_PER_MM * jac_runs[name]["r_c_abs_err_mm"]

    a1_fe = (jac_runs["f306_p_hi"]["force_mN"] - jac_runs["f306_p_lo"]["force_mN"]) / (2.0 * dP_half)
    a2_fe = (jac_runs["f360_p_hi"]["force_mN"] - jac_runs["f360_p_lo"]["force_mN"]) / (2.0 * dP_half)
    c1_fe = (jac_runs["f306_e_hi"]["force_mN"] - jac_runs["f306_e_lo"]["force_mN"]) / (2.0 * dE_half)
    c2_fe = (jac_runs["f360_e_hi"]["force_mN"] - jac_runs["f360_e_lo"]["force_mN"]) / (2.0 * dE_half)

    da1 = (df_err("f306_p_hi") + df_err("f306_p_lo")) / (2.0 * dP_half)
    da2 = (df_err("f360_p_hi") + df_err("f360_p_lo")) / (2.0 * dP_half)
    dc1 = (df_err("f306_e_hi") + df_err("f306_e_lo")) / (2.0 * dE_half)
    dc2 = (df_err("f360_e_hi") + df_err("f360_e_lo")) / (2.0 * dE_half)

    det_fe = a1_fe * c2_fe - a2_fe * c1_fe
    det_uncert = abs(c2_fe) * da1 + abs(a1_fe) * dc2 + abs(c1_fe) * da2 + abs(a2_fe) * dc1 + da1 * dc2 + da2 * dc1
    det_snr = abs(det_fe) / max(det_uncert, 1e-12)
    jac_max_rc_rel_err = max(v["r_c_rel_err"] for v in jac_runs.values())

    noise_amp_mmHg_per_mN = (abs(c2_fe) + abs(c1_fe)) / abs(det_fe)
    noise_amp_lo = max(0.0, (abs(c2_fe) + abs(c1_fe) - dc1 - dc2) / (abs(det_fe) + det_uncert))
    noise_amp_hi = (abs(c2_fe) + abs(c1_fe) + dc1 + dc2) / max(abs(det_fe) - det_uncert, 1e-12)

    # 8. Independent JAX vs Exact Rational Synthetic Arithmetic Verification
    a_r = Fraction(98047, 100000)
    b_lo_r, b_hi_r, eps_r, F_r = Fraction(5, 1), Fraction(18, 1), Fraction(1, 2), Fraction(26, 1)
    lo_ex = float((F_r - b_hi_r - eps_r) / a_r)
    hi_ex = float((F_r - b_lo_r + eps_r) / a_r)
    lo_j, hi_j, mid_j, hw_j = jax_single_interval(float(a_r), float(b_lo_r), float(b_hi_r), float(eps_r), float(F_r))
    jax_int_err = max(abs(lo_j - lo_ex), abs(hi_j - hi_ex))

    a1r, a2r, c1r, c2r = Fraction(1, 1), Fraction(7, 5), Fraction(30, 1), Fraction(50, 1)
    Pr, Er = Fraction(16, 1), Fraction(3, 10)
    F1r = a1r * Pr + c1r * Er
    F2r = a2r * Pr + c2r * Er
    du_j = jax_dual_invert(float(a1r), float(a2r), float(c1r), float(c2r), float(F1r), float(F2r), 0.25, 0.25)
    jax_dual_err = abs(du_j["P_hat"] - float(Pr))

    f_45 = next(r["force_mN"] for r in sweep_rows if r["cct_mm"] == 0.45 and r["E_mpa"] == 0.30 and r["iop_mmHg"] == 15.0)
    f_65 = next(r["force_mN"] for r in sweep_rows if r["cct_mm"] == 0.65 and r["E_mpa"] == 0.30 and r["iop_mmHg"] == 15.0)
    cct_slope_mmHg_per_100um = ((f_65 - f_45) / 2.0) / A_306_MN_PER_MMHG
    max_contact_rel_err = max(contact_rel_errs)

    # 9. Publication Figures
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3), dpi=200)
    for (cct, E_m, col, lbl) in [
        (0.45, 0.20, "#2b6cb0", "Soft/Thin (CCT=450 µm, E=0.20 MPa)"),
        (0.55, 0.30, "#2f855a", "Nominal (CCT=550 µm, E=0.30 MPa)"),
        (0.65, 0.45, "#c53030", "Stiff/Thick (CCT=650 µm, E=0.45 MPa)"),
    ]:
        pts = sorted([r for r in sweep_rows if r["cct_mm"] == cct and r["E_mpa"] == E_m], key=lambda x: x["iop_mmHg"])
        axes[0].plot([p["iop_mmHg"] for p in pts], [p["force_mN"] for p in pts], "o-", color=col, linewidth=2.0, label=lbl)
    stiff_10 = next(r for r in sweep_rows if r["cct_mm"] == 0.65 and r["E_mpa"] == 0.45 and r["iop_mmHg"] == 10.0)
    soft_25 = next(r for r in sweep_rows if r["cct_mm"] == 0.45 and r["E_mpa"] == 0.20 and r["iop_mmHg"] == 25.0)
    axes[0].plot([iso_stiff_thick["iop_mmHg"], 10.0], [iso_stiff_thick["force_mN"], stiff_10["force_mN"]], "--", color="#c53030", linewidth=1.4, alpha=0.8)
    axes[0].plot([25.0, iso_soft_thin["iop_mmHg"]], [soft_25["force_mN"], iso_soft_thin["force_mN"]], "--", color="#2b6cb0", linewidth=1.4, alpha=0.8)
    iops_line = np.linspace(8, 37, 60)
    axes[0].plot(iops_line, iops_line * A_306_MN_PER_MMHG, "k--", linewidth=1.3, label="Imbert-Fick membrane (A·P)")
    axes[0].axhline(f_target, color="#805ad5", linestyle=":", linewidth=1.5, label=f"Iso-GAT F = {f_target:.1f} mN")
    axes[0].plot(
        [iso_stiff_thick["iop_mmHg"], 25.0, iso_soft_thin["iop_mmHg"]],
        [iso_stiff_thick["force_mN"], f_target, iso_soft_thin["force_mN"]],
        "D", color="#805ad5", markersize=7, zorder=5,
    )
    axes[0].set_xlabel("True Intraocular Pressure P (mmHg)")
    axes[0].set_ylabel("Dry Applanation Force F at 3.06 mm (mN)")
    axes[0].set_title("A. Nonlinear Iso-GAT Ambiguity (16×16×2 CAX8 Mesh)")
    axes[0].legend(frameon=False, fontsize=7.5)
    axes[0].grid(alpha=0.25)

    for E_m, col, mk in [(0.20, "#2b6cb0", "o"), (0.30, "#2f855a", "s"), (0.45, "#c53030", "^")]:
        pts = sorted([r for r in sweep_rows if r["E_mpa"] == E_m and r["iop_mmHg"] == 15.0], key=lambda x: x["cct_mm"])
        axes[1].plot([p["cct_mm"] * 1000 for p in pts], [p["structural_bias_mN"] for p in pts], marker=mk, color=col, linewidth=2.0, label=f"E = {E_m:.2f} MPa")
    axes[1].set_xlabel("Central Corneal Thickness CCT (µm)")
    axes[1].set_ylabel("Dry Structural Bending Bias F_dry − A·P (mN)")
    axes[1].set_title("B. Corneal Structural Bias at IOP = 15 mmHg (3.06 mm)")
    axes[1].legend(frameon=False, fontsize=8.5)
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_p02_iso_gat.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.1), dpi=200)
    hs = [1.0 / m["ne_contact"] for m in gci_meshes_306]
    axes[0].plot(hs, [m["force_mN"] for m in gci_meshes_306], "o-", color="#16324f", linewidth=2.0, label="3.06 mm (8×1 → 16×2 → 32×4)")
    axes[0].plot(hs, [m["force_mN"] for m in gci_meshes_360], "s-", color="#c47f17", linewidth=2.0, label="3.60 mm (8×1 → 16×2 → 32×4)")
    axes[0].invert_xaxis()
    axes[0].set_xlabel("Characteristic Contact Mesh Size h (1 / N_contact, r = 2.0)")
    axes[0].set_ylabel("Dry Applanation Reaction Force (mN)")
    axes[0].set_title("A. Uniform r = 2.0 CalculiX CAX8 3-Mesh Refinement")
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].grid(alpha=0.25)

    eps_vals = np.linspace(0.05, 1.0, 50)
    axes[1].plot(eps_vals, eps_vals * (1.0 / A_306_MN_PER_MMHG), "k--", linewidth=1.6, label="Single-reading geometric sensitivity (1.02 mmHg/mN)")
    axes[1].fill_between(eps_vals, eps_vals * noise_amp_lo, eps_vals * noise_amp_hi, color="#c53030", alpha=0.18, label="Bracketing uncertainty band")
    axes[1].plot(eps_vals, eps_vals * noise_amp_mmHg_per_mN, color="#c53030", linewidth=2.2, label=f"Dual 3.06/3.60 mm worst-case ({noise_amp_mmHg_per_mN:.2f} mmHg/mN)")
    axes[1].set_xlabel("Per-Reading Force Measurement Error ε (mN)")
    axes[1].set_ylabel("Worst-Case IOP Recovery Error |ΔP| (mmHg)")
    axes[1].set_title("B. Local Dual-Applanation Noise Amplification")
    axes[1].legend(frameon=False, fontsize=7.6)
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_dir / "fig2_p02_gci_dual.png", dpi=200)
    plt.close(fig)

    # Gate checks strictly against frozen expected.json!
    checks = [
        {"check_id": "frozen_analytical_predictions", "metric": "max_abs_err", "value": frozen_analytic_err, "limit": tol["frozen_analytical_abs_err_max"], "passed": frozen_analytic_err <= tol["frozen_analytical_abs_err_max"]},
        {"check_id": "ccx_pressure_coupon", "metric": "rel_err", "value": coupon_rel_err, "limit": tol["coupon_rel_err_max"], "passed": coupon_rel_err <= tol["coupon_rel_err_max"]},
        {"check_id": "ccx_lame_sphere", "metric": "max_rel_err", "value": max(lame_in_err, lame_out_err), "limit": tol["lame_sphere_rel_err_max"], "passed": max(lame_in_err, lame_out_err) <= tol["lame_sphere_rel_err_max"]},
        {"check_id": "ccx_membrane_imbert_fick_limit", "metric": "rel_err", "value": membrane_rel_err, "limit": tol["membrane_limit_rel_err_max"], "passed": membrane_rel_err <= tol["membrane_limit_rel_err_max"]},
        {"check_id": "ccx_contact_radius_all_runs", "metric": "max_rel_err", "value": max_contact_rel_err, "limit": tol["contact_radius_rel_err_max"], "passed": max_contact_rel_err <= tol["contact_radius_rel_err_max"]},
        {"check_id": "ccx_jacobian_contact_radius_tight", "metric": "max_rel_err", "value": jac_max_rc_rel_err, "limit": tol["jacobian_contact_radius_rel_err_max"], "passed": jac_max_rc_rel_err <= tol["jacobian_contact_radius_rel_err_max"]},
        {"check_id": "ccx_dual_jacobian_det_resolved", "metric": "det_snr", "value": det_snr, "limit": tol["jacobian_det_snr_min"], "passed": (abs(det_fe) - det_uncert > 0.0) and (det_snr >= tol["jacobian_det_snr_min"])},
        {"check_id": "ccx_3mesh_gci_fine_306", "metric": "gci_fine_rel", "value": gci_fine_306, "limit": tol["gci_fine_rel_max"], "passed": gci_306["status"] == "converged" and gci_fine_306 <= tol["gci_fine_rel_max"] and gci_med_306 <= tol["gci_med_rel_max"]},
        {"check_id": "ccx_3mesh_gci_fine_360", "metric": "gci_fine_rel", "value": gci_fine_360, "limit": tol["gci_fine_rel_max"], "passed": gci_360["status"] == "converged" and gci_fine_360 <= tol["gci_fine_rel_max"] and gci_med_360 <= tol["gci_med_rel_max"]},
        {"check_id": "ccx_iso_gat_distinct_iop_witness", "metric": "iop_gap_mmHg", "value": iso_iop_span, "limit": tol["iso_gat_min_iop_gap_mmHg"], "passed": iso_iop_span >= tol["iso_gat_min_iop_gap_mmHg"] and iso_force_diff <= tol["iso_gat_force_match_mN_max"]},
        {"check_id": "jax_interval_and_dual_rational", "metric": "max_abs_err_mmHg", "value": max(jax_int_err, jax_dual_err), "limit": tol["jax_rational_abs_err_mmHg_max"], "passed": max(jax_int_err, jax_dual_err) <= tol["jax_rational_abs_err_mmHg_max"]},
    ]
    assert all(c["passed"] for c in checks), f"P02 gate check failed: {checks}"

    results = {
        "working_mesh": f"{WORK_NC}x{WORK_NC}x{WORK_NT} (64 CAX8 elements)",
        "goldmann_area_mm2": f"{AREA_306_MM2:.4f}",
        "goldmann_mmHg_per_mN": f"{1.0 / A_306_MN_PER_MMHG:.4f}",
        "imbert_fick_15_306_mN": f"{imbert_15:.2f}",
        "coupon_rel_err_pct": f"{coupon_rel_err * 100:.5f}",
        "lame_in_err_pct": f"{lame_in_err * 100:.5f}",
        "lame_out_err_pct": f"{lame_out_err * 100:.5f}",
        "membrane_force_mN": f"{r_mem['force_mN']:.2f}",
        "membrane_rel_err_pct": f"{membrane_rel_err * 100:.2f}",
        "max_contact_radius_rel_err_pct": f"{max_contact_rel_err * 100:.3f}",
        "jac_max_contact_radius_rel_err_pct": f"{jac_max_rc_rel_err * 100:.4f}",
        "mesh_306_coarse_mN": f"{gci_meshes_306[0]['force_mN']:.3f}",
        "mesh_306_med_mN": f"{gci_meshes_306[1]['force_mN']:.3f}",
        "mesh_306_fine_mN": f"{gci_meshes_306[2]['force_mN']:.3f}",
        "mesh_306_extrap_mN": f"{gci_306['f_extrap']:.3f}",
        "mesh_306_obs_order": f"{gci_306['observed_order']:.2f}",
        "mesh_306_asym_ratio": f"{gci_306['asymptotic_ratio']:.4f}",
        "mesh_306_rel21_pct": f"{rel_21_306 * 100:.3f}",
        "mesh_306_gci_status": gci_306["status"],
        "mesh_306_gci_pct": f"{gci_fine_306 * 100:.3f}",
        "mesh_306_gci_p2_pct": f"{gci_fine_p2_306 * 100:.3f}",
        "mesh_306_gci_med_pct": f"{gci_med_306 * 100:.3f}",
        "mesh_306_med_extrap_err_pct": f"{med_extrap_err_306 * 100:.3f}",
        "mesh_360_coarse_mN": f"{gci_meshes_360[0]['force_mN']:.3f}",
        "mesh_360_med_mN": f"{gci_meshes_360[1]['force_mN']:.3f}",
        "mesh_360_fine_mN": f"{gci_meshes_360[2]['force_mN']:.3f}",
        "mesh_360_extrap_mN": f"{gci_360['f_extrap']:.3f}",
        "mesh_360_obs_order": f"{gci_360['observed_order']:.2f}",
        "mesh_360_asym_ratio": f"{gci_360['asymptotic_ratio']:.4f}",
        "mesh_360_rel21_pct": f"{rel_21_360 * 100:.3f}",
        "mesh_360_gci_status": gci_360["status"],
        "mesh_360_gci_pct": f"{gci_fine_360 * 100:.3f}",
        "mesh_360_gci_p2_pct": f"{gci_fine_p2_360 * 100:.3f}",
        "mesh_360_gci_med_pct": f"{gci_med_360 * 100:.3f}",
        "mesh_360_med_extrap_err_pct": f"{med_extrap_err_360 * 100:.3f}",
        "iso_target_force_mN": f"{f_target:.2f}",
        "iso_stiff_thick_iop_mmHg": f"{iso_stiff_thick['iop_mmHg']:.2f}",
        "iso_stiff_thick_force_mN": f"{iso_stiff_thick['force_mN']:.2f}",
        "iso_soft_thin_iop_mmHg": f"{iso_soft_thin['iop_mmHg']:.2f}",
        "iso_soft_thin_force_mN": f"{iso_soft_thin['force_mN']:.2f}",
        "iso_force_diff_mN": f"{iso_force_diff:.4f}",
        "iso_iop_span_mmHg": f"{iso_iop_span:.2f}",
        "cct_slope_mmHg_per_100um": f"{cct_slope_mmHg_per_100um:.2f}",
        "curv_7p4_bias_mN": f"{curv_rows[0]['structural_bias_mN']:.2f}",
        "curv_7p8_bias_mN": f"{curv_rows[1]['structural_bias_mN']:.2f}",
        "curv_8p2_bias_mN": f"{curv_rows[2]['structural_bias_mN']:.2f}",
        "dual_a1_mN_per_mmHg": f"{a1_fe:.3f}",
        "dual_a2_mN_per_mmHg": f"{a2_fe:.3f}",
        "dual_c1_mN_per_MPa": f"{c1_fe:.2f}",
        "dual_c2_mN_per_MPa": f"{c2_fe:.2f}",
        "dual_det": f"{det_fe:.3f}",
        "dual_det_abs": f"{abs(det_fe):.3f}",
        "dual_det_uncert": f"{det_uncert:.3f}",
        "dual_det_snr": f"{det_snr:.1f}",
        "dual_noise_amp_mmHg_per_mN": f"{noise_amp_mmHg_per_mN:.2f}",
        "dual_noise_amp_lo": f"{noise_amp_lo:.2f}",
        "dual_noise_amp_hi": f"{noise_amp_hi:.2f}",
        "jax_max_rational_err_mmHg": f"{max(jax_int_err, jax_dual_err):.2e}",
        "fg_num_theorems": fg_summary["num_theorems"],
        "fg_num_axioms_audited": fg_summary["num_axioms_audited"],
        "core_p02_theorems": core_p02_theorems,
        "bridge_p02_theorems": bridge_p02_theorems,
        "checks": checks,
        "jacobian_runs": jac_runs,
        "sweep_rows": sweep_rows,
        "gci_306": gci_306,
        "gci_360": gci_360,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    exp_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/opt/formalgen-optics/workspace/projects/p02/expected.json")
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/opt/formalgen-optics/workspace/projects/p02/evidence")
    res = run_p02_study(exp_path, out_path)
    print("P02_STUDY_OK", json.dumps({k: v for k, v in res.items() if isinstance(v, (int, float, str))}))

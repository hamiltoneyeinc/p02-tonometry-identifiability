"""Sandboxed CalculiX runner and deterministic .dat output parser."""
from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from .dome import (
    append_applanation_steps,
    generate_corneal_applanation_deck,
)

SANDBOX_BIN = Path("/opt/formalgen-optics/bin/sandbox-sim.sh")
RUNS_DIR = Path("/opt/formalgen-optics/runs")


def run_ccx_sandboxed(job_id: str, deck_text: str, timeout_s: int = 300, threads: int = 1) -> dict[str, Any]:
    """Execute CalculiX strictly inside bwrap sandbox; return parsed .dat text & status."""
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"ccx_{job_id}_", dir=str(RUNS_DIR)) as tmp:
        tmp_path = Path(tmp)
        in_dir = tmp_path / "in"
        out_dir = tmp_path / "out"
        in_dir.mkdir()
        out_dir.mkdir()
        (in_dir / "job.inp").write_text(deck_text, encoding="utf-8")

        env = {"PATH": "/usr/bin:/bin", "FGO_TIMEOUT": str(timeout_s), "FGO_THREADS": str(threads)}
        proc = subprocess.run(
            [
                str(SANDBOX_BIN),
                job_id,
                str(in_dir),
                str(out_dir),
                "--",
                "bash",
                "-c",
                "cp /in/job.inp /out/job.inp && ccx job > /out/ccx.stdout 2> /out/ccx.stderr",
            ],
            env=env,
            capture_output=True,
            text=True,
        )
        stdout = (out_dir / "ccx.stdout").read_text(encoding="utf-8", errors="ignore") if (out_dir / "ccx.stdout").exists() else ""
        stderr = (out_dir / "ccx.stderr").read_text(encoding="utf-8", errors="ignore") if (out_dir / "ccx.stderr").exists() else ""
        dat_path = out_dir / "job.dat"
        dat_text = dat_path.read_text(encoding="utf-8", errors="ignore") if dat_path.exists() else ""
        finished = "Job finished" in stdout and proc.returncode == 0
        return {
            "finished": finished,
            "returncode": proc.returncode,
            "dat_text": dat_text,
            "stdout_tail": stdout[-1500:],
            "stderr_tail": stderr[-1500:],
        }


def parse_total_rf(dat_text: str, nset: str) -> list[tuple[float, float, float]]:
    """Parse all (time, rf_x, rf_y) total reaction force blocks for nset."""
    out: list[tuple[float, float, float]] = []
    pat = re.compile(
        rf"total force \(fx,fy,fz\) for set {re.escape(nset)} and time\s+([0-9.eE+-]+)\s*\n\s*([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)"
    )
    for m in pat.finditer(dat_text):
        out.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
    return out


def parse_displacements(dat_text: str, nset: str) -> list[tuple[float, dict[int, tuple[float, float]]]]:
    """Parse all (time, {nid: (ux, uy)}) displacement blocks for nset."""
    blocks: list[tuple[float, dict[int, tuple[float, float]]]] = []
    hdr_pat = re.compile(
        rf"displacements \(vx,vy,vz\) for set {re.escape(nset)} and time\s+([0-9.eE+-]+)"
    )
    lines = dat_text.splitlines()
    i = 0
    while i < len(lines):
        m = hdr_pat.search(lines[i])
        if m:
            t = float(m.group(1))
            i += 1
            disp: dict[int, tuple[float, float]] = {}
            while i < len(lines):
                s = lines[i].strip()
                if not s:
                    if disp:
                        break
                    i += 1
                    continue
                parts = s.split()
                if len(parts) == 4 and parts[0].isdigit():
                    disp[int(parts[0])] = (float(parts[1]), float(parts[2]))
                    i += 1
                else:
                    break
            blocks.append((t, disp))
        else:
            i += 1
    return blocks


def _contact_radius_from_u(
    ordered_nids: list[int],
    coords0: dict[int, tuple[float, float]],
    u_map: dict[int, tuple[float, float]],
    z_prism: float,
    gap_tol: float = 5.0e-4,
) -> float:
    """Compute projected anterior contact radius with sub-element linear crossing interpolation."""
    r_contact = 0.0
    r_prev = 0.0
    gap_prev = 0.0
    for nid in ordered_nids:
        r0, z0 = coords0[nid]
        ux, uy = u_map[nid]
        r_cur = r0 + ux
        z_cur = z0 + uy
        gap = z_prism - z_cur
        if gap <= gap_tol:
            r_contact = r_cur
            r_prev = r_cur
            gap_prev = gap
        else:
            if r_contact > 0.0 and gap > gap_prev:
                frac = (gap_tol - gap_prev) / (gap - gap_prev)
                r_contact = r_prev + max(0.0, min(1.0, frac)) * (r_cur - r_prev)
            break
    return r_contact


def _extract_ramp_frames(
    dat_text: str,
    meta: dict[str, Any],
    d_max: float,
    gap_tol: float = 5.0e-4,
) -> list[dict[str, float]]:
    """Extract (time, disp_mm, contact_radius_mm, force_mN, rf_y_raw_N) for every Step-2 frame."""
    rfs = parse_total_rf(dat_text, "PRISM_TOP")
    us = {round(t, 6): u for t, u in parse_displacements(dat_text, "CORNEA_OUT")}
    z_prism0 = meta["z_prism_bot_mm"]
    coords0 = meta["cornea_outer_coords"]
    ordered_nids = meta["cornea_outer_nids"]
    frames: list[dict[str, float]] = []
    for t, _, rf_y in rfs:
        u = us.get(round(t, 6))
        if u is None:
            continue
        # Step 1 ends at t=1.0; Step 2 ramps PRISM_TOP linearly from 0 at t=1.0 to -d_max at t=2.0
        frac = max(0.0, min(1.0, t - 1.0))
        disp_mm = frac * abs(d_max)
        z_prism = z_prism0 - disp_mm
        rc = _contact_radius_from_u(ordered_nids, coords0, u, z_prism, gap_tol=gap_tol)
        # Verified against pressure_coupon benchmark: CalculiX CAX8 expands to a 2-degree (1/180) wedge.
        frames.append({
            "time": t,
            "disp_mm": disp_mm,
            "contact_radius_mm": rc,
            "force_mN": abs(rf_y) * 180.0 * 1000.0,
            "rf_y_raw_N": rf_y,
            "z_prism_final_mm": z_prism,
        })
    return frames


def solve_applanation_to_target_radius(
    target_contact_radius_mm: float = 1.53,
    r_ant_mm: float = 7.80,
    cct_mm: float = 0.55,
    iop_mmHg: float = 15.0,
    E_mpa: float = 0.30,
    nu: float = 0.45,
    ne_contact: int = 16,
    ne_periph: int = 16,
    ne_thk: int = 3,
    nlgeom: bool = True,
    tol_rel: float = 0.005,
    max_iters: int = 4,
    threads: int = 1,
) -> dict[str, Any]:
    """Solve 2-step CalculiX applanation via 1-pass multi-increment ramp + exact equilibrium confirmation."""
    base_deck, meta = generate_corneal_applanation_deck(
        r_ant_mm=r_ant_mm,
        cct_mm=cct_mm,
        iop_mmHg=iop_mmHg,
        E_mpa=E_mpa,
        nu=nu,
        target_contact_radius_mm=target_contact_radius_mm,
        ne_contact=ne_contact,
        ne_periph=ne_periph,
        ne_thk=ne_thk,
        nlgeom=nlgeom,
    )
    z_prism0 = meta["z_prism_bot_mm"]
    coords0 = meta["cornea_outer_coords"]
    ordered_nids = meta["cornea_outer_nids"]

    def eval_single(disp_mm: float, tag: str, step2_inc: float = 0.25) -> dict[str, Any]:
        deck = append_applanation_steps(base_deck, meta["p_mpa"], disp_mm, nlgeom=nlgeom, step2_inc=step2_inc)
        res = run_ccx_sandboxed(tag, deck, threads=threads)
        if not res["finished"]:
            return {"finished": False, "disp_mm": disp_mm, "stderr": res["stderr_tail"]}
        rfs = parse_total_rf(res["dat_text"], "PRISM_TOP")
        us = parse_displacements(res["dat_text"], "CORNEA_OUT")
        if not rfs or len(us) < 2:
            return {"finished": False, "disp_mm": disp_mm, "stderr": "missing RF or U blocks"}
        _, _, rf_y = rfs[-1]
        _, u_final = us[-1]
        z_prism_final = z_prism0 - abs(disp_mm)
        r_contact = _contact_radius_from_u(ordered_nids, coords0, u_final, z_prism_final)
        return {
            "finished": True,
            "disp_mm": disp_mm,
            "rf_y_raw_N": rf_y,
            "force_mN": abs(rf_y) * 180.0 * 1000.0,
            "contact_radius_mm": r_contact,
            "z_prism_final_mm": z_prism_final,
        }

    # 1. Single multi-increment ramp guaranteed to sweep past target_contact_radius_mm
    gap0 = z_prism0 - r_ant_mm
    d_max = max(0.55, gap0 - 0.55 * meta["u_infl_est_mm"] + max(0.55, 4.0 * meta["sag_geom_mm"]))
    frames: list[dict[str, float]] = []
    for expand in range(3):
        deck = append_applanation_steps(base_deck, meta["p_mpa"], d_max, nlgeom=nlgeom, step2_inc=0.10)
        res = run_ccx_sandboxed(f"ramp{expand}", deck, threads=threads)
        if not res["finished"]:
            return {"finished": False, "disp_mm": d_max, "stderr": res["stderr_tail"]}
        frames = _extract_ramp_frames(res["dat_text"], meta, d_max)
        if frames and frames[-1]["contact_radius_mm"] >= target_contact_radius_mm:
            break
        d_max *= 1.45

    if not frames or frames[-1]["contact_radius_mm"] < target_contact_radius_mm:
        return {"finished": False, "disp_mm": d_max, "stderr": "ramp did not reach target contact radius"}

    # Bracket target_contact_radius_mm from ramp frames
    lo_f = {"disp_mm": 0.0, "contact_radius_mm": 0.0}
    hi_f = frames[-1]
    for f in frames:
        if f["contact_radius_mm"] <= target_contact_radius_mm:
            lo_f = f
        else:
            hi_f = f
            break

    # 2. Confirm at exact interpolated displacement (true converged equilibrium at t=2.0!)
    lo_d, lo_r = lo_f["disp_mm"], lo_f["contact_radius_mm"]
    hi_d, hi_r = hi_f["disp_mm"], hi_f["contact_radius_mm"]
    if hi_r > lo_r + 1e-9:
        alpha = max(0.05, min(0.95, (target_contact_radius_mm - lo_r) / (hi_r - lo_r)))
        d_star = lo_d + alpha * (hi_d - lo_d)
    else:
        d_star = 0.5 * (lo_d + hi_d)

    cur = eval_single(d_star, "conf0", step2_inc=0.34)
    if not cur["finished"]:
        cur = eval_single(d_star, "conf0_fine", step2_inc=0.10)
    if not cur["finished"]:
        return cur

    # 3. Optional fast secant polish if contact radius outside tol_rel
    for it in range(max_iters):
        if abs(cur["contact_radius_mm"] - target_contact_radius_mm) / target_contact_radius_mm <= tol_rel:
            break
        if cur["contact_radius_mm"] < target_contact_radius_mm:
            lo_d, lo_r = cur["disp_mm"], cur["contact_radius_mm"]
        else:
            hi_d, hi_r = cur["disp_mm"], cur["contact_radius_mm"]
        if hi_r > lo_r + 1e-9:
            alpha = max(0.10, min(0.90, (target_contact_radius_mm - lo_r) / (hi_r - lo_r)))
            d_mid = lo_d + alpha * (hi_d - lo_d)
        else:
            d_mid = 0.5 * (lo_d + hi_d)
        nxt = eval_single(d_mid, f"pol{it}", step2_inc=0.34)
        if not nxt["finished"]:
            break
        cur = nxt

    return cur

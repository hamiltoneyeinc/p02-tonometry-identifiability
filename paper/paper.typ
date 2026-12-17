// Compile from the repository root: typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
#import "opto_paper.typ": opto_paper, R, doi_link, toprule, midrule, bottomrule

#let data = json("../evidence/results.json")
#let expected = json("../evidence/expected.json")

// Gate limits come from the receipts. A missing or repeated gate aborts compilation.
#let gate(check_id) = {
  let hits = data.checks.filter(c => c.check_id == check_id)
  assert.eq(hits.len(), 1, message: "Gate not found exactly once in receipts: " + check_id)
  hits.first()
}
#let pct(x) = calc.round(100 * x, digits: 4)
#let pow10(x) = $10^(#int(calc.round(calc.log(x))))$
#let sci(value) = {
  let (mantissa, exponent) = value.split("e")
  $#mantissa times 10^(#int(exponent))$
}
#let signed(value) = value.replace("-", "−")

// Print the magnitude of a stored float with a fixed number of decimals.
#let fixed(x, digits) = {
  let unit = calc.pow(10, digits)
  let scaled = int(calc.round(calc.abs(x) * unit))
  let fraction = str(calc.rem(scaled, unit))
  str(calc.quo(scaled, unit)) + "." + "0" * (digits - fraction.len()) + fraction
}

// Values derived from the receipts.
#let noise_amp = float(R(data, "dual_noise_amp_mmHg_per_mN"))
#let half_mn_swing = fixed(0.5 * noise_amp, 2)
#let amp_ratio = fixed(noise_amp / float(R(data, "goldmann_mmHg_per_mN")), 1)
#let gci_med_bias = fixed(float(R(data, "mesh_306_med_mN")) - float(R(data, "imbert_fick_15_306_mN")), 2)
#let geometric_slope = fixed(expected.frozen_analytical_predictions.goldmann_mN_per_mmHg, 4)
#let base_row = data.sweep_rows.find(r => r.cct_mm == 0.55 and r.E_mpa == 0.3 and r.iop_mmHg == 15.0)
#let gci_working_p2(tag) = {
  let g = data.at("gci_" + tag)
  fixed(100 * 1.25 * (g.f_coarse - g.f_medium) / g.f_medium / 3, 2)
}
#let gci_base_mN = fixed(float(R(data, "mesh_306_med_mN")) * float(R(data, "mesh_306_gci_med_pct")) / 100, 3)
#let gci_extrap_mN = fixed(float(R(data, "iso_target_force_mN")) * float(R(data, "mesh_306_gci_med_pct")) / 100, 2)

// The stored Jacobian forces must reproduce the headline determinant.
#let slope(name, half_step) = {
  let runs = data.jacobian_runs
  (runs.at(name + "_hi").force_mN - runs.at(name + "_lo").force_mN) / (2 * half_step)
}
#let (a1, a2) = (slope("f306_p", 4.0), slope("f360_p", 4.0))
#let (c1, c2) = (slope("f306_e", 0.08), slope("f360_e", 0.08))
#let det = a1 * c2 - a2 * c1
#assert.eq(fixed(det, 3), R(data, "dual_det_abs"))
#assert(det < 0)
#let common_mode = fixed((c2 - c1) / det, 2)
// Largest equal relative error in all four sensitivities that cannot change the determinant sign, rounded down.
#let product_ratio = calc.sqrt((a2 * c1) / (a1 * c2))
#let sign_margin = calc.floor(1000 * (product_ratio - 1) / (product_ratio + 1)) / 10

// Theorem counts come from the Lean sources and must match the receipts. All numerical gates must pass.
#let count_lines(path, prefix) = read(path).matches(regex("(?m)^" + prefix + " ")).len()
#assert.eq(count_lines("../lean/FormalGenP02Certificate.lean", "theorem"), data.fg_num_theorems)
#assert.eq(count_lines("../lean/FormalGenP02Certificate.lean", "#print axioms"), data.fg_num_axioms_audited)
#assert.eq(count_lines("../lean/OptoFormalCore/Identifiability.lean", "theorem"), data.core_p02_theorems)
#assert.eq(count_lines("../lean/Projects/P02.lean", "theorem"), data.bridge_p02_theorems)
#assert(data.checks.all(c => c.passed))

#show: opto_paper.with(
  title: "Formal Identifiability Bounds and Nonlinear Finite-Element Ambiguity Analysis for Goldmann Applanation Tonometry",
  running_title: "Identifiability Bounds for Goldmann Applanation Tonometry",
  subtitle: [Machine-Checked Single- and Dual-Applanation Theorems Coupled with Nonlinear Axisymmetric Corneal-Cap Simulations],
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon, Florida, USA",),
  orcid: "0009-0007-5367-8615",
  email: "christopherhamiltonresearch@gmail.com",
  date: "December 17, 2026 (v1.1.0; first released December 9, 2026)",
  doi: "10.5281/zenodo.25330970",
  concept_doi: "10.5281/zenodo.25052792",
  keywords: (
    "Goldmann applanation tonometry",
    "intraocular pressure",
    "glaucoma",
    "corneal biomechanics",
    "identifiability",
    "Lean 4",
    "FormalGen",
    "finite-element modeling",
  ),
  abstract: [
    Goldmann applanation tonometry infers intraocular pressure (IOP) from one contact force, but corneal stiffness and tear-meniscus traction also contribute to that force. We ask when static force readings determine the true IOP. Machine-checked proofs in Lean 4 give the exact interval of pressures compatible with one reading, the best estimator on that interval, and a bound on error propagation when readings at two contact diameters are combined. They also show that two readings cannot identify IOP when a second independent and unconstrained nuisance acts. We couple these theorems to nonlinear finite-element simulations of a dry, isotropic, clamped corneal cap. A stiff, thick cap at #R(data, "iso_stiff_thick_iop_mmHg")~mmHg and a soft, thin cap at #R(data, "iso_soft_thin_iop_mmHg")~mmHg need nearly the same force (about #R(data, "iso_target_force_mN")~mN) to reach the 3.06 mm diameter. Adding a reading at 3.60 mm separates pressure from stiffness in the local linear model. However, worst-case sensitivity to force error rises by a factor of #amp_ratio, to #R(data, "dual_noise_amp_mmHg_per_mN")~mmHg/mN, so errors of 0.5 mN per reading can shift the recovered IOP by up to #half_mn_swing~mmHg. The dry model overstates corneal resistance, and the #R(data, "iso_iop_span_mmHg")~mmHg span between the two extreme caps is not a typical clinical error. The study gives no patient-specific IOP correction formula. Clinical translation requires pressure-controlled phantom tests or paired in-vivo manometry.
  ],
)

= Introduction

Goldmann applanation tonometry (GAT) @goldmann1957 remains the clinical reference standard for intraocular pressure (IOP) in glaucoma care. The instrument measures one net force at a fixed 3.06 mm contact diameter. Manometric studies @ehlers1975, error analyses and meta-analyses @whitacre1993 @doughty2000, and shell or finite-element models @orssengo1999 @liu2005 show that this force also depends on central corneal thickness (CCT), corneal curvature, stromal elastic modulus, and tear-meniscus traction.

Correcting the reading for thickness alone has not solved the problem. In the Ocular Hypertension Treatment Study (OHTS), adjusting GAT readings with published CCT formulas did not improve prediction models for primary open-angle glaucoma, even though thin CCT remained an independent risk factor @brandt2012. This finding supports the clinical consensus against routine additive CCT correction tables.

Newer instruments leave the static force balance. Dynamic contour tonometry (DCT) matches the corneal contour around an embedded pressure sensor @kaufmann2004. The Ocular Response Analyzer (ORA) @luce2005 and the Corvis ST @joda2016 use time-resolved responses to an air puff to report corrected pressures (IOPcc and bIOP). Their inverse problems differ from the one studied here.

Within static applanation, a gap separates _forward modeling_ from _inverse identifiability_. Forward models predict the force when IOP and corneal properties are known. Identifiability asks whether force readings alone determine the true IOP. At the 3.06 mm diameter, the projected area is $A = pi (1.53 "mm")^2 approx$ #R(data, "goldmann_area_mm2")~mm². Pressure therefore contributes about #geometric_slope~mN/mmHg, and 1 mN of unmeasured force shifts the inferred IOP by #R(data, "goldmann_mmHg_per_mN")~mmHg. Corneal resistance raises the inferred value, whereas tear-meniscus traction lowers it.

We formalize the static inverse problem for one and two readings in Lean 4 and couple the theorems to an independent nonlinear finite-element study. @fig:ambiguity previews the main numerical result. Very different pressures can require almost the same contact force when corneal thickness and stiffness are unknown.

#figure(
  image("figures/fig1_equal_force.pdf", width: 100%),
  caption: [Simulated force for a dry, isotropic, clamped corneal cap. (a) Force at 3.06 mm against true IOP for a stiff, thick cap (650 µm, 0.45 MPa), a nominal cap (550 µm, 0.30 MPa), and a soft, thin cap (450 µm, 0.20 MPa). Diamonds mark three solutions near #R(data, "iso_target_force_mN")~mN, at #R(data, "iso_stiff_thick_iop_mmHg"), 25.00, and #R(data, "iso_soft_thin_iop_mmHg")~mmHg. The outer two pressures span #R(data, "iso_iop_span_mmHg")~mmHg. Dashed segments join them to the sweep, which covers 10 to 25 mmHg. The dash-dotted line is the force from pressure alone, $A dot P$. (b) Structural bias, the dry force minus $A dot P$, against central corneal thickness at 15 mmHg. Colors encode the modulus in both panels. The model omits tear-meniscus traction, so these forces are not Goldmann dial readings.],
) <fig:ambiguity>

= Identifiability Theorems

== Force-Balance Encoding

The two-reading model maps true pressure $P$ and an effective corneal stiffness $eta$ to two contact forces. Cramer's rule then recovers the pressure:

$ F_1 = A_1 P + c_1 eta, quad F_2 = A_2 P + c_2 eta, quad
  hat(P) = (c_2 F_1 - c_1 F_2) / Delta, quad Delta = A_1 c_2 - A_2 c_1. $

All quantities use SI units (Pa, N, and m²). FormalGen @marom2026 compiles chains of physical maps into Lean 4 proofs and audits their axioms. Its encoding requires $Delta > 0$, which for positive areas means $c_1 \/ A_1 < c_2 \/ A_2$ (in the numerical example below, this corresponds to listing the larger 3.60 mm diameter as reading 1). The library theorem used below needs only $Delta != 0$.

Unmodified upstream FormalGen (commit `84c9d2a5`, Apache-2.0) accepts this model under Lean 4.12.0. The emitted artifact contains #R(data, "fg_num_theorems") theorems and audits the axioms of #R(data, "fg_num_axioms_audited") declarations, with no `sorry` and only the standard axioms `propext`, `Classical.choice`, and `Quot.sound`. These theorems cover definedness, domain preservation, nonempty domains, unit consistency, and equality with a frozen reference formula. They do not bound any clinical error.

The companion module `Projects.P02` imports the emitted artifact through a namespace wrapper whose text transformation is checked by SHA-256. It proves #R(data, "bridge_p02_theorems") further theorems. Two bridges apply the shared library to FormalGen's emitted objects. One proves exact noiseless recovery on `Candidate` and `map_0`, and the other bounds the recovery error when noise is added to `map_0`. The remaining two are corollaries on real-valued inputs, proved directly from the force equations.

== Core Results

The shared library `OptoFormalCore` supplies #R(data, "core_p02_theorems") identifiability theorems. @tbl:theorems states these theorems with the four companion results. In the single-reading model, $a > 0$ is the pressure sensitivity, $b$ is the unmeasured corneal and tear bias, and $e$ is the reading error.

#figure(
  table(
    columns: (2.35in, 1fr),
    align: left + top,
    toprule,
    table.header([*Lean theorem*], [*Proved statement*]),
    midrule,
    [`goldmann_area_bounds` \ `goldmann_mmHg_per_mN_bounds`],
    [From Mathlib bounds on $pi$, $7.3541 < A < 7.3542$ mm² and $1.0199 < 1000\/(A C) < 1.0200$ mmHg/mN. Lean uses $C = 133.3224$ Pa/mmHg. The numerical code uses the more precise 133.322387415 Pa/mmHg, which agrees within a relative difference of $10^(-7)$.],
    [`single_applanation_sharp_interval`],
    [For $F = a P + b + e$ with $b_- <= b <= b_+$ and $abs(e) <= epsilon$, the set of compatible pressures is exactly $[(F - b_+ - epsilon)\/a, (F - b_- + epsilon)\/a]$.],
    [`midpoint_minimax_optimal`],
    [The midpoint of an interval is the unique estimate that minimizes the worst-case error. For the interval above, that error is $(b_+ - b_- + 2 epsilon)\/(2 a)$.],
    [`equal_force_distinct_iop`],
    [Whenever $b_- < b_+$ or $epsilon > 0$, two distinct pressures $P_1 != P_2$ are compatible with the same force $F$.],
    [`dual_applanation_recovery_and_bound` \ `bridge_p02_candidate_matches_cramer` \ `bridge_p02_noisy_perturbation_bound`],
    [If $Delta = a_1 c_2 - a_2 c_1 != 0$, then $hat(P) - P = (c_2 e_1 - c_1 e_2)\/Delta$ and $abs(hat(P) - P) <= (abs(c_2) abs(e_1) + abs(c_1) abs(e_2))\/abs(Delta)$. The bridges transfer noiseless recovery and the error bound to FormalGen's emitted objects.],
    [`dual_applanation_singular_failure`],
    [If $Delta = 0$ and $(a_1, a_2) != (0, 0)$, distinct pressures can produce identical force pairs if and only if $(c_1, c_2) != (0, 0)$.],
    [`linear_row_space_unidentifiable`],
    [For $F = P a + B theta$ with any number of readings and nuisances, if $a in "im"(B)$ then every pressure shares its readings with a different pressure.],
    [`corollary_two_readings_` \ #h(1em)`two_nuisances_unidentifiable`],
    [With stiffness $eta$ and a second nuisance $t$ of sensitivity $(s_1, s_2)$, two readings cannot identify $P$ when $c_1 s_2 != c_2 s_1$ and both nuisance ranges are unconstrained.],
    [`corollary_two_readings_` \ #h(1em)`bounded_nuisance_bias`],
    [If $Delta != 0$ and $t_- <= t <= t_+$, then $hat(P) - P = kappa t$ with $kappa = (c_2 s_1 - c_1 s_2)\/Delta$. The estimate lies within $abs(kappa)(t_+ - t_-)\/2$ of $P + kappa (t_- + t_+)\/2$.],
    bottomrule,
  ),
  caption: [Machine-checked identifiability theorems for static applanation (Lean 4.12.0). Names that begin with `bridge` or `corollary` belong to the companion module, and all others belong to the shared library. Every proof uses standard axioms only and contains no `sorry`.],
) <tbl:theorems>

For a single reading, ambiguity is therefore not a defect of one estimator. Any spread in the unmeasured bias leaves an interval of pressures that the force cannot separate, and the midpoint only minimizes the worst case. For two readings, $Delta != 0$ is sufficient to recover $P$ when stiffness is the only nuisance. When $Delta = 0$ and at least one pressure sensitivity is nonzero, recovery fails exactly when stiffness affects at least one of the readings.

A second nuisance such as tear-meniscus traction changes this conclusion. If its range is bounded and stiffness is unconstrained, the compatible pressures form an interval of width $abs(kappa)(t_+ - t_-)$. Lean proves the bias identity and the containment in the last row of @tbl:theorems. That every point of the interval is attained follows by elementary algebra but is not formalized. The width vanishes only when $(s_1, s_2)$ is collinear with $(c_1, c_2)$ or when $t$ is known exactly.

= Finite-Element Study

== Corneal Cap Model

All simulations use CalculiX 2.21 @dhondt2004 with 8-node serendipity quadratic axisymmetric solid elements (CAX8), and all corneal-cap contact simulations enable geometric nonlinearity (`*STEP, NLGEOM`). Because CalculiX expands CAX8 elements to a 2° (1/180) axisymmetric wedge, full-circle axial forces are obtained by multiplying the wedge reaction force by 180 ($180 times "RF"_y$). The cornea is modeled as an isotropic, linear-elastic unloaded spherical cap with anterior radius $R_0 = 7.80$ mm and Poisson's ratio 0.45, clamped at a 55° half-angle. Step 1 inflates the cap to the true IOP. Step 2 presses a flat prism against it through frictionless, unilateral, surface-to-surface contact. The prism is modeled as glass (70 GPa), which is effectively rigid beside the cornea, and contact pressure follows a linear penalty law.

Each run brackets the prism displacement (with optional secant polish) until the projected contact radius reaches its target, 1.53 mm for the 3.06 mm diameter or 1.80 mm for the 3.60 mm diameter. The contact edge is the interpolated point where the gap reaches 0.5 µm. Across all sweep runs, the largest relative radius error is #R(data, "max_contact_radius_rel_err_pct")% (gate #pct(gate("ccx_contact_radius_all_runs").limit)%).

The sweep covers #data.sweep_rows.len() combinations of CCT (450, 550, and 650 µm), modulus $E$ (0.20, 0.30, and 0.45 MPa), and true IOP (10, 15, 20, and 25 mmHg). The moduli are chosen to represent published corneal estimates @orssengo1999 @liu2005. The nominal cap has a CCT of 550 µm and $E = 0.30$ MPa.

== Benchmarks and Convergence

@tbl:benchmarks compares the solver with closed-form references. The pressure coupon and the Lamé hemisphere are linear static problems that test the elements, loads, and force extraction. Only the thin-membrane case exercises the nonlinear contact path used for the cornea. It approaches the Imbert-Fick force $A dot P$ within #R(data, "membrane_rel_err_pct")%.

#figure(
  table(
    columns: (1.5fr, 1.15fr, 1.05fr, 1fr),
    align: left + top,
    toprule,
    table.header([*Check*], [*Computed quantity*], [*Reference*], [*Error (gate)*]),
    midrule,
    [Flat pressure coupon \ ($R = 1.53$ mm)],
    [Full-circle reaction force ($180 times "RF"_y$)],
    [$p pi R^2$],
    [#R(data, "coupon_rel_err_pct")% (#pct(gate("ccx_pressure_coupon").limit)%)],
    [Thick-walled hemisphere],
    [Apex displacement, inner and outer surface],
    [Lamé solution],
    [#R(data, "lame_in_err_pct")% and \ #R(data, "lame_out_err_pct")% (#pct(gate("ccx_lame_sphere").limit)%)],
    [Thin membrane \ (50 µm, $E = 2.0$ MPa)],
    [#R(data, "membrane_force_mN")~mN],
    [$A dot P =$ #R(data, "imbert_fick_15_306_mN")~mN],
    [#R(data, "membrane_rel_err_pct")% (#pct(gate("ccx_membrane_imbert_fick_limit").limit)%)],
    [JAX float64 arithmetic, synthetic inputs],
    [Interval endpoints and $hat(P)$],
    [Exact rational values],
    [#sci(R(data, "jax_max_rational_err_mmHg"))~mmHg \ (#pow10(gate("jax_interval_and_dual_rational").limit)~mmHg)],
    bottomrule,
  ),
  caption: [Analytical checks of the numerical tools. The first three rows test CalculiX. The last row tests only the arithmetic of the interval and Cramer formulas and contains no corneal mechanics. The membrane row is the only one that combines inflation, contact, and large deformation.],
) <tbl:benchmarks>

@tbl:mesh reports a three-mesh study of the nominal cap at 15 mmHg, following #cite(<celik2008>, form: "prose"). Each refinement doubles the number of elements in both directions, from 8×8×1 to 16×16×2 and 32×32×4. The notation gives the contact, peripheral, and thickness divisions, so the corneal meshes have 16, 64, and 256 elements. The force decreases monotonically toward its Richardson extrapolate at both diameters (@tbl:mesh).

#figure(
  table(
    columns: (1fr, 1.2in, 1.2in),
    align: (left, center, center),
    toprule,
    table.header([*Quantity*], [*3.06 mm*], [*3.60 mm*]),
    midrule,
    [Force, coarse mesh 8×8×1 (mN)], R(data, "mesh_306_coarse_mN"), R(data, "mesh_360_coarse_mN"),
    [Force, working mesh 16×16×2 (mN)], R(data, "mesh_306_med_mN"), R(data, "mesh_360_med_mN"),
    [Force, fine mesh 32×32×4 (mN)], R(data, "mesh_306_fine_mN"), R(data, "mesh_360_fine_mN"),
    [Richardson extrapolate (mN)], R(data, "mesh_306_extrap_mN"), R(data, "mesh_360_extrap_mN"),
    [Observed order], R(data, "mesh_306_obs_order"), R(data, "mesh_360_obs_order"),
    [Asymptotic ratio], R(data, "mesh_306_asym_ratio"), R(data, "mesh_360_asym_ratio"),
    [Working-to-fine force change (%)], R(data, "mesh_306_rel21_pct"), R(data, "mesh_360_rel21_pct"),
    [Working-mesh offset from extrapolate (%)], R(data, "mesh_306_med_extrap_err_pct"), R(data, "mesh_360_med_extrap_err_pct"),
    midrule,
    [Fine-mesh GCI, observed order (%)], R(data, "mesh_306_gci_pct"), R(data, "mesh_360_gci_pct"),
    [Fine-mesh GCI, order 2 (%)], R(data, "mesh_306_gci_p2_pct"), R(data, "mesh_360_gci_p2_pct"),
    [Working-mesh GCI, observed order (%)], R(data, "mesh_306_gci_med_pct"), R(data, "mesh_360_gci_med_pct"),
    [Working-mesh GCI, order 2 (%)], gci_working_p2("306"), gci_working_p2("360"),
    bottomrule,
  ),
  caption: [Three-mesh convergence of the dry contact force for the nominal cap (550 µm, 0.30 MPa, $R_0 = 7.80$ mm) at 15 mmHg. GCI is the grid convergence index, an estimate of discretization uncertainty. The #pct(gate("ccx_3mesh_gci_fine_306").limit)% gate applies to the observed-order indices. The order-2 rows are a more cautious reading, because the observed orders exceed the nominal order of the method.],
) <tbl:mesh>

Every sweep, curvature, equal-force, and Jacobian run uses the working mesh. Its observed-order GCI is #R(data, "mesh_306_gci_med_pct")% at 3.06 mm and #R(data, "mesh_360_gci_med_pct")% at 3.60 mm. If the order is fixed at 2, the index rises to #gci_working_p2("306")% and #gci_working_p2("360")%, and the second value lies slightly above the #pct(gate("ccx_3mesh_gci_fine_360").limit)% gate. The refinement changes only the cornea, while the prism keeps a fixed 8-element mesh.

= Simulation Results

== Equal-Force Corneas

The nominal cap at 25.00 mmHg requires #R(data, "iso_target_force_mN")~mN to reach the 3.06 mm diameter. We then use a secant/bisection search for the pressure at which the two extreme caps of the sweep need the same force, beyond the sweep range where necessary. The search accepts a force mismatch of 0.06 mN and a relative radius error of 0.2%. The stiff, thick cap (650 µm, 0.45 MPa) reaches #R(data, "iso_stiff_thick_force_mN")~mN at #R(data, "iso_stiff_thick_iop_mmHg")~mmHg. The soft, thin cap (450 µm, 0.20 MPa) reaches #R(data, "iso_soft_thin_force_mN")~mN at #R(data, "iso_soft_thin_iop_mmHg")~mmHg.

The maximum absolute deviation of either extreme cap from the #R(data, "iso_target_force_mN")~mN nominal target is approximately #R(data, "iso_force_diff_mN")~mN (under 0.027 mN), yet the pressures differ by #R(data, "iso_iop_span_mmHg")~mmHg. The span runs from below the typical normal range to marked ocular hypertension. This target match is tighter than the expected accuracy of either force. At the nominal 15 mmHg baseline, the working-mesh GCI (#R(data, "mesh_306_gci_med_pct")%) corresponds to #gci_base_mN~mN; conditionally extrapolating that relative percentage to #R(data, "iso_target_force_mN")~mN gives roughly #gci_extrap_mN~mN (under 0.3 mN), since neither extreme cap underwent mesh refinement. The 0.2% radius tolerance can add up to about 0.25 mN if force changes by at most 80 mN per millimeter of radius. Under that conditional extrapolation, each force effect corresponds to a fraction of 1 mmHg at the geometric sensitivity (#R(data, "goldmann_mmHg_per_mN")~mmHg/mN) and remains small beside the #R(data, "iso_iop_span_mmHg")~mmHg span.

The span describes two extreme modeled corneas at one force. It is neither a proved upper bound nor an expected patient-level error, and the dry isotropic cap inflates it by overstating corneal resistance. The caps also share an _unloaded_ radius. Inflation should steepen or flatten them differently, so keratometry of the loaded eye could partly separate the pair. We did not record the loaded curvatures and do not quantify this effect.

== Dry-Model Calibration

At 15 mmHg and $E = 0.30$ MPa, the dry force increases with thickness by the equivalent of #R(data, "cct_slope_mmHg_per_100um")~mmHg per 100 µm of CCT, converted with the geometric slope of #geometric_slope~mN/mmHg. The structural bias falls from #R(data, "curv_7p4_bias_mN")~mN at $R_0 = 7.4$ mm to #R(data, "curv_7p8_bias_mN")~mN at 7.8 mm and #R(data, "curv_8p2_bias_mN")~mN at 8.2 mm. Flatter corneas therefore need less additional force.

The nominal bias depends slightly on the radius tolerance. The sweep accepts a relative radius error of 0.2% and gives #fixed(base_row.force_mN, 3)~mN at a contact radius of #fixed(base_row.r_c_mm, 4)~mm. The convergence study requests 0.01% and gives #R(data, "mesh_306_med_mN")~mN. The corresponding biases are #R(data, "curv_7p8_bias_mN")~mN and #gci_med_bias~mN.

Both values are roughly triple the 4 to 5 mN tear-meniscus offset assumed in Goldmann's calibration @whitacre1993. The thickness slope also exceeds population cross-sectional averages @doughty2000 and lies near the upper end of manometric estimates @ehlers1975. Three physical reasons can explain the excess:

+ *Missing tear traction.* Goldmann's 3.06 mm calibration relies on capillary attraction between the prism and the tear film to offset corneal resistance. The model omits it.
+ *Isotropic stroma.* Human stroma is a lamellar, anisotropic tissue with a lower through-thickness shear modulus than an isotropic solid with $E = 0.30$ MPa and $nu = 0.45$. Real corneas therefore bend more easily relative to their membrane stiffness.
+ *Clamped limbus.* The fixed ring at 55° is stiffer than a compliant sclera.

The absolute force of #R(data, "iso_target_force_mN")~mN is thus a dry-model reference and not a Goldmann dial reading. The useful results are the algebraic limits and the relative sensitivity to corneal properties.

== Two-Reading Noise

A second reading at 3.60 mm helps only if pressure and stiffness affect the two readings in different proportions. Central differences around the nominal cap at 15 mmHg (±4.0 mmHg and ±0.08 MPa) give pressure sensitivities $a_1 =$ #R(data, "dual_a1_mN_per_mmHg") and $a_2 =$ #R(data, "dual_a2_mN_per_mmHg")~mN/mmHg. The first is slightly below the geometric value of #geometric_slope~mN/mmHg. The stiffness sensitivities are $c_1 =$ #R(data, "dual_c1_mN_per_MPa") and $c_2 =$ #R(data, "dual_c2_mN_per_MPa")~mN/MPa. Index 1 denotes 3.06 mm and index 2 denotes 3.60 mm.

From 3.06 to 3.60 mm, the pressure sensitivity grows by a factor of #fixed(a2 / a1, 2) and the stiffness sensitivity by only #fixed(c2 / c1, 2). The determinant is therefore nonzero, with $Delta = a_1 c_2 - a_2 c_1 =$ #signed(R(data, "dual_det"))~mN²/(mmHg·MPa). Listing the 3.60 mm reading first gives +#R(data, "dual_det_abs"), the sign that FormalGen's encoding requires. In SI units, all four sensitivities then lie inside the encoded parameter domain.

The eight Jacobian runs have a maximum relative radius error of #R(data, "jac_max_contact_radius_rel_err_pct")%. Propagating these errors with an assumed ceiling of 80 mN per millimeter of radius gives an uncertainty of ±#R(data, "dual_det_uncert") in $Delta$, a signal-to-noise ratio of #R(data, "dual_det_snr") (gate #gate("ccx_dual_jacobian_det_resolved").limit). This uncertainty covers contact-radius bracketing only. It excludes mesh and finite-difference truncation errors, because the Jacobian uses one mesh and one step size.

That exclusion matters because $Delta$ is a small difference between two large products, #fixed(a1 * c2, 2) and #fixed(a2 * c1, 2). Its sign is guaranteed only while the relative error of every sensitivity stays below about #sign_margin%.

#figure(
  image("figures/fig2_convergence_noise.pdf", width: 100%),
  caption: [Mesh convergence and the noise cost of a second reading, both for the nominal cap at 15 mmHg. (a) Dry force on three uniformly refined corneal meshes at the 3.06 and 3.60 mm diameters. Dashed lines mark the Richardson extrapolates. (b) Worst-case error of the recovered IOP when every force reading has the same error bound. One reading with the geometric sensitivity costs #R(data, "goldmann_mmHg_per_mN")~mmHg/mN and leaves the structural bias uncorrected. Two readings remove a linear stiffness effect but cost #R(data, "dual_noise_amp_mmHg_per_mN")~mmHg/mN. The shaded band (#R(data, "dual_noise_amp_lo") to #R(data, "dual_noise_amp_hi")~mmHg/mN) reflects contact-radius error only. The point marks a 0.5 mN bound.],
) <fig:noise>

@fig:noise(a) summarizes the three-mesh force convergence from @tbl:mesh, and @fig:noise(b) applies the error bound of `dual_applanation_recovery_and_bound` to the local Jacobian. Separating $P$ from $E$ raises the worst-case sensitivity by a factor of #amp_ratio, from #R(data, "goldmann_mmHg_per_mN") to #R(data, "dual_noise_amp_mmHg_per_mN")~mmHg/mN, with a bracketing band of #R(data, "dual_noise_amp_lo") to #R(data, "dual_noise_amp_hi")~mmHg/mN. A force or mires-endpoint error of ±0.5 mN per reading, equivalent to about 0.5 mmHg on a single reading, can shift the recovered IOP by up to ±#half_mn_swing~mmHg.

The worst case requires errors of opposite sign in the two readings. An equal offset in both readings costs only #common_mode~mmHg/mN. Tear-meniscus variation adds a separate error. By the bounded-nuisance corollary, any traction whose sensitivities are not collinear with $(c_1, c_2)$ leaves an interval of possible pressures, however small the reading noise.

= Scope and Limits

@tbl:scope separates what is proved, what is checked numerically, and what still needs bench or clinical validation.

#figure(
  table(
    columns: (1.35in, 1fr),
    align: left + top,
    toprule,
    table.header([*Evidence layer*], [*Scope and status in this study*]),
    midrule,
    [Mathematically proved \ (Lean 4.12.0)],
    [In `OptoFormalCore`: Goldmann area and sensitivity bounds, the exact single-reading interval, midpoint optimality, the two-reading error bound, singular failure, and the row-space condition. In `Projects.P02`: two bridges to FormalGen's emitted objects and two corollaries on a second nuisance. In the FormalGen artifact: definedness, domains, units, and reference equality. The results cover static force-balance estimators only. They do not cover DCT pressure sensing, ORA IOPcc, or Corvis ST bIOP.],
    [Numerically checked \ (CalculiX and JAX)],
    [Three analytical benchmarks and a three-mesh study at 15 mmHg. On the working mesh, an equal-force span of #R(data, "iso_iop_span_mmHg")~mmHg and a local Jacobian with $Delta =$ #signed(R(data, "dual_det")) ± #R(data, "dual_det_uncert")~mN²/(mmHg·MPa) (radius error only) and a noise cost of #R(data, "dual_noise_amp_mmHg_per_mN")~mmHg/mN. JAX checks the interval and Cramer arithmetic against exact rational values on synthetic inputs.],
    [Requires bench or clinical validation],
    [Collagen anisotropy, hyperelastic stiffening, viscoelastic hysteresis, scleral compliance, and live tear-meniscus traction, none of which the model contains. The unloaded radius $R_0$ is assumed and is not obtained from an inverse stress-free solution.],
    bottomrule,
  ),
  caption: [Separation of proved mathematics, numerical checks, and physical or clinical assumptions that this study does not validate.],
) <tbl:scope>

*No correction formula.* Neither the proofs nor the simulations provide a patient-specific clinical IOP correction. Real corneas are anisotropic, hyperelastic, and viscoelastic, with compliant scleral support and variable tear-meniscus traction. Physical translation requires pressure-controlled phantom tests or paired in-vivo manometry.

*Local linearization.* The Lean error bound is exact for a linear force balance. Applying it to finite-element derivatives is an approximation around one baseline state. The noise cost can differ for other corneas, pressures, or diameter pairs.

*Contact radius.* The reported radius errors measure how closely each run meets its own definition of the contact edge. They do not measure the physical accuracy of that edge. We did not vary the 0.5 µm gap threshold or the penalty stiffness. The released receipts store contact radii for the sweep and Jacobian runs, but not for the convergence, curvature, and equal-force runs.

*Gate history.* All #data.checks.len() numerical gates pass, and the #expected.frozen_analytical_predictions.len() stored analytical predictions match within #pow10(gate("frozen_analytical_predictions").limit). The gates were not preregistered. An internal adversarial review blocked an earlier run on four issues, after which we added the determinant, working-mesh, and order-2 checks and repeated the study. The review record is part of the release. The corrected run was replayed but not reviewed a second time.

= Conclusion and Discussion

One static applanation force cannot determine IOP while corneal stiffness is unknown, and no estimator can remove this limit. A second static reading trades bias for noise. It removes a linear stiffness effect but makes the result much more sensitive to small force errors. Keeping the worst-case error below 2 mmHg in this model requires each force to be accurate within about #fixed(2 / noise_amp, 2)~mN.

These results suggest where a two-diameter instrument would succeed or fail. Errors shared by both readings largely cancel, whereas independent errors in reading each endpoint do not. Automated endpoint detection may therefore matter more than absolute force calibration. Independent information about stiffness or tear traction would help more than repeated readings at the same two diameters, because repetition cannot remove an unknown that enters both readings.

The results also offer one possible explanation for the limited value of thickness correction. In the simulated sweep, varying the modulus at a fixed thickness changes the bias about as much as varying the thickness at a fixed modulus (@fig:ambiguity(b)). A correction based on thickness alone leaves that part of the interval unresolved.

The next step is a bench test. We propose a pressure-controlled silicone corneal phantom with a calibrated load cell, measured at both 3.06 and 3.60 mm over a range of known pressures. Such a test would measure the sensitivities directly, estimate independent and shared endpoint errors, and show whether the determinant stays resolved in a physical system. It should precede any clinical use.

= Disclosures and Availability

*Financial disclosures.* None. The author has no financial interest in any tonometer, biomechanical instrument, or commercial IOP correction algorithm.

*Availability.* Proofs, simulation code, and receipts are released under Apache-2.0 at #link("https://github.com/hamiltoneyeinc/p02-tonometry-identifiability") and on Zenodo (#doi_link("10.5281/zenodo.25330970")\; concept DOI #doi_link("10.5281/zenodo.25052792")). FormalGen is at #link("https://github.com/lamm-mit/FormalGen"). CalculiX ran in a network-isolated sandbox, and the JAX check ran outside it.

*Missing build inputs.* The public tree does not contain everything needed to rebuild the proofs or rerun the simulations. Rebuilding the proofs also requires a Lean project with Mathlib, an `OptoFormalCore` aggregate import module, and FormalGen's `Static` module. Rerunning the study also requires the FormalGen driver summary, the sandbox runner, and a module that `fgo/ocularfe/__init__.py` imports (`scleral_haptic`). Solver decks and raw solver output are not stored.

*Reproduction.* The figures (Python 3 with `matplotlib` and the Liberation Sans font) and this document (Typst 0.15.1) can be regenerated from the repository root:

```bash
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
```

*Version history.* Version 1.1.0 revises the text and figures and leaves the proofs, study code, and receipts of v1.0.0 (#doi_link("10.5281/zenodo.25052793")) unchanged. It corrects the following statements in the v1.0.0 text:

- Two of the four companion theorems invoke the shared library. Version 1.0.0 said that all four do.
- A nonzero determinant is sufficient for recovery. Version 1.0.0 called the rank condition necessary and sufficient without stating the case in which stiffness affects neither reading.
- The bounded-nuisance theorem proves a bias identity and a containment. Version 1.0.0 described the resulting interval as proved to be exact.
- The #R(data, "iso_iop_span_mmHg")~mmHg span describes two modeled corneas. Version 1.0.0 called it an upper bound.
- The uncertainty of $Delta$ covers contact-radius error only, and the working-mesh GCI exceeds #pct(gate("ccx_3mesh_gci_fine_360").limit)% at 3.60 mm if the order is fixed at 2. Version 1.0.0 stated neither limit.
- The cited analysis of CCT correction used OHTS data. Version 1.0.0 also named the European Glaucoma Prevention Study.
- Version 1.0.0 claimed a Lean build without warnings, which no released receipt records, and omitted two authors of the convergence reference @celik2008.

The preserved `evidence/receipt.json` lists a PDF digest (`bd8b78fc...`) from an earlier build, which differs from the released v1.0.0 PDF (`64422564...`). References use author-year Harvard style with clickable DOI and arXiv links; historical PMIDs and Dhondt's ISBN are retained as structured metadata in `paper/refs.yml`.

#bibliography("refs.yml", style: "harvard-cite-them-right", title: [References])

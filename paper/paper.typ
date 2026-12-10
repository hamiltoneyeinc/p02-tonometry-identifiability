#import "opto_paper.typ": opto_paper, R

#let data = json("../evidence/results.json")
#let half_mn_swing = calc.round(0.5 * float(data.at("dual_noise_amp_mmHg_per_mN")), digits: 2)
#let amp_ratio = calc.round(float(data.at("dual_noise_amp_mmHg_per_mN")) / float(data.at("goldmann_mmHg_per_mN")), digits: 1)
#let gci_med_bias = calc.round(float(data.at("mesh_306_med_mN")) - float(data.at("imbert_fick_15_306_mN")), digits: 2)

#show: opto_paper.with(
  title: "Formal Identifiability Bounds and Nonlinear Finite-Element Ambiguity Analysis for Goldmann Applanation Tonometry",
  subtitle: "Machine-Checked Single- and Dual-Applanation Theorems Coupled with Nonlinear Axisymmetric Corneal-Cap Simulations",
  authors: ("Christopher Hamilton, O.D.",),
  affiliations: ("Hamilton Eye, Brandon, Florida, USA", "christopherhamiltonresearch@gmail.com"),
  date: "December 9, 2026",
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
    Single-reading Goldmann applanation tonometry (GAT) measures one net contact force at a fixed 3.06 mm diameter (projected area #R(data, "goldmann_area_mm2") mm², fixed-area pressure sensitivity #R(data, "goldmann_mmHg_per_mN") mmHg/mN) while corneal bending rigidity and tear-meniscus capillary traction act as unmeasured nuisances. Pooled analyses from the Ocular Hypertension Treatment Study (OHTS) and European Glaucoma Prevention Study (EGPS) showed that applying additive central corneal thickness (CCT) correction formulas to GAT did not improve primary open-angle glaucoma prediction models, even as thin CCT remained an independent risk factor (Brandt et al., 2012). Rather than proposing another empirical correction nomogram, we combine machine-checked formal proofs in Lean 4.12.0 (via FormalGen; Marom & Buehler, 2026) with a nonlinear axisymmetric CalculiX finite-element (`CAX8` 8-node serendipity quadratic, large-deformation unilateral contact) clamped corneal cap to establish exact static-applanation inverse identifiability boundaries. FormalGen verifies a 2-map dual-applanation force-balance and Cramer-inversion proof artifact (#R(data, "fg_num_theorems") theorems; #R(data, "fg_num_axioms_audited") audited declarations, zero unproved axioms), which we bridge directly in Lean (#R(data, "bridge_p02_theorems") bridge and corollary theorems) to #R(data, "core_p02_theorems") core identifiability theorems proving: (1) sharp single-reading compatible IOP intervals and unique minimax optimality of the midpoint estimator; (2) necessary and sufficient 2×2 Jacobian rank conditions and worst-case force-noise amplification for dual-applanation recovery; and (3) exact loss of point identification under two static readings whenever a second independent nuisance (e.g., tear-meniscus traction) has non-collinear sensitivities ($c_1 s_2 != c_2 s_1$), reducing recovery to a proved set-identified interval when that nuisance is bounded. In CalculiX simulations—verified against a flat pressure coupon (#R(data, "coupon_rel_err_pct")% error), exact thick-wall Lamé hemisphere (#R(data, "lame_in_err_pct")% inner, #R(data, "lame_out_err_pct")% outer), thin-membrane Imbert-Fick limit (#R(data, "membrane_rel_err_pct")% vs. #R(data, "imbert_fick_15_306_mN") mN), and uniform $r = 2.0$ 3-mesh refinement at 15 mmHg (`8×8×1 → 16×16×2 → 32×32×4`, fine GCI #R(data, "mesh_306_gci_pct")% at 3.06 mm and #R(data, "mesh_360_gci_pct")% at 3.60 mm; working `16×16×2` mesh GCI #R(data, "mesh_306_gci_med_pct")% / #R(data, "mesh_360_gci_med_pct")%)—pairing the extreme phenotype corners of the dry isotropic cap (stiff/thick: CCT 650 µm, $E = 0.45$ MPa at #R(data, "iso_stiff_thick_iop_mmHg") mmHg vs. soft/thin: CCT 450 µm, $E = 0.20$ MPa at #R(data, "iso_soft_thin_iop_mmHg") mmHg) produces identical dry 3.06 mm applanation force (≈#R(data, "iso_target_force_mN") mN), witnessing a #R(data, "iso_iop_span_mmHg") mmHg dry-model upper-bound overlap span. Tight-bracketed (≤#R(data, "jac_max_contact_radius_rel_err_pct")% contact-radius residual) dual-applanation finite differences (3.06 mm and 3.60 mm, ±4.0 mmHg, ±0.08 MPa) resolve a nonzero local determinant ($Delta = #R(data, "dual_det") plus.minus #R(data, "dual_det_uncert")$ mN²/(mmHg·MPa), SNR #R(data, "dual_det_snr")×) while magnifying per-reading force noise #amp_ratio× to #R(data, "dual_noise_amp_mmHg_per_mN") mmHg/mN (bracketing band #R(data, "dual_noise_amp_lo")–#R(data, "dual_noise_amp_hi") mmHg/mN; ±#half_mn_swing mmHg per ±0.5 mN reading noise) under local linearization.
  ],
  epistemic_note: [
    Lean 4 proves exact mathematical, dimensional, and identifiability theorems for static linear and bounded-bias applanation force-balance models (distinct from dynamic contour or time-resolved air-puff tonometry). CalculiX simulations verify numerical mechanics against analytical solutions and quantify nonlinear forward force ambiguity in an isotropic linear-elastic axisymmetric clamped corneal cap with unloaded reference anterior radius $R_0 = 7.80$ mm. Neither establishes a patient-specific clinical IOP correction formula: real corneas are anisotropic, hyperelastic, and viscoelastic with compliant scleral support and variable tear-meniscus capillary traction. Physical translation requires pressure-controlled corneal phantom bench testing or paired in-vivo manometry.
  ],
)

= Introduction

Goldmann applanation tonometry (Goldmann & Schmidt, 1957) remains the clinical reference standard for intraocular pressure (IOP) assessment in glaucoma diagnosis and management. Yet decades of clinical manometric investigations (Ehlers et al., 1975), error analyses and meta-analyses (Whitacre & Stein, 1993; Doughty & Zaman, 2000), and biomechanical shell or finite-element models (Orssengo & Pye, 1999; Liu & Roberts, 2005) have documented how central corneal thickness (CCT), corneal curvature, stromal elastic modulus, and tear-meniscus capillary attraction confound the single measured force. Crucially, pooled analyses of the Ocular Hypertension Treatment Study (OHTS) and European Glaucoma Prevention Study (EGPS) demonstrated that adjusting GAT readings with published CCT correction algorithms did not improve prediction models for primary open-angle glaucoma, even as thin CCT remained an independent risk factor (Brandt et al., 2012), reinforcing clinical consensus against routine additive CCT correction tables.

To mitigate corneal confounding, newer clinical instruments move outside Goldmann's static flat-applanation force balance—including dynamic contour tonometry (DCT), which matches corneal curvature with an embedded pressure sensor (Kaufmann et al., 2004), and dynamic air-puff systems such as the Ocular Response Analyzer (corneal hysteresis and IOPcc; Luce, 2005) and Corvis ST (biomechanically corrected bIOP from Scheimpflug deformation imaging; Joda et al., 2016). Because those instruments exploit contour-matching or time-resolved viscoelastic deformation signals, their inverse problem differs fundamentally from static force-balance applanation. Within static applanation itself, however, a persistent conceptual gap separates _forward biomechanical modeling_ (predicting applanation force given known IOP and corneal parameters) from _inverse identifiability_ (determining whether true IOP can be uniquely recovered from static force readings alone).

At Goldmann's 3.06 mm applanation diameter, the projected area is $A = pi (1.53 "mm")^2 approx$ #R(data, "goldmann_area_mm2") mm². Because pressure contributes $a = A dot 133.322387415 "Pa/mmHg" approx 0.9805 "mN/mmHg"$ at fixed area, every 1 mN of unmeasured corneal bending resistance or tear-meniscus pull mimics #R(data, "goldmann_mmHg_per_mN") mmHg of intraocular pressure. Here we formalize the static single- and dual-applanation inverse identifiability problem in Lean 4.12.0 using unmodified FormalGen (Marom & Buehler, 2026) and couple the proved bounds to an independent, nonlinear CalculiX finite-element corneal-cap study (Dhondt, 2004).

= Machine-Checked Identifiability Theorems (Lean 4.12.0 + FormalGen)

== FormalGen Dual-Applanation Verification and Direct Lean Bridge

In exact SI units (`Pa`, `N`, `m²`), we encode a two-map static composition mapping true intraocular pressure and effective corneal stiffness $(P, eta)$ to dual applanation forces $(F_1, F_2) = (A_1 P + c_1 eta, A_2 P + c_2 eta)$ and back through Cramer's rule $hat(P) = (c_2 F_1 - c_1 F_2)/(A_1 c_2 - A_2 c_1)$ on the non-singular domain $Delta = A_1 c_2 - A_2 c_1 > 0$ (achieved without loss of generality by labeling the larger-area, lower-$c/A$ reading as index 1; our core Lean theorem `dual_applanation_recovery_and_bound` holds for any $Delta != 0$). Unmodified upstream FormalGen (Apache-2.0) compiles and audits #R(data, "fg_num_theorems") theorems and #R(data, "fg_num_axioms_audited") declarations with zero unproved placeholders (`sorry`) and standard Lean axioms (`propext`, `Classical.choice`, `Quot.sound`) only. A companion Lean module imports the emitted proof artifact directly via a SHA-256-verified namespace wrapper and proves #R(data, "bridge_p02_theorems") bridge and corollary theorems invoking the shared identifiability core.

== Core Identifiability Theorems and Clinical Corollaries

All #R(data, "core_p02_theorems") core theorems and #R(data, "bridge_p02_theorems") bridge/corollary theorems compile in Lean 4.12.0 with zero warnings and standard axioms only (Table 1).

#figure(
  table(
    columns: (31%, 69%),
    inset: 5pt,
    stroke: 0.4pt + luma(170),
    fill: (x, y) => if y == 0 { rgb("#e9eff5") } else { none },
    [*Theorem Group*], [*Exact Formal Statement & Clinical Meaning*],
    [Goldmann Area & Force Sensitivity \ #text(size: 7.4pt)[`goldmann_area_bounds`, `goldmann_mmHg_per_mN_bounds`]], [From Mathlib $pi$ bounds: $7.3541 < A < 7.3542$ mm² and $1.0199 < 1000 / (A C) < 1.0200$ mmHg/mN ($C = 133.3224$ Pa/mmHg in Lean; NIST $133.322387415$ Pa/mmHg in Python/CalculiX, agreeing to $10^(-7)$ relative).],
    [Sharp Single-Reading Ambiguity Interval \ #text(size: 7.4pt)[`single_applanation_sharp_interval`]], [For $F = a P + b + e$ with $a > 0$, unmeasured biomechanical/tear bias $b in [b_-, b_+]$, and reading noise $abs(e) <= epsilon$, the set of compatible true IOPs is *exact*: $[(F - b_+ - epsilon)/a, (F - b_- + epsilon)/a]$.],
    [Minimax Midpoint & Equal-Force Witness \ #text(size: 7.4pt)[`midpoint_minimax_optimal`, `equal_force_distinct_iop`]], [The interval midpoint uniquely minimizes worst-case error (optimal half-width $(b_+ - b_- + 2 epsilon)/(2 a)$); whenever $b_- < b_+$ or $epsilon > 0$, distinct true IOPs $P_1 != P_2$ yield the exact same applanation force $F$.],
    [Dual-Applanation Recovery & Noise Bound \ #text(size: 7.4pt)[`dual_applanation_recovery_and_bound` + FormalGen bridges]], [For two static applanation diameters with $Delta = a_1 c_2 - a_2 c_1 != 0$, Cramer recovery satisfies $abs(hat(P) - P) <= (abs(c_2) abs(e_1) + abs(c_1) abs(e_2)) / abs(Delta)$. Two bridge theorems apply this exact identity and perturbation bound directly to FormalGen's emitted `Candidate` and `map_0`.],
    [Singular Dual-Reading Failure \ #text(size: 7.4pt)[`dual_applanation_singular_failure`]], [When $Delta = 0$ and $(a_1, a_2) != (0, 0)$, true pressure is unidentifiable *if and only if* $(c_1, c_2) != (0, 0)$.],
    [Two-Nuisance Impossibility & Bounded Tear Bias \ #text(size: 7.4pt)[`linear_row_space_unidentifiable`, `corollary_two_readings_*`]], [In $F = P a + B theta$, if $a in "im"(B)$ then distinct pressures yield identical forces. Under two static readings with stiffness $eta$ and tear-meniscus traction $t$: (i) when sensitivities are non-collinear ($c_1 s_2 != c_2 s_1$) and ranges are unconstrained, point identification fails; (ii) when $t in [t_-, t_+]$ is bounded, Cramer's estimator incurs exact bias $kappa t$ with $kappa = (c_2 s_1 - c_1 s_2)/Delta$, leaving a set-identified interval of width $abs(kappa)(t_+ - t_-)$ that vanishes only when $s parallel c$.],
  ),
  caption: [Machine-checked Lean 4.12.0 static-applanation identifiability theorems and FormalGen bridge corollaries (zero `sorry`; standard axioms only).],
)

= Nonlinear CalculiX Corneal-Cap Finite-Element Study

All finite-element runs executed CalculiX (`ccx 2.21`; Dhondt, 2004) in an isolated deterministic environment using 8-node serendipity quadratic axisymmetric solid elements (`CAX8`), geometric nonlinearity (`*STEP, NLGEOM`), preinflation to true IOP in Step 1 on an unloaded spherical corneal cap (reference anterior radius $R_0 = 7.80$ mm, Poisson's ratio $nu = 0.45$, limbus clamped at $55 degree$ half-angle), and frictionless unilateral surface-to-surface contact against a rigid flat prism in Step 2 bracketed to the target projected contact radius (1.53 mm for 3.06 mm GAT; 1.80 mm for 3.60 mm dual applanation).

== Independent Analytic Benchmarks and Uniform $r = 2.0$ 3-Mesh Convergence

Before parameter sweeps, the finite-element solver passed three independent analytical benchmarks and a uniform $r = 2.0$ 3-mesh Grid Convergence Index (GCI) study evaluated at the nominal corneal baseline (`IOP = 15.0 mmHg`, `CCT = 550 µm`, `E = 0.30 MPa`, $R_0 = 7.80$ mm; meshes `8×8×1 → 16×16×2 → 32×32×4`, corresponding to `16 → 64 → 256` `CAX8` elements with exact $r_(32) = r_(21) = 2.0$ in both meridional and thickness directions and tight contact-radius bracketing ≤0.01%, following Celik et al., 2008). Every sweep, curvature check, iso-GAT bisection, and dual-applanation finite difference was executed on the verified *`16×16×2` working mesh* (`64` `CAX8` elements), whose discretization uncertainty is reported alongside fine-mesh GCI in Table 2.

#figure(
  table(
    columns: (29%, 21%, 25%, 25%),
    inset: 4.8pt,
    stroke: 0.4pt + luma(170),
    fill: (x, y) => if y == 0 { rgb("#e9eff5") } else { none },
    [*Benchmark / Check*], [*Solver Result*], [*Analytic / Extrap. Ref.*], [*Error / GCI*],
    [Flat pressure coupon ($R = 1.53$ mm)], [Full-circle $180 times "RF"_y$], [$p pi R^2$], [#R(data, "coupon_rel_err_pct")% (gate ≤0.5%)],
    [Thick-wall Lamé hemisphere (inner / outer)], [Apex radial $u_y$], [Exact Lamé elasticity], [#R(data, "lame_in_err_pct")% / #R(data, "lame_out_err_pct")% (gate ≤1%)],
    [Thin-membrane Imbert-Fick limit ($t = 50 space mu"m", E = 2.0$ MPa)], [#R(data, "membrane_force_mN") mN], [#R(data, "imbert_fick_15_306_mN") mN ($A dot P$)], [#R(data, "membrane_rel_err_pct")% (gate ≤15%)],
    [3.06 mm 3-mesh at 15 mmHg (`8×1`/`16×2`/`32×4`, $r = 2.0$)], [#R(data, "mesh_306_coarse_mN") / #R(data, "mesh_306_med_mN") / #R(data, "mesh_306_fine_mN") mN], [$f_"extrap" =$ #R(data, "mesh_306_extrap_mN") mN ($p =$ #R(data, "mesh_306_obs_order"), AR #R(data, "mesh_306_asym_ratio"))], [Fine GCI #R(data, "mesh_306_gci_pct")% ($p=2$: #R(data, "mesh_306_gci_p2_pct")%); `16×2` GCI #R(data, "mesh_306_gci_med_pct")%],
    [3.60 mm 3-mesh at 15 mmHg (`8×1`/`16×2`/`32×4`, $r = 2.0$)], [#R(data, "mesh_360_coarse_mN") / #R(data, "mesh_360_med_mN") / #R(data, "mesh_360_fine_mN") mN], [$f_"extrap" =$ #R(data, "mesh_360_extrap_mN") mN ($p =$ #R(data, "mesh_360_obs_order"), AR #R(data, "mesh_360_asym_ratio"))], [Fine GCI #R(data, "mesh_360_gci_pct")% ($p=2$: #R(data, "mesh_360_gci_p2_pct")%); `16×2` GCI #R(data, "mesh_360_gci_med_pct")%],
    [Synthetic exact-rational check (JAX float64 vs `Fraction`)], [Interval & Cramer $hat(P)$], [Exact `Fraction` fixture], [#R(data, "jax_max_rational_err_mmHg") mmHg (gate ≤$10^(-8)$)],
  ),
  caption: [Analytic verification benchmarks, uniform $r = 2.0$ 3-mesh convergence at the nominal baseline (IOP = 15 mmHg, CCT = 550 µm, $E = 0.30$ MPa, $R_0 = 7.80$ mm), and synthetic JAX float64 arithmetic check.],
)

== Nonlinear Iso-GAT Ambiguity and Dual-Applanation Conditioning (`16×16×2` Mesh)

Sweeping CCT ($450, 550, 650 space mu"m"$), effective linear corneal modulus $E$ ($0.20, 0.30, 0.45$ MPa, spanning published corneal tangent-modulus ranges in Orssengo & Pye, 1999 and Liu & Roberts, 2005), and true IOP ($10$–$25$ mmHg) at unloaded anterior radius $R_0 = 7.80$ mm on the verified `16×16×2` working mesh (offset #R(data, "mesh_306_med_extrap_err_pct")% from Richardson $f_"extrap"$ at baseline 3.06 mm; `16×2` GCI #R(data, "mesh_306_gci_med_pct")%) directly witnesses severe single-reading non-identifiability (Figure 1):

- *Extreme-corner equal-force witness (`16×16×2` mesh):* At the nominal ocular-hypertension reference (`CCT = 550 µm`, `E = 0.30 MPa`, `IOP = 25.00 mmHg`), the dry isotropic cap requires #R(data, "iso_target_force_mN") mN for 3.06 mm applanation. Bisecting true IOP in CalculiX shows that pairing the extreme phenotype corners—a stiff, thick cap (`CCT = 650 µm`, `E = 0.45 MPa`) at *#R(data, "iso_stiff_thick_iop_mmHg") mmHg* (#R(data, "iso_stiff_thick_force_mN") mN) and a soft, thin cap (`CCT = 450 µm`, `E = 0.20 MPa`) at *#R(data, "iso_soft_thin_iop_mmHg") mmHg* (#R(data, "iso_soft_thin_force_mN") mN)—produces the same dry 3.06 mm applanation force within #R(data, "iso_force_diff_mN") mN matching residual (working-mesh GCI #R(data, "mesh_306_gci_med_pct")%), a *#R(data, "iso_iop_span_mmHg") mmHg* span stretching from below the typical normal IOP range to marked ocular hypertension. This span represents an upper bound for the modeled extreme phenotype corners, inflated by the dry isotropic cap's overstated corneal bending resistance rather than an expected typical patient-level GAT error. Because $R_0 = 7.80$ mm is an unloaded reference radius, preinflation also elevates apex curvature more in the soft/thin high-IOP cap than in the stiff/thick low-IOP cap, so simultaneous loaded keratometry would partially separate these unloaded-radius twins.

- *Dry-vs-wet calibration and clinical interpretation:* At fixed $E = 0.30$ MPa and IOP = 15 mmHg (sweep/curvature bracketing tolerance ≤0.2%, where the nominal baseline reaches 28.305 mN at $r_c = 1.5323$ mm—0.10 mN above the tighter ≤0.01% GCI baseline of #R(data, "mesh_306_med_mN") mN, dry bias #gci_med_bias mN), dry thickness sensitivity is #R(data, "cct_slope_mmHg_per_100um") mmHg per $100 space mu"m"$ CCT, and unloaded anterior radius shifts dry structural bias ($F_"dry" - A dot P$) from #R(data, "curv_7p4_bias_mN") mN ($R_0 = 7.4$ mm) to #R(data, "curv_7p8_bias_mN") mN ($7.8$ mm) and #R(data, "curv_8p2_bias_mN") mN ($8.2$ mm). Both the baseline dry structural bias (≈#gci_med_bias–#R(data, "curv_7p8_bias_mN") mN, roughly triple the 4–5 mN tear-meniscus offset assumed by Goldmann) and dry CCT slope (#R(data, "cct_slope_mmHg_per_100um") mmHg/100 µm) sit above population cross-sectional averages (Doughty & Zaman, 2000) and near the upper end of clinical manometric estimates (Ehlers et al., 1975) for three explicit physical reasons: (1) Goldmann's 3.06 mm calibration relies on unmodeled tear-meniscus capillary attraction (≈4–5 mN pulling the prism toward the cornea; Whitacre & Stein, 1993) to offset corneal resistance; (2) human stroma exhibits lamellar collagen anisotropy with lower through-thickness shear modulus than an isotropic solid ($E = 0.30$ MPa, $nu = 0.45$), reducing real bending rigidity relative to membrane tension; and (3) the clamped $55 degree$ limbal ring is stiffer than a compliant sclera. Accordingly, the absolute dry force (#R(data, "iso_target_force_mN") mN) is a dry-model reference rather than a wet Goldmann dial reading; the clinical takeaway lies in the algebraic identifiability limits and relative sensitivity across corneal phenotypes.

- *Dual-applanation (3.06 mm + 3.60 mm) Jacobian and slit-lamp noise cost (`16×16×2` mesh):* Central finite differences (±4.0 mmHg, ±0.08 MPa) around the baseline cap with tight contact-radius bracketing (max residual #R(data, "jac_max_contact_radius_rel_err_pct")% across all 8 runs) yield $a_1 =$ #R(data, "dual_a1_mN_per_mmHg") mN/mmHg (vs. geometric $0.9805$), $a_2 =$ #R(data, "dual_a2_mN_per_mmHg") mN/mmHg, $c_1 =$ #R(data, "dual_c1_mN_per_MPa") mN/MPa, and $c_2 =$ #R(data, "dual_c2_mN_per_MPa") mN/MPa. Propagating a conservative `80 mN/mm` contact-radius force-sensitivity ceiling across all 8 residuals resolves a strictly nonzero local determinant $Delta = a_1 c_2 - a_2 c_1 = #R(data, "dual_det") plus.minus #R(data, "dual_det_uncert")$ mN²/(mmHg·MPa) (SNR #R(data, "dual_det_snr")×; negative in `(3.06, 3.60)` ordering because projected area scales as $r^2$ faster than corneal bending sensitivity, and $+#R(data, "dual_det_abs")$ under `(3.60, 3.06)` ordering). Applying our exact Lean perturbation bound (`dual_applanation_recovery_and_bound` via the FormalGen bridge) to this local linearization shows that decoupling $P$ and $E$ amplifies per-reading force noise #amp_ratio×—from geometric $1.02$ mmHg/mN to *#R(data, "dual_noise_amp_mmHg_per_mN") mmHg/mN* (bracketing band #R(data, "dual_noise_amp_lo")–#R(data, "dual_noise_amp_hi") mmHg/mN; Figure 2B). Clinically, even a modest ±0.5 mN (≈0.5 mmHg) per-reading force or mires-endpoint error can shift dual-applanation recovered IOP by up to *±#half_mn_swing mmHg*. Moreover, by `corollary_two_readings_bounded_nuisance_bias`, any independent tear-meniscus force variation with non-collinear sensitivities ($c_1 s_2 != c_2 s_1$) shifts recovered IOP across an irreducible set-identified interval rather than yielding unique point identification.

#figure(
  image("../evidence/fig1_iso_gat.png", width: 93%),
  caption: [(A) CalculiX nonlinear dry applanation force vs. true IOP across three corneal phenotypes on the verified `16×16×2` mesh, with the horizontal iso-GAT line at #R(data, "iso_target_force_mN") mN intersecting extreme-corner caps separated by #R(data, "iso_iop_span_mmHg") mmHg. (B) Dry structural bending bias ($F_"dry" - A dot P$) vs. CCT across corneal moduli at 15 mmHg.],
)

#figure(
  image("../evidence/fig2_gci_dual.png", width: 93%),
  caption: [(A) Uniform $r = 2.0$ 3-mesh `CAX8` refinement (`8×8×1 → 16×16×2 → 32×32×4`) at 3.06 mm and 3.60 mm applanation diameters at the nominal 15 mmHg baseline. (B) Local-linearization worst-case IOP recovery error under bounded force noise $epsilon$ for dual 3.06/3.60 mm applanation (#R(data, "dual_noise_amp_mmHg_per_mN") mmHg/mN, shaded bracketing band #R(data, "dual_noise_amp_lo")–#R(data, "dual_noise_amp_hi") mmHg/mN) versus single-reading geometric sensitivity (1.02 mmHg/mN).],
)

= Verification Scope, Clinical Context, and Proposed Bench Validation

#figure(
  table(
    columns: (25%, 75%),
    inset: 5pt,
    stroke: 0.4pt + luma(170),
    fill: (x, y) => if y == 0 { rgb("#e9eff5") } else { none },
    [*Epistemic Layer*], [*Scope & Verification Status in This Study*],
    [Mathematically Proved (Lean 4.12.0)], [Goldmann area and 1.020 mmHg/mN bounds, sharp single-reading compatible IOP interval, midpoint minimax optimality, dual-applanation rank/noise theorem directly bridged to FormalGen's emitted proof artifact, unbounded non-collinear two-nuisance impossibility, and exact bounded-nuisance set-identification shift (zero `sorry`; standard axioms only). Strictly bounds static force-balance applanation estimators; does not cover dynamic contour pressure sensing (DCT) or time-resolved air-puff deformation signals (ORA IOPcc, Corvis ST bIOP).],
    [Numerically Verified (CalculiX + JAX)], [Analytic pressure coupon, thick-wall Lamé hemisphere, and thin-membrane Imbert-Fick benchmarks; uniform $r = 2.0$ 3-mesh GCI at 15 mmHg (`8×1 → 16×2 → 32×4`, AR #R(data, "mesh_306_asym_ratio") / #R(data, "mesh_360_asym_ratio")); verified `16×16×2` working-mesh extreme-corner dry iso-GAT span (#R(data, "iso_iop_span_mmHg") mmHg) and tight-bracketed local dual-applanation Jacobian ($Delta = #R(data, "dual_det") plus.minus #R(data, "dual_det_uncert")$ mN²/(mmHg·MPa), SNR #R(data, "dual_det_snr")×, noise amplification #R(data, "dual_noise_amp_mmHg_per_mN") mmHg/mN); synthetic JAX vs. exact-rational check.],
    [Requires Bench / Clinical Validation], [The clamped axisymmetric isotropic linear-elastic corneal cap uses an unloaded reference radius $R_0$ (no inverse stress-free solve) and omits stromal collagen anisotropy, hyperelastic stiffening, viscoelastic hysteresis, scleral compliance, and live tear-meniscus capillary traction. Applying the linear Lean perturbation bound to FEM finite differences is a local linearization around the baseline state. Proposed next step: pressure-controlled silicone corneal phantom with a calibrated load cell testing 3.06 mm and 3.60 mm applanation force-vs-pressure curves before any clinical translation.],
  ),
  caption: [Explicit separation of formally proved static-applanation mathematics, nonlinear FEM verification, and unvalidated physical/clinical assumptions.],
)

== Reproducibility, Open-Access Licensing, and Disclosures

All Lean 4.12.0 proofs (including the unmodified upstream FormalGen proof artifact under Apache-2.0; Marom & Buehler, 2026), CalculiX mesh generators, verification scripts, and raw numerical tables are maintained as an open-research package (Apache-2.0) and are available in full upon request ahead of public archival. *Financial disclosures:* None. The author has no financial interest in any tonometer, biomechanical instrument, or commercial IOP correction algorithm.

= References

#set text(size: 8.7pt)
#set par(leading: 0.46em)

1. Brandt, J. D., Gordon, M. O., Gao, F., Beiser, J. A., Miller, J. P., Kass, M. A., & Ocular Hypertension Treatment Study Group (2012). Adjusting intraocular pressure for central corneal thickness does not improve prediction models for primary open-angle glaucoma. _Ophthalmology_, 119(3), 437–442. DOI: `10.1016/j.ophtha.2011.03.018`, PMID: `21705084`.
2. Celik, I. B., Ghia, U., Roache, P. J., & Freitas, C. J. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. _Journal of Fluids Engineering_, 130(7), 078001. DOI: `10.1115/1.2960953`.
3. Dhondt, G. (2004). _The Finite Element Method for Three-Dimensional Thermomechanical Applications_. John Wiley & Sons. ISBN: `978-0-470-85752-6`, DOI: `10.1002/0470021217`.
4. Doughty, M. J., & Zaman, M. L. (2000). Human corneal thickness and its impact on intraocular pressure measures: a review and meta-analysis approach. _Survey of Ophthalmology_, 44(5), 367–408. DOI: `10.1016/s0039-6257(00)00110-7`, PMID: `10734239`.
5. Ehlers, N., Bramsen, T., & Sperling, S. (1975). Applanation tonometry and central corneal thickness. _Acta Ophthalmologica_, 53(1), 34–43. DOI: `10.1111/j.1755-3768.1975.tb01135.x`, PMID: `1172910`.
6. Goldmann, H., & Schmidt, T. (1957). Über Applanationstonometrie. _Ophthalmologica_, 134(4), 221–242. DOI: `10.1159/000303213`, PMID: `13484216`.
7. Joda, A. A., Shervin, M. M. S., Kook, D., & Elsheikh, A. (2016). Development and validation of a correction equation for Corvis tonometry. _Computer Methods in Biomechanics and Biomedical Engineering_, 19(9), 943–953. DOI: `10.1080/10255842.2015.1077515`, PMID: `27049961`.
8. Kaufmann, C., Bachmann, L. M., & Thiel, M. A. (2004). Comparison of dynamic contour tonometry with Goldmann applanation tonometry. _Investigative Ophthalmology & Visual Science_, 45(9), 3118–3121. DOI: `10.1167/iovs.04-0018`, PMID: `15326129`.
9. Liu, J., & Roberts, C. J. (2005). Influence of corneal biomechanical properties on intraocular pressure measurement: quantitative analysis. _Journal of Cataract and Refractive Surgery_, 31(1), 146–155. DOI: `10.1016/j.jcrs.2004.09.031`, PMID: `15721707`.
10. Luce, D. A. (2005). Determining in vivo biomechanical properties of the cornea with an ocular response analyzer. _Journal of Cataract and Refractive Surgery_, 31(1), 156–162. DOI: `10.1016/j.jcrs.2004.10.044`, PMID: `15721708`.
11. Marom, L., & Buehler, M. J. (2026). FormalGen: Agentic formalization and verification of physical mechanisms for compositional design. _arXiv:2611.41809_, `https://github.com/lamm-mit/FormalGen` (Apache-2.0).
12. Orssengo, G. J., & Pye, D. C. (1999). Determination of the true intraocular pressure and modulus of elasticity of the human cornea in vivo. _Bulletin of Mathematical Biology_, 61(3), 551–572. DOI: `10.1006/bulm.1999.0102`, PMID: `17883231`.
13. Whitacre, M. M., & Stein, R. (1993). Sources of error with use of Goldmann-type tonometers. _Survey of Ophthalmology_, 38(1), 1–30. DOI: `10.1016/0039-6257(93)90053-a`, PMID: `8235993`.

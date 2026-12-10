# Formal Identifiability Bounds and Nonlinear Finite-Element Ambiguity Analysis for Goldmann Applanation Tonometry

> **Status: Preprint — not yet peer reviewed.** All formal Lean 4 theorems verify mathematical properties of the stated optical/physical models (`[propext, Classical.choice, Quot.sound]` only); numerical solvers and modeled witnesses are not clinical prescribing directives or regulatory clearances.

**Author:** Christopher Hamilton, O.D. (`christopherhamiltonresearch@gmail.com`)  

## Verified Key Findings
- **Unmodified FormalGen Static Proof Artifact (`84c9d2a5`):** 27 Lean 4.12.0 theorems and 53 audited declarations (`accepted = True`, zero `sorry`, standard axioms only), directly bridged in `Projects.P02` to 8 core identifiability theorems.
- **Exact Single-Reading Ambiguity (Nonlinear CalculiX `CAX8` Contact FEM on Verified `16×16×2` Mesh):** A stiff/thick corneal cap (`CCT = 650 µm, E = 0.45 MPa`) at `7.86 mmHg` and a soft/thin cap (`CCT = 450 µm, E = 0.20 MPa`) at `35.69 mmHg` produce identical dry `3.06 mm` applanation force (`~37.56 mN`, matching residual `0.0269 mN`, working-mesh GCI `0.722%`), demonstrating a `27.83 mmHg` single-reading ambiguity span.
- **High-SNR Dual-Applanation (`3.06 mm` + `3.60 mm`) Trade-off:** Tight-bracketed (`<= 0.0087%` contact-radius residual) central finite differences resolve local `det = -7.574 ± 0.163 mN²/(mmHg·MPa)` (`SNR = 46.4×`), but amplify per-reading force noise to `13.98 mmHg/mN` (`13.68–14.31 mmHg/mN` bracketing band) under local linearization, and leave a proved set-identified bias interval under bounded non-collinear tear-meniscus variation (`corollary_two_readings_bounded_nuisance_bias`).
- **Analytic & Uniform `r = 2.0` 3-Mesh Benchmarks:** Pressure coupon `0.00001%`, Lamé sphere `0.00002%`/`0.00004%`, thin-membrane Imbert-Fick limit `1.99%`, uniform `8×1 → 16×2 → 32×4` fine GCI `0.073%` (`3.06 mm`) and `0.031%` (`3.60 mm`), working `16×2` mesh GCI `0.722%` / `0.500%`.

## Clinical Scope Boundary
This is a formal identifiability and forward computational mechanics study. It does **not** establish a patient-specific clinical IOP correction formula without paired in-vivo manometry or phantom bench validation.

---

## Licensing & Inquiries

Open-research repository (Apache-2.0). Commercial licensing inquiries: `christopherhamiltonresearch@gmail.com`.

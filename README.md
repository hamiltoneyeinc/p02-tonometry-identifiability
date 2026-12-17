# Formal Identifiability Bounds and Nonlinear Finite-Element Ambiguity Analysis for Goldmann Applanation Tonometry

> **Status: Preprint — not yet peer reviewed.** All formal Lean 4 theorems verify mathematical properties of the stated optical/physical models (`[propext, Classical.choice, Quot.sound]` only); numerical solvers and modeled witnesses are not clinical prescribing directives or regulatory clearances.

**Author:** Christopher Hamilton, O.D. (ORCID [0009-0007-5367-8615](https://orcid.org/0009-0007-5367-8615); `christopherhamiltonresearch@gmail.com`)

[Paper (PDF)](paper/paper.pdf) · [Typst source](paper/paper.typ) · [Figure script](paper/make_figures.py) · [Results](evidence/results.json) · [Expected gates](evidence/expected.json) · [Historical receipt](evidence/receipt.json) · [Lean audit](evidence/lean_audit.json) · [Lean proofs](lean/) · [License](LICENSE)

- **Preprint PDF (8 pages, v1.1.0):** [`paper/paper.pdf`](paper/paper.pdf) (SHA-256 `f97e2d25b4540c9486d8f1369f935235e5435f401bddd1019db92e6a498c18fc`)
- **Zenodo DOI (`v1.1.0`):** [`10.5281/zenodo.25330970`](https://doi.org/10.5281/zenodo.25330970) (evergreen concept DOI: [`10.5281/zenodo.25052792`](https://doi.org/10.5281/zenodo.25052792); historical `v1.0.0`: [`10.5281/zenodo.25052793`](https://doi.org/10.5281/zenodo.25052793))

## Verified Key Findings
- **Unmodified FormalGen Static Proof Artifact (`84c9d2a5`):** 27 Lean 4.12.0 theorems and 53 audited declarations (`accepted = True`, zero `sorry`, standard axioms only; verifies definedness, domain preservation, units, and reference equality). In `Projects.P02`, two bridges connect FormalGen's emitted objects to the 8 shared identifiability theorems in `OptoFormalCore`, and two companion corollaries operate on real-valued inputs.
- **Single-Reading Ambiguity (Nonlinear CalculiX `CAX8` Contact FEM on Working `16×16×2` Mesh):** A stiff, thick dry corneal cap (`CCT = 650 µm, E = 0.45 MPa`) at `7.86 mmHg` and a soft, thin cap (`CCT = 450 µm, E = 0.20 MPa`) at `35.69 mmHg` require nearly equal dry `3.06 mm` applanation force (`37.55 mN` and `37.53 mN`; maximum absolute deviation from the `37.56 mN` nominal target approximately `0.0269 mN`, under `0.027 mN`; working-mesh observed-order GCI `0.722%`), spanning `27.83 mmHg` between these two modeled extremes (not a clinical upper bound; the dry isotropic clamped model overstates corneal resistance).
- **Dual-Applanation (`3.06 mm` + `3.60 mm`) Noise Trade-off:** Central finite differences (max contact-radius error approximately `0.0087%`, under `0.0088%`) yield local `det = -7.574 ± 0.163 mN²/(mmHg·MPa)` (contact-radius uncertainty only; `SNR = 46.4`, sign preserved if sensitivities are accurate within ~3.2%), amplifying worst-case per-reading force noise by `13.7×` to `13.98 mmHg/mN` (`13.68–14.31 mmHg/mN` radius-bracketing band; up to `6.99 mmHg` for `0.5 mN` per-reading errors). Under bounded non-collinear tear-meniscus variation, `corollary_two_readings_bounded_nuisance_bias` proves a bias identity and interval containment.
- **Analytic & Uniform `r = 2.0` Three-Mesh Benchmarks:** Pressure coupon `0.00001%`, Lamé sphere `0.00002%`/`0.00004%`, thin-membrane Imbert–Fick contact check `1.99%`, uniform `8×8×1 → 16×16×2 → 32×32×4` fine observed-order GCI `0.073%` (`3.06 mm`) and `0.031%` (`3.60 mm`), working `16×16×2` observed-order GCI `0.722%` / `0.500%` (fixed order-2 working-mesh GCI `2.16%` / `2.56%`).

## Reproduce Figures & Paper (Offline)
Requires Python 3.12+ with `matplotlib` and the `Liberation Sans` system font (for `paper/make_figures.py`), plus `typst` (`0.15.1`):

```bash
python3 paper/make_figures.py
typst compile --root . --creation-timestamp 1797465600 paper/paper.typ paper/paper.pdf
sha256sum -c SHA256SUMS
```

*(Note on full proof & simulation replay: Rebuilding the Lean 4.12.0 proofs via `lake build` requires an external Lean project bundling Mathlib, an `OptoFormalCore` aggregate import module, and FormalGen's `Static` module; re-running `sim/run_p02_study.py` requires CalculiX `2.21`, JAX, the FormalGen driver summary, the sandbox runner, and the unbundled `scleral_haptic` module imported by `fgo/ocularfe/__init__.py`. Neither external build input is bundled in this public release. The preserved historical `evidence/receipt.json` records an earlier intermediate build PDF digest `bd8b78fc...`, distinct from the locked v1.0.0 PDF `64422564...` and the v1.1.0 PDF above.)*

## Release History
- **v1.1.0 (2026-12-17):** Rewrites the manuscript to Rule 18 house style with clickable links across all 13 references (12 DOIs and one arXiv URL; historical PMIDs and Dhondt's ISBN are preserved in `paper/refs.yml`), redraws Figures 1–2 as pure `Liberation Sans` vector PDFs (`paper/make_figures.py`, verifying 42 headline values and 36 sweep rows against `evidence/results.json`), tightens accuracy on bridge/corollary scope, determinant sufficiency and uncertainty limits, order-2 working-mesh GCI (`2.56%`), OHTS citation (`Brandt et al., 2012`), and missing rebuild inputs. All v1.0.0 Lean files, study scripts, and evidence receipts are preserved unchanged.
- **v1.0.0 (2026-12-09):** First public release (`10.5281/zenodo.25052793`).

## Clinical Scope Boundary
This is a formal identifiability and forward computational mechanics study. It does **not** establish a patient-specific clinical IOP correction formula without paired in-vivo manometry or phantom bench validation.

## Citation
```bibtex
@misc{hamilton2026p02tonometry,
  author    = {Hamilton, Christopher},
  title     = {Formal Identifiability Bounds and Nonlinear Finite-Element Ambiguity Analysis for Goldmann Applanation Tonometry},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  version   = {1.1.0},
  doi       = {10.5281/zenodo.25330970},
  url       = {https://doi.org/10.5281/zenodo.25330970}
}
```

---

## Licensing & Inquiries

Open-research repository (Apache-2.0). Commercial licensing inquiries: `christopherhamiltonresearch@gmail.com`.

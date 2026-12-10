import OptoFormalCore
import Projects.P02FormalGenCert

namespace Projects.P02

open OptoFormalCore
open P02FormalGen.LeanStaticComposition

/-
Alphabetical field mapping emitted verbatim by unmodified upstream FormalGen (84c9d2a5):
  O0 (params): c0 = A1, c1 = A2, c2 = c1, c3 = c2  (all in m^2)
  O1 (ocular_state): c0 = P (Pa), c1 = eta (Pa)
  O2 (dual_forces): c0 = F1 (N), c1 = F2 (N)
  O3 (recovered_iop): c0 = P_hat (Pa)
-/

/-- Identity Bridge 1: Directly on FormalGen's emitted Candidate and map_0 objects, proves exact
    noiseless recovery via OptoFormalCore.dual_applanation_recovery_and_bound (e1 = e2 = 0). -/
theorem bridge_p02_candidate_matches_cramer
    (p : O0) (x : O1) (hp : ValidParameters p) (_hx : ValidO1 p x) :
    (Candidate p x).c0 =
      (p.c3 * (map_0 p x).c0 - p.c2 * (map_0 p x).c1) / (p.c0 * p.c3 - p.c1 * p.c2) ∧
    (Candidate p x).c0 = x.c0 := by
  have hdet : p.c0 * p.c3 - p.c1 * p.c2 ≠ 0 := by
    simp only [ValidParameters] at hp
    linarith
  have hcore := dual_applanation_recovery_and_bound
    p.c0 p.c1 p.c2 p.c3 x.c0 x.c1 0 0 (map_0 p x).c0 (map_0 p x).c1
    (by simp [map_0]) (by simp [map_0]) hdet
  refine ⟨rfl, ?_⟩
  have h0 : (Candidate p x).c0 - x.c0 = 0 := by
    simpa [Candidate, map_1] using hcore.1
  linarith

/-- Bridge Corollary 1: Adding bounded measurement noise (e1, e2) to FormalGen's emitted dual forces
    (map_0 p x) yields the exact OptoFormalCore perturbation bound on recovered IOP. -/
theorem bridge_p02_noisy_perturbation_bound
    (p : O0) (x : O1) (e1 e2 : ℝ) (hp : ValidParameters p) :
    let F1 := (map_0 p x).c0 + e1
    let F2 := (map_0 p x).c1 + e2
    let Δ := p.c0 * p.c3 - p.c1 * p.c2
    |(p.c3 * F1 - p.c2 * F2) / Δ - x.c0| ≤ (|p.c3| * |e1| + |p.c2| * |e2|) / |Δ| := by
  have hdet : p.c0 * p.c3 - p.c1 * p.c2 ≠ 0 := by
    simp only [ValidParameters] at hp
    linarith
  have h := dual_applanation_recovery_and_bound
    p.c0 p.c1 p.c2 p.c3 x.c0 x.c1 e1 e2 ((map_0 p x).c0 + e1) ((map_0 p x).c1 + e2)
    rfl rfl hdet
  exact h.2

/-- Corollary 2 (Unbounded Two-Nuisance Point-Identification Failure): Even when dual applanation
    has nonzero stiffness determinant (A1*c2 - A2*c1 ≠ 0), an independent second nuisance t with
    non-collinear sensitivity (c1*s2 - c2*s1 ≠ 0) and unconstrained nuisance range breaks unique
    point identification of true IOP from two readings. -/
theorem corollary_two_readings_two_nuisances_unidentifiable
    (A1 A2 c1 c2 s1 s2 P η0 t0 : ℝ) (hν : c1 * s2 - c2 * s1 ≠ 0) :
    ∃ P' η' t', P' ≠ P ∧
      A1 * P + c1 * η0 + s1 * t0 = A1 * P' + c1 * η' + s1 * t' ∧
      A2 * P + c2 * η0 + s2 * t0 = A2 * P' + c2 * η' + s2 * t' := by
  let D := c1 * s2 - c2 * s1
  let dη := -(A1 * s2 - A2 * s1) / D
  let dt := -(c1 * A2 - c2 * A1) / D
  refine ⟨P + 1, η0 + dη, t0 + dt, by linarith, ?_, ?_⟩
  · dsimp only [dη, dt, D]; field_simp [hν]; ring
  · dsimp only [dη, dt, D]; field_simp [hν]; ring

/-- Corollary 3 (Bounded Second-Nuisance Set-Identification Shift): When a bounded tear-meniscus
    nuisance t ∈ [t_lo, t_hi] perturbs dual readings (F1 = A1*P + c1*η + s1*t, F2 = A2*P + c2*η + s2*t)
    with Δ = A1*c2 - A2*c1 ≠ 0, Cramer's IOP estimator incurs exact bias ((c2*s1 - c1*s2)/Δ)*t,
    yielding a set-identified interval width |(c2*s1 - c1*s2)/Δ| * (t_hi - t_lo) (which vanishes
    when s is collinear with c, i.e., c2*s1 = c1*s2). -/
theorem corollary_two_readings_bounded_nuisance_bias
    (A1 A2 c1 c2 s1 s2 P η t t_lo t_hi : ℝ)
    (hΔ : A1 * c2 - A2 * c1 ≠ 0) (ht_lo : t_lo ≤ t) (ht_hi : t ≤ t_hi) :
    let F1 := A1 * P + c1 * η + s1 * t
    let F2 := A2 * P + c2 * η + s2 * t
    let Δ := A1 * c2 - A2 * c1
    let P_hat := (c2 * F1 - c1 * F2) / Δ
    let κ := (c2 * s1 - c1 * s2) / Δ
    P_hat - P = κ * t ∧
      |P_hat - (P + κ * ((t_lo + t_hi) / 2))| ≤ |κ| * ((t_hi - t_lo) / 2) := by
  dsimp only
  have hbias : (c2 * (A1 * P + c1 * η + s1 * t) - c1 * (A2 * P + c2 * η + s2 * t)) /
      (A1 * c2 - A2 * c1) - P = ((c2 * s1 - c1 * s2) / (A1 * c2 - A2 * c1)) * t := by
    field_simp [hΔ]
    ring
  refine ⟨hbias, ?_⟩
  have hdiff : (c2 * (A1 * P + c1 * η + s1 * t) - c1 * (A2 * P + c2 * η + s2 * t)) /
      (A1 * c2 - A2 * c1) - (P + (c2 * s1 - c1 * s2) / (A1 * c2 - A2 * c1) * ((t_lo + t_hi) / 2)) =
      ((c2 * s1 - c1 * s2) / (A1 * c2 - A2 * c1)) * (t - (t_lo + t_hi) / 2) := by
    linarith [hbias]
  rw [hdiff, abs_mul]
  have ht_abs : |t - (t_lo + t_hi) / 2| ≤ (t_hi - t_lo) / 2 := by
    rw [abs_le]
    constructor <;> linarith
  exact mul_le_mul_of_nonneg_left ht_abs (abs_nonneg _)

end Projects.P02

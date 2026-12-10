import Mathlib.Data.Real.Pi.Bounds
import Mathlib.Algebra.Module.LinearMap.Basic
import Mathlib.Algebra.Module.Pi
import Mathlib.Tactic

namespace OptoFormalCore

noncomputable section

def goldmannRadiusMm : ℝ := 153 / 100
def goldmannAreaMm2 : ℝ := Real.pi * goldmannRadiusMm ^ 2
def paPerMmHg : ℝ := 1333224 / 10000
def forcePerMmHgMN : ℝ := goldmannAreaMm2 * paPerMmHg / 1000

theorem goldmann_area_bounds : 73541 / 10000 < goldmannAreaMm2 ∧
    goldmannAreaMm2 < 73542 / 10000 := by
  unfold goldmannAreaMm2 goldmannRadiusMm
  constructor
  · calc
      _ < (3.141592 : ℝ) * (153 / 100) ^ 2 := by norm_num
      _ < _ := mul_lt_mul_of_pos_right Real.pi_gt_d6 (by norm_num)
  · calc
      _ < (3.1416 : ℝ) * (153 / 100) ^ 2 := mul_lt_mul_of_pos_right Real.pi_lt_d4 (by norm_num)
      _ < _ := by norm_num

theorem goldmann_mmHg_per_mN_bounds : 10199 / 10000 < 1 / forcePerMmHgMN ∧
    1 / forcePerMmHgMN < 10200 / 10000 := by
  obtain ⟨hlo, hhi⟩ := goldmann_area_bounds
  have hf : 0 < forcePerMmHgMN := by
    unfold forcePerMmHgMN paPerMmHg
    linarith
  rw [lt_div_iff hf, div_lt_iff hf]
  unfold forcePerMmHgMN paPerMmHg
  constructor <;> linarith

def applanationCompatible (a b_lo b_hi ε F : ℝ) : Set ℝ :=
  {P | ∃ b e, b_lo ≤ b ∧ b ≤ b_hi ∧ |e| ≤ ε ∧ F = a * P + b + e}

theorem single_applanation_sharp_interval (a b_lo b_hi ε F : ℝ)
    (ha : 0 < a) (hb : b_lo ≤ b_hi) (hε : 0 ≤ ε) :
    applanationCompatible a b_lo b_hi ε F =
      Set.Icc ((F - b_hi - ε) / a) ((F - b_lo + ε) / a) := by
  ext P
  change (∃ b e, b_lo ≤ b ∧ b ≤ b_hi ∧ |e| ≤ ε ∧ F = a * P + b + e) ↔
    (F - b_hi - ε) / a ≤ P ∧ P ≤ (F - b_lo + ε) / a
  rw [div_le_iff₀ ha, le_div_iff₀ ha]
  constructor
  · rintro ⟨b, e, hlo, hhi, he, rfl⟩
    obtain ⟨_, _⟩ := abs_le.mp he
    constructor <;> linarith
  · rintro ⟨hlo, hhi⟩
    let b := max b_lo (F - a * P - ε)
    have hb1 : b_lo ≤ b := le_max_left _ _
    have hb2 : F - a * P - ε ≤ b := le_max_right _ _
    have hb3 : b ≤ b_hi := max_le hb (by linarith)
    have hb4 : b ≤ F - a * P + ε := max_le (by linarith) (by linarith)
    refine ⟨b, F - a * P - b, hb1, hb3, abs_le.mpr ⟨?_, ?_⟩, by ring⟩ <;> linarith

theorem midpoint_minimax_optimal (lo hi : ℝ) (_h : lo ≤ hi) :
    let m := (lo + hi) / 2
    let r := (hi - lo) / 2
    max (m - lo) (hi - m) = r ∧
      ∀ x : ℝ, r ≤ max (x - lo) (hi - x) ∧
        (max (x - lo) (hi - x) = r ↔ x = m) := by
  dsimp only
  have hm : max ((lo + hi) / 2 - lo) (hi - (lo + hi) / 2) = (hi - lo) / 2 := by
    rw [show (lo + hi) / 2 - lo = (hi - lo) / 2 by ring,
      show hi - (lo + hi) / 2 = (hi - lo) / 2 by ring, max_self]
  refine ⟨hm, fun x => ⟨?_, ?_⟩⟩
  · linarith [le_max_left (x - lo) (hi - x), le_max_right (x - lo) (hi - x)]
  · constructor
    · intro hx
      linarith [le_max_left (x - lo) (hi - x), le_max_right (x - lo) (hi - x)]
    · rintro rfl
      exact hm

theorem equal_force_distinct_iop (a b_lo b_hi ε F : ℝ) (ha : 0 < a) (hb : b_lo ≤ b_hi)
    (hε : 0 ≤ ε) (h : b_lo < b_hi ∨ 0 < ε) :
    ∃ P1 P2, P1 ≠ P2 ∧ P1 ∈ applanationCompatible a b_lo b_hi ε F ∧
      P2 ∈ applanationCompatible a b_lo b_hi ε F := by
  have hlt : (F - b_hi - ε) / a < (F - b_lo + ε) / a := by
    apply div_lt_div_of_pos_right _ ha
    rcases h with h | h <;> linarith
  rw [single_applanation_sharp_interval a b_lo b_hi ε F ha hb hε]
  exact ⟨_, _, hlt.ne, ⟨le_rfl, hlt.le⟩, ⟨hlt.le, le_rfl⟩⟩

theorem dual_applanation_recovery_and_bound (a1 a2 c1 c2 P η e1 e2 F1 F2 : ℝ)
    (h1 : F1 = a1 * P + c1 * η + e1) (h2 : F2 = a2 * P + c2 * η + e2)
    (hΔ : a1 * c2 - a2 * c1 ≠ 0) :
    let Δ := a1 * c2 - a2 * c1
    let P_hat := (c2 * F1 - c1 * F2) / Δ
    P_hat - P = (c2 * e1 - c1 * e2) / Δ ∧
      |P_hat - P| ≤ (|c2| * |e1| + |c1| * |e2|) / |Δ| := by
  dsimp only
  have herr : (c2 * F1 - c1 * F2) / (a1 * c2 - a2 * c1) - P =
      (c2 * e1 - c1 * e2) / (a1 * c2 - a2 * c1) := by
    rw [h1, h2]
    field_simp [hΔ]
    ring
  refine ⟨herr, ?_⟩
  rw [herr, abs_div, ← abs_mul, ← abs_mul]
  exact div_le_div_of_nonneg_right (abs_sub _ _) (abs_nonneg _)

theorem dual_applanation_singular_failure (a1 a2 c1 c2 : ℝ)
    (hΔ : a1 * c2 - a2 * c1 = 0) (ha : (a1, a2) ≠ (0, 0)) :
    (∃ P1 η1 P2 η2 : ℝ, P1 ≠ P2 ∧
      (a1 * P1 + c1 * η1, a2 * P1 + c2 * η1) =
        (a1 * P2 + c1 * η2, a2 * P2 + c2 * η2)) ↔ (c1, c2) ≠ (0, 0) := by
  constructor
  · rintro ⟨P1, η1, P2, η2, hP, hF⟩ hc
    obtain ⟨rfl, rfl⟩ := Prod.ext_iff.mp hc
    obtain ⟨h1, h2⟩ := Prod.ext_iff.mp hF
    simp only [zero_mul, add_zero] at h1 h2
    exact ha (Prod.ext (by
      exact (mul_eq_zero.mp (by rw [mul_sub, h1, sub_self])).resolve_right (sub_ne_zero.mpr hP))
      (by
      exact (mul_eq_zero.mp (by rw [mul_sub, h2, sub_self])).resolve_right (sub_ne_zero.mpr hP)))
  · intro hc
    by_cases h : c1 = 0
    · have h' : c2 ≠ 0 := fun h' => hc (Prod.ext h h')
      exact ⟨c2, 0, 0, a2, h', Prod.ext (by simp [h]; simpa [h] using hΔ) (by ring)⟩
    · refine ⟨c1, 0, 0, a1, h, Prod.ext (by ring) ?_⟩
      change a2 * c1 + c2 * 0 = a2 * 0 + c2 * a1
      linear_combination -hΔ

theorem linear_row_space_unidentifiable {k m : ℕ} (B : (Fin k → ℝ) →ₗ[ℝ] (Fin m → ℝ))
    (a : Fin m → ℝ) (ha : a ∈ Set.range B) (P : ℝ) (θ0 : Fin k → ℝ) :
    ∃ (P' : ℝ) (θ' : Fin k → ℝ), P' ≠ P ∧ P • a + B θ0 = P' • a + B θ' := by
  rcases ha with ⟨θ, hθ⟩
  refine ⟨P + 1, θ0 - θ, by linarith, ?_⟩
  rw [map_sub, hθ, add_smul, one_smul]
  abel

end
end OptoFormalCore

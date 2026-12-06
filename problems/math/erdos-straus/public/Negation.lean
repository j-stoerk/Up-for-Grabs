import Mathlib.Data.Rat.Defs

theorem candidate :
    ¬ ∀ n : ℕ, 2 < n → ∃ x y z : ℕ, 1 ≤ x ∧ x < y ∧ y < z ∧
      (4 / n : ℚ) = 1 / x + 1 / y + 1 / z := by
  sorry

-- The negation of the statement in Challenge.lean. Proving it disproves the conjecture.

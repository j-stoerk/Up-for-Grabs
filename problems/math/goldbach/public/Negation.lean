import Mathlib.Data.Nat.Prime.Basic

theorem candidate :
    ¬ ∀ n : ℕ, 2 < n → Even n → ∃ p q, Prime p ∧ Prime q ∧ n = p + q := by
  sorry

-- The negation of the statement in Challenge.lean. Proving it disproves the conjecture.

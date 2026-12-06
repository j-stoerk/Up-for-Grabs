import Mathlib.Algebra.Group.Nat.Even
import Mathlib.Logic.Function.Iterate

theorem candidate :
    ¬ ∀ n : ℕ, n > 0 → ∃ m, (fun k => if Even k then k / 2 else 3 * k + 1)^[m] n = 1 := by
  sorry

-- The negation of the statement in Challenge.lean. Proving it disproves the conjecture.

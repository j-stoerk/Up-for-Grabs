-- Draft for human mathematical review. Derived from Formal Conjectures,
-- ErdosProblems/242.lean, Copyright 2025 The Formal Conjectures Authors,
-- distributed under the Apache License, Version 2.0.
import Mathlib.Data.Rat.Defs

theorem candidate (n : ℕ) (hn : 2 < n) :
    ∃ x y z : ℕ, 1 ≤ x ∧ x < y ∧ y < z ∧
      (4 / n : ℚ) = 1 / x + 1 / y + 1 / z := by
  sorry

import Mathlib.Algebra.Group.Nat.Even
import Mathlib.Logic.Function.Iterate

theorem candidate (n : ℕ) (hn : n > 0) :
    ∃ m, (fun k => if Even k then k / 2 else 3 * k + 1)^[m] n = 1 := by
  sorry

-- Statement from Formal Conjectures, Wikipedia/CollatzConjecture.lean, Copyright 2025 The Formal Conjectures Authors,
-- Apache License 2.0. Commit 4a79bdd806e9.

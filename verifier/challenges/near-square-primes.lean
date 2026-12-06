import Mathlib.Data.Nat.Prime.Basic
import Mathlib.Data.Set.Finite.Basic

theorem candidate :
    {n : ℕ | Prime (n ^ 2 + 1)}.Infinite := by
  sorry

-- Statement from Formal Conjectures, Wikipedia/PrimesAndPerfectSquares.lean, Copyright 2025 The Formal Conjectures Authors,
-- Apache License 2.0. Commit 4a79bdd806e9.

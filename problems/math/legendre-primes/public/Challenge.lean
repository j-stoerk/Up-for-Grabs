import Mathlib.Data.Nat.Prime.Basic
import Mathlib.Order.Interval.Set.Defs

theorem candidate :
    ∀ n : ℕ, n ≥ 1 → ∃ p ∈ Set.Ioo (n ^ 2) ((n + 1) ^ 2), Nat.Prime p := by
  sorry

-- Statement from Formal Conjectures, Wikipedia/LegendreConjecture.lean, Copyright 2025 The Formal Conjectures Authors,
-- Apache License 2.0. Commit 4a79bdd806e9.

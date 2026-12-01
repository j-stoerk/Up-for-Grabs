import Mathlib.Data.Nat.Basic

theorem candidate (n : Nat) : 0 + n = n := by
  exact Nat.zero_add n

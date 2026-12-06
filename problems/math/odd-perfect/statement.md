A perfect number equals the sum of its proper divisors, like 6 = 1 + 2 + 3 and 28 = 1 + 2 + 4 + 7 + 14. Euclid and Euler showed the even ones are exactly 2ᵖ⁻¹(2ᵖ − 1) with 2ᵖ − 1 prime. Whether an odd one exists is perhaps the oldest open problem in mathematics; any odd perfect number exceeds 10¹⁵⁰⁰.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting an odd perfect number, and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/Wikipedia/PerfectNumbers.lean), maintained by Google DeepMind under the Apache License 2.0.

Between 1 and 4 lies 3, between 4 and 9 lie 5 and 7, between 9 and 16 lie 11 and 13. Legendre conjectured that this never fails. It would follow from prime gaps of size √p, still far beyond what is known even assuming the Riemann hypothesis. It is another of Landau's four problems.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting an n ≥ 1 with no prime strictly between n² and (n + 1)², and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/Wikipedia/LegendreConjecture.lean), maintained by Google DeepMind under the Apache License 2.0.

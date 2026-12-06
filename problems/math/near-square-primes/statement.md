2, 5, 17, 37, 101 and 197 are all one more than a square. Landau listed in 1912 whether there are infinitely many such primes as one of four problems "unattackable at the present state of science". Iwaniec proved in 1978 that n² + 1 is infinitely often a product of at most two primes.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting a bound beyond which n² + 1 is never prime, and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/Wikipedia/PrimesAndPerfectSquares.lean), maintained by Google DeepMind under the Apache License 2.0.

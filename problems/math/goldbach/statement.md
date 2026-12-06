Every even number greater than 2 is the sum of two primes: 4 = 2 + 2, 28 = 5 + 23, 100 = 3 + 97. Goldbach proposed it in a 1742 letter to Euler. It has been checked by computer up to 4 × 10¹⁸, and its odd cousin, that every odd number above 5 is a sum of three primes, was proved by Helfgott in 2013.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting an even number greater than 2 that is not a sum of two primes, and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/Wikipedia/GoldbachConjecture.lean), maintained by Google DeepMind under the Apache License 2.0.

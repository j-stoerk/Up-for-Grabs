Twin primes are pairs such as 11 and 13, or 41 and 43. Zhang showed in 2013 that infinitely many prime pairs lie at most 70 million apart, and the Polymath project lowered that gap to 246. Closing it to 2 is one of Landau's four problems from 1912.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting a bound beyond which no twin primes exist, and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/Wikipedia/TwinPrimes.lean), maintained by Google DeepMind under the Apache License 2.0.

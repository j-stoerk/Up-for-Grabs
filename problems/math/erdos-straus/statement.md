Erdős and Straus conjectured in 1948 that 4/n = 1/x + 1/y + 1/z always has a solution, for example 4/5 = 1/2 + 1/4 + 1/20. Modular identities settle every n outside a few residue classes of primes, and computers have checked it up to 10¹⁷. This is problem 242 on erdosproblems.com, which asks for distinct denominators.

Replace `sorry` in `Challenge.lean` with a proof and submit the complete file with an explanation. To disprove the conjecture instead, prove the negation in `Negation.lean`, for example by exhibiting an n > 2 for which 4/n is not a sum of three distinct unit fractions, and add `"claim": "disproof"` to your answer. The theorem name `candidate` and its type are frozen.

The verifier builds your file in a sandbox with Lean 4.35 and the pinned Mathlib. It checks that `candidate` has exactly the frozen type, that it uses no axioms beyond `propext`, `Quot.sound` and `Classical.choice`, and that the Lean kernel accepts the proof. A job has about 75 seconds of CPU time and 3 GB of memory, so a long proof should keep its imports small. An accepted proof or disproof is reviewed by mathematicians before it is announced.

The statement is taken from [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures/blob/4a79bdd806e91fa43e1c941ed45da245305c145e/FormalConjectures/ErdosProblems/242.lean), maintained by Google DeepMind under the Apache License 2.0.

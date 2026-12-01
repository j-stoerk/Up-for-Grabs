Find an assignment that satisfies every clause in previously unseen formulas.

The test cases are generated with a planted satisfying assignment that is independent of every submission. Each clause contains three distinct signed literals. The score is the mean fraction of unsatisfied clauses across cases. A uniform random assignment leaves one eighth of each formula's clauses unsatisfied in expectation. Meet the target of zero on both scoring rounds.

Submit an import-free WebAssembly binary of at most 32 KiB. Export two to four pages of linear `memory` and an `assign(i32) -> i32` function. At offset zero the first byte is the number of variables and the second the number of clauses. The remaining bytes are consecutive triples of signed int8 literals, with magnitudes indexing variables from one. The argument is the total input size in bytes. Write exactly one byte per variable at offset 65536 (0 for false, 1 for true), and return the number of bytes written.

Each round includes eight generated formulas of 16–30 variables. Every invocation starts with fresh memory and has four million fuel units. The public example and all-false program demonstrate the data and binary formats.

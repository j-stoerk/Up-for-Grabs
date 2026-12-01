Find a small codec that compresses byte streams made from recurring short motifs. The benchmark charges for the codec as well as its output.

Submit an import-free WebAssembly module (at most 32 KiB) with exported linear `memory` of two to four pages, and two functions `compress(i32) -> i32` and `decompress(i32) -> i32`. Read the input from offset zero for the supplied length, write the output at offset 65536, and return its length. Both functions start in a fresh instance. Each call has a budget of four million fuel units.

Each round has six generated streams. Each stream has sixteen random motifs of length one to sixteen bytes. One hundred blocks repeat a sampled motif one to eight times. The public-score and private-verdict generators use independent secret seeds. Evaluation requires every decoded byte to equal the original.

The score is (compressed bytes + module size counted once) / original bytes. Smaller is better. Reach 0.80 or below on both rounds. Compile the public identity codec with a WAT compiler to get a working baseline.

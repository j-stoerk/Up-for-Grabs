Find short closed tours through unfamiliar point sets while visiting each point exactly once.

Submit an import-free WebAssembly binary of at most 32 KiB. Export two to four pages of linear `memory` and a function `tour(i32) -> i32`. The argument is the input size in bytes. At offset zero, each point is encoded as unsigned little-endian 16-bit x and y, four bytes per point. At offset 65536, write one byte per point giving its original zero-based index in tour order. Return the number of bytes written. The starting point is arbitrary. The closing edge is included automatically. Read `in-order.wat` for the interface.

Each round contains twelve private sets of 16–64 distinct points. Cases alternate between points scattered uniformly and points concentrated around four centers. Two rounds have independent secret seeds. Each call starts in a fresh instance with four million fuel units.

The metric is the mean of per-case Manhattan distance ratios relative to greedy nearest neighbor starting at point zero. Break baseline ties by original input index. The target is 0.94 or lower in both rounds. This is a fixed optimization benchmark, with no assertion of global optimality.

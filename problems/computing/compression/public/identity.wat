(module
  (memory (export "memory") 2 2)
  (func $copy (param $size i32) (result i32)
    (memory.copy (i32.const 65536) (i32.const 0) (local.get $size))
    (local.get $size))
  (export "compress" (func $copy))
  (export "decompress" (func $copy)))

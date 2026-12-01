(module
  (memory (export "memory") 2 2)
  (func (export "tour") (param $size i32) (result i32)
    (local $points i32)
    (local $i i32)
    (local.set $points (i32.shr_u (local.get $size) (i32.const 2)))
    (block $done (loop $each
      (br_if $done (i32.ge_u (local.get $i) (local.get $points)))
      (i32.store8 (i32.add (i32.const 65536) (local.get $i)) (local.get $i))
      (local.set $i (i32.add (local.get $i) (i32.const 1)))
      (br $each)))
    (local.get $points)))

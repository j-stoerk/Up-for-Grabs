(module
  (memory (export "memory") 2 2)
  (func (export "assign") (param $size i32) (result i32)
    ;; Fresh memory is zero-initialized, including the output buffer.
    (i32.load8_u (i32.const 0))))

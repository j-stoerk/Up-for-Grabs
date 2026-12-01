"""Evaluate a bounded, import-free WebAssembly codec on two hidden rounds."""

import base64
import binascii

import wasmtime as wasm


def decode(value, limit):
    if not isinstance(value, str) or len(value) > 4 * ((limit + 2) // 3):
        raise ValueError("Invalid binary size")
    try:
        result = base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("Invalid base64") from None
    if not 0 < len(result) <= limit:
        raise ValueError("Invalid binary size")
    return result


def invoke(engine, module, name, data):
    # A fresh instance for each call prevents a decoder from seeing either
    # the original plaintext or memory from another test case.
    store = wasm.Store(engine)
    store.set_limits(memory_size=4 * 65536, table_elements=1024, memories=1, instances=1)
    store.set_fuel(4_000_000)
    exports = wasm.Instance(store, module, []).exports(store)
    memory = exports.get("memory")
    fn = exports.get(name)
    if not isinstance(memory, wasm.Memory) or not isinstance(fn, wasm.Func):
        raise ValueError("Missing codec export")
    if memory.data_len(store) < 131072 or len(data) > 65536:
        raise ValueError("Invalid buffer size")
    memory.write(store, data, 0)
    length = fn(store, len(data))
    if type(length) is not int or not 1 <= length <= 65536:
        raise ValueError("Invalid output length")
    return bytes(memory.read(store, 65536, 65536 + length))


def wasm_module(encoded):
    code = decode(encoded, 32768)
    if code[:8] != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("Expected WebAssembly binary")
    config = wasm.Config()
    config.consume_fuel = True
    config.wasm_threads = False
    config.wasm_multi_memory = False
    engine = wasm.Engine(config)
    module = wasm.Module(engine, code)
    if module.imports:
        raise ValueError("Imports unavailable")
    return engine, module, len(code)


def evaluate(answer, rounds):
    engine, module, size = wasm_module(answer["wasm"])
    if not isinstance(rounds, list) or len(rounds) != 2:
        raise ValueError("Two rounds required")
    scores = []
    for batch in rounds:
        if not isinstance(batch, list) or not 1 <= len(batch) <= 16:
            raise ValueError("Invalid round length")
        original_size, packed_size = 0, size
        for sample in batch:
            raw = decode(sample, 32768)
            packed = invoke(engine, module, "compress", raw)
            if invoke(engine, module, "decompress", packed) != raw:
                raise ValueError("Round trip failed")
            original_size += len(raw)
            packed_size += len(packed)
        scores.append(packed_size / original_size)
    return {"passed": True, "score": scores[0], "complexity": size,
            "private_pass": scores[1] <= 0.8, "solved": max(scores) <= 0.8,
            "checks": ["lossless round trip", "fuel limit", "module bytes included"]}

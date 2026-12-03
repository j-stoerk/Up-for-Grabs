"""Build the Artificial Intelligence snapshots documented in ufg/data/sources/README.md.

Run python problems/prepare_ai_seeds.py DOWNLOADS ufg/data/sources.
"""

import argparse
import csv
import gzip
import hashlib
import io
from itertools import combinations, product
import json
import math
from pathlib import Path
import random
import re
from zipfile import ZipFile


SUBJECTS = {
    "abstract_algebra", "astronomy", "college_mathematics", "conceptual_physics", "econometrics",
    "formal_logic", "high_school_european_history", "high_school_geography", "high_school_macroeconomics",
    "high_school_mathematics", "high_school_microeconomics", "high_school_physics", "high_school_statistics",
    "high_school_us_history", "high_school_world_history", "logical_fallacies", "philosophy",
}
PROTOCOLS = {"Direct": 0, "afterThinking": 1}


def confidence(source):
    with ZipFile(source) as archive:
        for name in sorted(archive.namelist()):
            match = re.fullmatch(r"Results/([^/]+)/([^/]+)_LogProbs_(Direct|afterThinking)\.csv", name)
            if match is None:
                continue
            model, subject, protocol = match.groups()
            if subject not in SUBJECTS:
                continue
            with archive.open(name) as raw:
                rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                for index, row in enumerate(rows):
                    # Select questions consistently across models and prompt protocols.
                    if hashlib.sha256(row["question"].strip().encode()).digest()[0] % 2:
                        continue
                    probabilities = [float(row.get(letter) or 0) for letter in "abcd"]
                    if not all(math.isfinite(p) and 0 <= p <= 1 for p in probabilities):
                        continue
                    support = sum(probabilities)
                    if not support or support > 1.001 or row["answer"] not in {"0", "1", "2", "3"}:
                        continue
                    best = max(range(4), key=probabilities.__getitem__)
                    first, second, *_ = sorted(probabilities, reverse=True)
                    yield (f"{model}-{subject}-{protocol}-{index}", subject, round(first / support, 8),
                           round((first - second) / support, 8), round(min(1, support), 8),
                           PROTOCOLS[protocol], int(best == int(row["answer"])))


def transformer(source):
    with source.open(encoding="utf-8") as file:
        for row in map(json.loads, file):
            if not re.fullmatch(r"Gemstone-\d+x\d+", row["run_name"]):
                continue
            width, depth = row["width"], row["depth"]
            parameters, tokens, loss = row["params_active_precise"], row["tokens"], row["final_loss"]
            if not all(math.isfinite(v) and v > 0 for v in (width, depth, parameters, tokens, loss)):
                continue
            shape = f"{width:04}x{depth:02}"
            yield (f"{shape}-{row['step']}", shape, width / 1024, depth,
                   round(parameters / 1e9, 9), round(tokens / 1e9, 9), loss)


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


def update_cell(cell, signal, bias, coupling):
    output = 0.8 * math.tanh(cell)
    forget = sigmoid(bias + 0.7 * signal + coupling * output)
    admit = sigmoid(0.5 * signal - 0.8 * output - 1)
    proposal = math.tanh(signal + 0.4 * output)
    return forget * cell + admit * proposal


def lstm_memory():
    steps = (1, 2, 4, 8, 16, 24, 32)
    rng = random.Random(631127)
    shocks = [[rng.gauss(0, 1) for _ in range(max(steps))] for _ in range(160)]
    for bias, noise, coupling in product(range(8), range(6), (-1, 0, 1, 2)):
        stamp = f"{bias}-{noise}-{coupling}"
        bias, noise = bias / 2, noise / 4
        sum_squares = dict.fromkeys(steps, 0.0)
        for sample in shocks:
            cell, changed = 0.0, 0.0001
            for step, shock in enumerate(sample, 1):
                signal = noise * shock
                cell = update_cell(cell, signal, bias, coupling)
                changed = update_cell(changed, signal, bias, coupling)
                if step in sum_squares:
                    sum_squares[step] += ((changed - cell) / 0.0001) ** 2
        for step, total in sum_squares.items():
            yield f"{stamp}-{step}", stamp, bias, noise, coupling, step, f"{math.sqrt(total / len(shocks)):.12g}"


def preference(source):
    with gzip.open(source, "rt", encoding="utf-8") as file:
        for index, row in enumerate(map(json.loads, file)):
            votes = row["individual_preference"]
            if row["domain"] != "general" or row["language"] != "english" or len(votes) != 3:
                continue
            left, right = (re.findall(r"\w+", row[field].casefold()) for field in ("response1", "response2"))
            if not left or not right:
                continue
            context = row["context"]
            context_text = "\n".join(" ".join(turn["content"].casefold().split()) for turn in context)
            group = hashlib.sha256(context_text.encode()).hexdigest()[:20]
            if int(group[0], 16) % 2:
                continue
            scores = [vote["score"] for vote in votes]
            disagreement = sum(a != b for a, b in combinations(scores, 2)) / 3
            common = len(set(left) & set(right)) / len(set(left) | set(right))
            length = len(left) + len(right)
            yield (index, group, len(re.findall(r"\w+", context_text)), len(context), length,
                   round(abs(len(left) - len(right)) / length, 8), round(common, 8), abs(scores[0]),
                   round(disagreement, 8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    snapshots = [
        ("llm-confidence.csv", "confidence margin support reasoning correct", confidence(args.downloads / "llm-results.zip")),
        ("transformer-shape.csv", "width depth parameters tokens loss", transformer(args.downloads / "gemstones.jsonl")),
        ("lstm-memory.csv", "bias noise coupling steps retention", lstm_memory()),
        ("alignment-disagreement.csv", "context_words turns response_words imbalance overlap first_strength disagreement",
         preference(args.downloads / "preferences.jsonl.gz")),
    ]
    for filename, columns, records in snapshots:
        rows = list(records)
        if not rows or len({row[0] for row in rows}) != len(rows):
            raise ValueError(f"Missing records or duplicate IDs for {filename}")
        path = args.output / filename
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(["id", "group", *columns.split()])
            writer.writerows(rows)
        print(f"{filename}: {len(rows)} rows, {len({row[1] for row in rows})} groups, "
              f"sha256 {hashlib.sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()

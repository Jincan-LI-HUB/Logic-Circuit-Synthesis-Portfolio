"""Strict IWLS/native readers and an ASCII AIGER writer."""
from dataclasses import dataclass
from pathlib import Path
import re

OPS = {"AND2": 2, "OR2": 2, "NOT": 1}
DIGITS = re.compile(r"[01]+")


@dataclass(frozen=True)
class Truth:
    n: int
    columns: tuple[str, ...]

    @property
    def m(self):
        return len(self.columns)

    @property
    def assignments(self):
        return 1 << self.n


def read_truth(path):
    columns = tuple(Path(path).read_text(encoding="ascii").split())
    if not columns:
        raise ValueError("empty truth table")
    width = len(columns[0])
    if width & (width - 1) or any(len(c) != width or not DIGITS.fullmatch(c) for c in columns):
        raise ValueError("truth columns must have equal power-of-two lengths and binary symbols")
    return Truth(width.bit_length() - 1, columns)


def relaxed_target(n, costs):
    # One NOT plus balanced n-literal products and a balanced OR of <=2^n products.
    return 1 + costs["NOT"][1] + (n - 1).bit_length() * costs["AND2"][1] + n * costs["OR2"][1]


def write_native(path, truth, costs, target, milliseconds, memory_kib):
    if not 1 <= truth.n <= 20:
        raise ValueError("unsupported input count")
    if set(costs) != set(OPS) or any(len(costs[op]) != 2 for op in OPS) or any(
        type(c) is not int or not 0 < c <= 2**31 - 1 for op in OPS for c in costs[op]
    ):
        raise ValueError("gate costs must be positive signed 32-bit integers")
    if type(target) is not int or not 0 < target <= 2**31 - 1:
        raise ValueError("target must be a positive signed 32-bit integer")
    if any(type(x) is not int or not 0 < x < 2**63 for x in (milliseconds, memory_kib)):
        raise ValueError("resource budgets must be positive signed 64-bit integers")

    # IWLS text is descending minterm order with PI 1 in the least significant bit.
    # Native rows ascend with PI 1 in the most significant bit.
    reversals = [0]
    for _ in range(truth.n):
        reversals = [2 * r for r in reversals] + [2 * r + 1 for r in reversals]
    with Path(path).open("w", encoding="ascii") as out:
        out.write(f"{truth.n}\n{truth.m}\n")
        for start in range(0, truth.assignments, 4096):
            indices = reversals[start:start + 4096]
            out.write(" ".join("".join(c[~index] for c in truth.columns) for index in indices))
            out.write("\n" if start + 4096 >= truth.assignments else " ")
        for op in OPS:
            out.write(f"{costs[op][0]} {costs[op][1]}\n")
        out.write(f"{target}\n{milliseconds}\n{memory_kib}\n")


@dataclass
class Native:
    n: int
    gates: list
    outputs: list

    def metrics(self, costs):
        delay = [0] * (self.n + 1)
        area = 0
        for op, fanins in self.gates:
            a, d = costs[op]
            area += a
            delay.append(max(delay[v] for v in fanins) + d)
        return len(self.gates), area, max(delay[v] for v in self.outputs)


def read_native(path, n, m):
    def numbers(tokens):
        if any(not token.isascii() or not token.isdecimal() for token in tokens):
            raise ValueError("integer IDs must contain decimal digits")
        return [int(token) for token in tokens]

    with Path(path).open(encoding="ascii") as src:
        lines = (line.split() for line in src if line.strip())
        current = next(lines, [])
        gates = []
        for following in lines:
            ident = n + len(gates) + 1
            if len(current) < 2 or numbers([current[0]]) != [ident]:
                raise ValueError(f"expected gate ID {ident}")
            op = current[1]
            if op not in OPS:
                raise ValueError(f"unsupported gate {op}")
            args = numbers(current[2:])
            if len(args) != OPS[op]:
                raise ValueError(f"invalid {op} arity")
            if any(v >= ident for v in args):
                raise ValueError(f"forward gate reference at {ident}")
            gates.append((op, args))
            current = following
    outputs = numbers(current)
    if len(outputs) != m or any(v > n + len(gates) for v in outputs):
        raise ValueError("invalid output list")
    return Native(n, gates, outputs)


def write_aag(path, circuit):
    literals = [2 * i for i in range(circuit.n + 1)]
    depth = [0] * (circuit.n + 1)
    ands = []
    for op, fanins in circuit.gates:
        args = [literals[v] for v in fanins]
        if op == "NOT":
            literals.append(args[0] ^ 1)
            depth.append(depth[fanins[0]])
            continue
        is_or = op == "OR2"
        hi, lo = sorted((arg ^ is_or for arg in args), reverse=True)
        lhs = 2 * (circuit.n + len(ands) + 1)
        ands.append((lhs, hi, lo))
        literals.append(lhs ^ is_or)
        depth.append(max(depth[v] for v in fanins) + 1)
    n, m, a = circuit.n, len(circuit.outputs), len(ands)
    with Path(path).open("w", encoding="ascii") as out:
        out.write(f"aag {n+a} {n} 0 {m} {a}\n")
        out.writelines(f"{2*i}\n" for i in range(1, n + 1))
        out.writelines(f"{literals[v]}\n" for v in circuit.outputs)
        out.writelines(f"{lhs} {hi} {lo}\n" for lhs, hi, lo in ands)
    outputs = [literals[v] for v in circuit.outputs]
    return (a, max(depth[v] for v in circuit.outputs)), normalized_aig_metrics(n, ands, outputs)


def normalized_aig_metrics(inputs, ands, outputs):
    """Independently count reachable nodes after the pinned ABC reader's simplifications."""
    mapped = [2 * i for i in range(inputs + 1)]
    used_pairs = {}
    fanins = [None] * (inputs + 1)
    depth = [0] * (inputs + 1)
    for _, a, b in ands:
        a = mapped[a // 2] ^ (a & 1)
        b = mapped[b // 2] ^ (b & 1)
        if a == b or b == 1:
            node = a
        elif a == 1:
            node = b
        elif not a or not b or a == (b ^ 1):
            node = 0
        else:
            pair = tuple(sorted((a, b)))
            node = used_pairs.get(pair)
            if node is None:
                node = 2 * len(fanins)
                used_pairs[pair] = node
                fanins.append((a // 2, b // 2))
                depth.append(1 + max(depth[a // 2], depth[b // 2]))
        mapped.append(node)
    roots = [mapped[literal // 2] // 2 for literal in outputs]
    pending = roots.copy()
    reachable = set()
    while pending:
        node = pending.pop()
        if node > inputs and node not in reachable:
            reachable.add(node)
            pending.extend(fanins[node])
    return len(reachable), max(depth[node] for node in roots)

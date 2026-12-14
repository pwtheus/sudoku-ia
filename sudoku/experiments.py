"""Execute na raiz com python -m sudoku.experiments --help."""
import argparse
import json
import time
from pathlib import Path

import pandas as pd

from .kb import build_kb
from .lbm_solver import LogicalBoltzmannMachine
from .maxsat_repair import HEURISTICS, repair, violated_clauses

METHODS = ["ltn", "lbm", "ltn+maxsat", "lbm+maxsat"]


def load_benchmark(path: Path) -> pd.DataFrame:
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        *values, level = line.strip().split(",")
        if len(values) != 16 or level not in ("easy", "medium", "hard"):
            raise ValueError(f"Linha inválida: {line}")
        board = [list(map(int, values[i:i+4])) for i in range(0, 16, 4)]
        build_kb(board)
        rows.append(dict(board=board, difficulty=level))
    return pd.DataFrame(rows)


def run_one(board, method, timeout=120.0, seed=0, heuristic="degree", *, keep_trace=True):
    if method not in METHODS:
        raise ValueError(method)
    if method.startswith("ltn"):
        from .ltn_solver import solve as solve_ltn

    start = time.perf_counter()
    deadline = start + timeout
    clauses = build_kb(board)
    attempt = 0

    def solve(current):
        nonlocal attempt
        current_seed = seed + attempt
        attempt += 1
        if method.startswith("ltn"):
            return solve_ltn(current, max_iter=100, lr=0.15, seed=current_seed,
                             deadline=deadline, keep_trace=keep_trace)
        lbm = LogicalBoltzmannMachine(build_kb(current))
        return lbm.solve(current, n_restarts=2, n_steps=3500, seed=current_seed,
                         deadline=deadline, keep_trace=keep_trace)

    # Com limite zero, só há a primeira proposta, sem intervenção do MaxSAT.
    use_repair = method.endswith("+maxsat")
    result = repair(board, solve, clauses, heuristic, max_iter=3 if use_repair else 0,
                    seed=seed, verbose=False, deadline=deadline)
    elapsed = time.perf_counter() - start
    failed = violated_clauses(result["board"], clauses)
    history = result["history"]
    row = dict(method=method, heuristic=heuristic if use_repair else "-",
               seed=seed, solved=not failed, time=round(elapsed, 8),
               timeout=elapsed >= timeout, n_viol=len(failed),
               iters=sum(h["iters"] for h in history), n_repairs=result["n_repairs"],
               solution="".join(str(x) for line in result["board"] for x in line),
               sat=history[-1]["sat"], energy=history[-1]["energy"], history=history)
    for rule in range(5):
        row[f"R{rule+1}"] = sum(i // 112 == rule for i in failed)
    return row


def summarize(df):
    keys = ["method", "heuristic", "difficulty"]
    # Falhas contam nas outras médias, mas não nos passos até a solução.
    steps = df["iters"].where(df["solved"])
    metrics = ["solved", "time", "iters", "n_viol", "n_repairs"]
    return df.assign(iters=steps).groupby(keys)[metrics].mean()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--seed", "--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--heuristics", nargs="+", choices=HEURISTICS, default=["degree"])
    args = ap.parse_args()
    bench = load_benchmark(args.benchmark)
    if any(m.startswith("ltn") for m in args.methods):
        import torch
        from .ltn_solver import solve as solve_ltn

        torch.set_num_threads(1)
        solve_ltn([[0] * 4 for _ in range(4)], max_iter=1)  # inicializa o Adam
    rows, cases = [], {}
    for i, board in enumerate(bench.itertuples(), 1):
        for seed in args.seed:
            for method in args.methods:
                for h in args.heuristics if method.endswith("+maxsat") else ["degree"]:
                    save_trace = (method == "ltn+maxsat" and h not in cases
                                  and all(c["board_idx"] != i for c in cases.values()))
                    row = run_one(board.board, method, args.timeout, seed, h,
                                  keep_trace=save_trace)
                    history = row.pop("history")
                    row.update(board_idx=i, difficulty=board.difficulty)
                    rows.append(row)
                    # Primeiro reparo bem-sucedido de cada heurística em grades distintas.
                    if save_trace and row["n_repairs"] and row["solved"]:
                        cases[h] = dict(board_idx=i, seed=seed, initial=board.board,
                                        solved=row["solved"], history=history)
    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)
    if cases:
        args.out.with_suffix(".traces.json").write_text(json.dumps(cases, indent=2),
                                                       encoding="utf-8")
    print(summarize(df).to_string(na_rep="sem acertos"))
    print("A coluna iters mostra a média de passos apenas nas tentativas resolvidas.")


if __name__ == "__main__":
    main()

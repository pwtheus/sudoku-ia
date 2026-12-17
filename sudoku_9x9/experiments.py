"""Roda LTN, LBM e LTN/LBM + reparo MaxSAT num benchmark 9x9.

Na raiz do repositório:
    python -m sudoku_9x9.experiments --benchmark sudoku_9x9/data/benchmark_9x9.csv \\
        --out sudoku_9x9/results_9x9.csv --seed 0 --heuristics degree random greedy

Formato do benchmark: uma linha por tabuleiro, 81 valores (0 = vazio) e a
dificuldade (easy | medium | hard), separados por vírgula.
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from .kb import N, RULE_SIZE, build_kb
from .lbm_solver import LogicalBoltzmannMachine
from .maxsat_repair import HEURISTICS, repair, violated_clauses

METHODS = ["ltn", "lbm", "ltn+maxsat", "lbm+maxsat"]


def load_benchmark(path: Path) -> pd.DataFrame:
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        *values, level = line.strip().split(",")
        if len(values) != N * N or level not in ("easy", "medium", "hard"):
            raise ValueError(f"Linha inválida: {line[:60]}...")
        board = [list(map(int, values[i:i + N])) for i in range(0, N * N, N)]
        build_kb(board)                              # valida os valores
        rows.append(dict(board=board, difficulty=level))
    return pd.DataFrame(rows)


def run_one(board, method, timeout=120.0, seed=0, heuristic="degree", *,
            max_repairs=3, keep_trace=False, ltn_kwargs=None, lbm_kwargs=None):
    """Resolve um tabuleiro com `method` e devolve um dict com as métricas."""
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
        current_seed = seed + 1000 * attempt         # cada tentativa usa sementes novas
        attempt += 1
        if method.startswith("ltn"):
            return solve_ltn(current, seed=current_seed, deadline=deadline,
                             keep_trace=keep_trace, **(ltn_kwargs or {}))
        lbm = LogicalBoltzmannMachine(build_kb(current))
        return lbm.solve(current, seed=current_seed, deadline=deadline,
                         keep_trace=keep_trace, **(lbm_kwargs or {}))

    use_repair = method.endswith("+maxsat")
    result = repair(board, solve, clauses, heuristic, max_iter=max_repairs if use_repair else 0,
                    seed=seed, verbose=False, deadline=deadline)
    elapsed = time.perf_counter() - start
    failed = violated_clauses(result["board"], clauses)
    history = result["history"]
    row = dict(method=method, heuristic=heuristic if use_repair else "-", seed=seed,
               solved=not failed, time=round(elapsed, 4), timeout=elapsed >= timeout,
               n_viol=len(failed), iters=sum(h["iters"] for h in history),
               n_repairs=result["n_repairs"],
               solution="".join(str(x) for line in result["board"] for x in line),
               history=history)
    for rule in range(5):
        row[f"R{rule + 1}"] = sum(min(i // RULE_SIZE, 4) == rule for i in failed)
    return row


def summarize(df):
    keys = ["method", "heuristic", "difficulty"]
    steps = df["iters"].where(df["solved"])          # passos só nas tentativas resolvidas
    metrics = ["solved", "time", "iters", "n_viol", "n_repairs"]
    return df.assign(iters=steps).groupby(keys)[metrics].mean()


def main():
    ap = argparse.ArgumentParser(description="Experimentos do Sudoku 9x9 (bônus).")
    ap.add_argument("--benchmark", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    ap.add_argument("--timeout", type=float, default=120.0, help="segundos por execução")
    ap.add_argument("--seed", "--seeds", nargs="+", type=int, default=[0])
    ap.add_argument("--heuristics", nargs="+", choices=list(HEURISTICS), default=["degree"])
    ap.add_argument("--max-repairs", type=int, default=3)
    args = ap.parse_args()

    bench = load_benchmark(args.benchmark)
    if any(m.startswith("ltn") for m in args.methods):
        import torch
        torch.set_num_threads(1)
    rows = []
    for i, item in enumerate(bench.itertuples(), 1):
        for seed in args.seed:
            for method in args.methods:
                for h in args.heuristics if method.endswith("+maxsat") else ["degree"]:
                    row = run_one(item.board, method, args.timeout, seed, h,
                                  max_repairs=args.max_repairs)
                    row.pop("history")
                    row.update(board_idx=i, difficulty=item.difficulty)
                    rows.append(row)
                    print(f"[{i}/{len(bench)}] {item.difficulty:6s} {method:11s} {row['heuristic']:7s} "
                          f"seed={seed} resolvido={row['solved']} t={row['time']}s", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)
    print()
    print(summarize(df).to_string(na_rep="sem acertos"))
    print("A coluna iters mostra a média de passos apenas nas tentativas resolvidas.")


if __name__ == "__main__":
    main()

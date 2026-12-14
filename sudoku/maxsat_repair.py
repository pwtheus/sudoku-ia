"""Laço de reparo inspirado em MaxSAT (raciocínio simbólico sobre a KB).

Uso:
    from .maxsat_repair import repair
    result = repair(
        board     = [[1,0,0,0],[0,0,4,0],[0,3,0,0],[0,0,0,2]],
        solver_fn = lambda b: ltn_solve(b, max_iter=500),
        clauses   = build_kb(board),
        heuristic = 'degree',    # 'degree' | 'random' | 'greedy'
        max_iter  = 10,
    )
"""
from __future__ import annotations
import copy
import random
import time
from collections import Counter
from typing import List
from .kb import build_kb


def _eval_literal(board, lit):
    r, c, k, sign = lit
    cell = board[r - 1][c - 1]
    if cell == 0:
        return 0
    is_true = (cell == k)
    return int(is_true) if sign == +1 else int(not is_true)


def clause_satisfied(board, clause) -> bool:
    return any(_eval_literal(board, lit) for lit in clause)


def count_violations(board, clauses) -> int:
    return sum(1 for cl in clauses if not clause_satisfied(board, cl))


def violated_clauses(board, clauses) -> List[int]:
    return [i for i, cl in enumerate(clauses)
            if not clause_satisfied(board, cl)]


def _cells_of_clause(clause):
    seen = set()
    cells = []
    for (r, c, _, _) in clause:
        if (r, c) not in seen:
            seen.add((r, c))
            cells.append((r, c))
    return cells


def _degrees(board, clauses, violadas):
    # Uma célula que já está vazia na entrada não é uma pista a relaxar.
    return Counter((r, c) for i in violadas for r, c in _cells_of_clause(clauses[i])
                   if board[r - 1][c - 1])


def heuristic_degree(board, clauses, violadas, k=1):
    counts = _degrees(board, clauses, violadas)
    return [cell for cell, _ in counts.most_common(k)]


def heuristic_random(board, clauses, violadas, k=1, rng=None):
    cells = list(_degrees(board, clauses, violadas))
    return (rng or random).sample(cells, min(k, len(cells)))


def heuristic_greedy(board, clauses, violadas, k=1, *, proposal=None):
    candidates = list(_degrees(board, clauses, violadas))
    trial = copy.deepcopy(board if proposal is None else proposal)
    chosen = []
    for _ in range(min(k, len(candidates))):
        def remaining(cell):
            r, c = cell
            old = trial[r - 1][c - 1]
            trial[r - 1][c - 1] = 0
            score = count_violations(trial, clauses)
            trial[r - 1][c - 1] = old
            return score

        r, c = min(candidates, key=remaining)
        trial[r - 1][c - 1] = 0
        candidates.remove((r, c))
        chosen.append((r, c))
    return chosen


HEURISTICS = {"degree": heuristic_degree, "random": heuristic_random,
              "greedy": heuristic_greedy}


def repair(board, solver_fn, clauses=None, heuristic="degree",
           max_iter=10, k_reset=1, seed=0, verbose=True, *, deadline=None):
    """Relaxa pistas na entrada, mas mede sucesso sempre na KB original."""
    working = copy.deepcopy(board)
    if clauses is None:
        clauses = build_kb(board)
    select = HEURISTICS[heuristic]
    rng = random.Random(seed)
    history = []
    for step in range(max_iter + 1):
        result = solver_fn(copy.deepcopy(working))
        proposed = result["board"]
        failed = violated_clauses(proposed, clauses)
        reset = []
        expired = deadline is not None and time.perf_counter() >= deadline
        if failed and step < max_iter and not expired:
            options = {}
            if heuristic == "random":
                options["rng"] = rng
            if heuristic == "greedy":
                options["proposal"] = proposed
            reset = select(working, clauses, failed, k_reset, **options)
        history.append(dict(iter=step, n_viol=len(failed), reset_cells=reset,
                            board=proposed, trace=result.get("trace", []),
                            iters=result.get("iters", 0), sat=result.get("sat"),
                            energy=result.get("energy")))
        if verbose:
            print(step, "violações", len(failed), "reset", reset)
        if not reset:
            break
        for r, c in reset:
            working[r - 1][c - 1] = 0
    return dict(solved=not failed, board=proposed, n_repairs=step,
                n_viol=len(failed), history=history)

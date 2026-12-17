"""Reparo inspirado em MaxSAT para o Sudoku 9x9.

R1-R4 são cláusulas duras e as pistas (R5) são moles: quando o solver devolve
uma grade com cláusulas violadas, uma heurística escolhe qual pista relaxar, o
solver roda de novo, e o sucesso é sempre medido contra a KB ORIGINAL (com todas
as pistas). Não é um solver MaxSAT exato: é busca local sobre o conjunto de
pistas relaxadas. Mesma lógica do Sudoku 4x4; só a KB muda.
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
    if cell == 0:                 # célula vazia: nenhum literal é verdadeiro
        return 0
    is_true = (cell == k)
    return int(is_true) if sign == +1 else int(not is_true)


def clause_satisfied(board, clause) -> bool:
    return any(_eval_literal(board, lit) for lit in clause)


def count_violations(board, clauses) -> int:
    return sum(1 for cl in clauses if not clause_satisfied(board, cl))


def violated_clauses(board, clauses) -> List[int]:
    return [i for i, cl in enumerate(clauses) if not clause_satisfied(board, cl)]


def _cells_of_clause(clause):
    seen, cells = set(), []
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
    """As k pistas que aparecem em mais cláusulas violadas."""
    return [cell for cell, _ in _degrees(board, clauses, violadas).most_common(k)]


def heuristic_random(board, clauses, violadas, k=1, rng=None):
    """k pistas sorteadas entre as que participam de cláusulas violadas."""
    cells = list(_degrees(board, clauses, violadas))
    return (rng or random).sample(cells, min(k, len(cells)))


def heuristic_greedy(board, clauses, violadas, k=1):
    """Testa cada retirada e escolhe a que deixa menos conflitos definidos."""
    conflicts = [_cells_of_clause(clauses[i]) for i in violadas]
    chosen = []

    def remaining(cell):
        return sum(cell not in cells for cells in conflicts)

    for _ in range(k):
        candidates = dict.fromkeys((r, c) for cells in conflicts for r, c in cells
                                   if board[r - 1][c - 1])
        if not candidates:
            break
        best = min(candidates, key=remaining)
        chosen.append(best)
        conflicts = [cells for cells in conflicts if best not in cells]
    return chosen


HEURISTICS = {"degree": heuristic_degree, "random": heuristic_random,
              "greedy": heuristic_greedy}


def repair(board, solver_fn, clauses=None, heuristic="degree",
           max_iter=10, k_reset=1, seed=0, verbose=True, *, deadline=None):
    """Laço de reparo. solver_fn(board) -> dict com pelo menos 'board'."""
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
            options = {"rng": rng} if heuristic == "random" else {}
            reset = select(working, clauses, failed, k_reset, **options)
        history.append(dict(iter=step, n_viol=len(failed), reset_cells=reset,
                            board=proposed, trace=result.get("trace", []),
                            iters=result.get("iters", 0), sat=result.get("sat"),
                            energy=result.get("energy")))
        if verbose:
            print(f"  tentativa {step}: {len(failed)} cláusulas violadas, libera {reset}")
        if not reset:
            break
        for r, c in reset:
            working[r - 1][c - 1] = 0
    return dict(solved=not failed, board=proposed, n_repairs=step,
                n_viol=len(failed), history=history)

"""Solucionador exato (backtracking com bitmasks) usado como REFERÊNCIA.

Não faz parte dos métodos neurossimbólicos: serve para (i) gerar tabuleiros com
solução única, (ii) validar a KB e (iii) conferir as respostas dos solvers.
"""
from __future__ import annotations

import random
from typing import List, Optional

from .kb import BLOCK, N, block_of

FULL = (1 << N) - 1  # bits 0..8 = dígitos 1..9


def _bit_count(x: int) -> int:
    return bin(x).count("1")


def solve_exact(board: List[List[int]], limit: int = 1,
                rng: Optional[random.Random] = None):
    """Procura até `limit` soluções. Devolve a lista de grades (listas 9x9).

    Com rng, a ordem dos dígitos testados é sorteada (gera grades aleatórias).
    """
    grid = [row[:] for row in board]
    rows, cols, boxes = [0] * N, [0] * N, [0] * N
    empty = []
    for r in range(N):
        for c in range(N):
            k = grid[r][c]
            if k:
                bit = 1 << (k - 1)
                b = block_of(r + 1, c + 1) - 1
                if rows[r] & bit or cols[c] & bit or boxes[b] & bit:
                    return []                      # pistas já se contradizem
                rows[r] |= bit; cols[c] |= bit; boxes[b] |= bit
            else:
                empty.append((r, c))
    found: List[List[List[int]]] = []

    def search(todo):
        if len(found) >= limit:
            return
        if not todo:
            found.append([row[:] for row in grid])
            return
        # MRV: a célula livre com menos candidatos
        best, best_cand = None, None
        for idx, (r, c) in enumerate(todo):
            cand = FULL & ~(rows[r] | cols[c] | boxes[block_of(r + 1, c + 1) - 1])
            n = _bit_count(cand)
            if best is None or n < best_cand[0]:
                best, best_cand = idx, (n, cand)
                if n <= 1:
                    break
        n, cand = best_cand
        if n == 0:
            return
        r, c = todo[best]
        rest = todo[:best] + todo[best + 1:]
        digits = [d for d in range(N) if cand >> d & 1]
        if rng:
            rng.shuffle(digits)
        b = block_of(r + 1, c + 1) - 1
        for d in digits:
            bit = 1 << d
            grid[r][c] = d + 1
            rows[r] |= bit; cols[c] |= bit; boxes[b] |= bit
            search(rest)
            rows[r] &= ~bit; cols[c] &= ~bit; boxes[b] &= ~bit
            grid[r][c] = 0
            if len(found) >= limit:
                return

    search(empty)
    return found


def count_solutions(board, limit: int = 2) -> int:
    return len(solve_exact(board, limit))


def random_solution(rng: random.Random) -> List[List[int]]:
    return solve_exact([[0] * N for _ in range(N)], 1, rng)[0]

"""Gera tabuleiros 9x9 com SOLUÇÃO ÚNICA.

Uso (na raiz do repositório):
    python -m sudoku_9x9.gerar_benchmark --out sudoku_9x9/data/benchmark_9x9.csv

Parte de uma grade completa aleatória e vai apagando células enquanto a solução
continua única (conferida pelo solucionador exato de referencia.py), até chegar
ao nº de pistas pedido. Formato do CSV: 81 valores (0 = vazio) + dificuldade.
"""
from __future__ import annotations

import argparse
import random
from pathlib import Path

from .kb import N
from .referencia import count_solutions, random_solution

NIVEIS = {"easy": 40, "medium": 32, "hard": 26}   # nº de pistas por nível


def gerar(clues: int, rng: random.Random):
    grid = random_solution(rng)
    puzzle = [row[:] for row in grid]
    cells = [(r, c) for r in range(N) for c in range(N)]
    rng.shuffle(cells)
    left = N * N
    for r, c in cells:
        if left <= clues:
            break
        keep, puzzle[r][c] = puzzle[r][c], 0
        if count_solutions(puzzle, 2) != 1:       # perderia a unicidade: desfaz
            puzzle[r][c] = keep
        else:
            left -= 1
    return puzzle, grid


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--per-level", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    lines = []
    for level, clues in NIVEIS.items():
        for _ in range(args.per_level):
            puzzle, _ = gerar(clues, rng)
            lines.append(",".join(str(v) for row in puzzle for v in row) + "," + level)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(lines)} tabuleiros gravados em {args.out}")


if __name__ == "__main__":
    main()

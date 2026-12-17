"""Resolve UM tabuleiro 9x9 pela linha de comando.

Exemplos (na raiz do repositório):
    python -m sudoku_9x9                                  # exemplo fácil, LBM
    python -m sudoku_9x9 --example medium --method ltn
    python -m sudoku_9x9 --method lbm+maxsat --heuristic degree --file meu_tabuleiro.txt
    python -m sudoku_9x9 --board "530070000600195000098000060800060003400803001700020006060000280000419005000080079"
"""
from __future__ import annotations

import argparse
from pathlib import Path

from .experiments import METHODS, run_one
from .kb import N, format_board, is_solution, parse_board
from .maxsat_repair import HEURISTICS

DATA = Path(__file__).resolve().parent / "data" / "benchmark_9x9.csv"


def example_board(level: str):
    for line in DATA.read_text(encoding="utf-8").splitlines():
        *values, lv = line.strip().split(",")
        if lv == level:
            return [list(map(int, values[i:i + N])) for i in range(0, N * N, N)]
    raise SystemExit(f"Nível {level!r} não encontrado em {DATA}")


def main():
    ap = argparse.ArgumentParser(description="Sudoku 9x9 com LTN, LBM e MaxSAT (bônus).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--board", help="81 dígitos (0 ou . = vazio)")
    src.add_argument("--file", type=Path, help="arquivo de texto com o tabuleiro")
    src.add_argument("--example", choices=["easy", "medium", "hard"], default="easy",
                     help="primeiro tabuleiro desse nível em data/benchmark_9x9.csv")
    ap.add_argument("--method", choices=METHODS, default="lbm")
    ap.add_argument("--heuristic", choices=list(HEURISTICS), default="degree",
                    help="só vale nos métodos com +maxsat")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=120.0, help="segundos")
    ap.add_argument("--max-repairs", type=int, default=3)
    args = ap.parse_args()

    if args.board:
        board = parse_board(args.board)
    elif args.file:
        board = parse_board(args.file.read_text(encoding="utf-8"))
    else:
        board = example_board(args.example)

    print("Tabuleiro de entrada:")
    print(format_board(board))
    row = run_one(board, args.method, args.timeout, args.seed, args.heuristic,
                  max_repairs=args.max_repairs)
    sol = [[int(ch) for ch in row["solution"][i:i + N]] for i in range(0, N * N, N)]
    print(f"\nMétodo: {args.method}   semente: {args.seed}")
    print(format_board(sol))
    clues_ok = all(board[r][c] in (0, sol[r][c]) for r in range(N) for c in range(N))
    print(f"\nResolvido: {row['solved']}  |  grade válida: {is_solution(sol)}  |  "
          f"pistas originais respeitadas: {clues_ok}")
    print(f"Cláusulas violadas: {row['n_viol']}  |  reparos: {row['n_repairs']}  |  "
          f"passos: {row['iters']}  |  tempo: {row['time']} s")
    if not row["solved"]:
        print("Não convergiu dentro do limite. Tente outra --seed, aumente --timeout "
              "ou use um método com +maxsat.")
    raise SystemExit(0 if row["solved"] else 1)


if __name__ == "__main__":
    main()

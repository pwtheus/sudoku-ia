"""Geração programática da KB do Sudoku 4x4."""
from __future__ import annotations
from itertools import combinations
from numbers import Integral
from typing import List, Tuple

N = 4
BLOCK = 2
N_BLOCKS = 4
Literal = Tuple[int, int, int, int]
Clause  = List[Literal]


def block_cells(b: int) -> List[Tuple[int, int]]:
    """Retorna as 4 células do bloco b (1..4)."""
    r0 = ((b - 1) // BLOCK) * BLOCK
    c0 = ((b - 1) % BLOCK) * BLOCK
    return [(r0 + dr, c0 + dc) for dr in range(1, BLOCK + 1)
                                 for dc in range(1, BLOCK + 1)]


def block_of(r: int, c: int) -> int:
    """Bloco b (1..4) que contém a célula (r, c)."""
    return ((r - 1) // BLOCK) * BLOCK + ((c - 1) // BLOCK) + 1


VALUES = range(1, N + 1)


def _unique(clause):
    """Proíbe que dois literais positivos do mesmo grupo sejam verdadeiros."""
    return [[(r, c, k, -1) for r, c, k, _ in pair]
            for pair in combinations(clause, 2)]


def clause_cell_has_value(r, c):
    return [(r, c, k, 1) for k in VALUES]


def clause_cell_unique(r, c):
    return _unique(clause_cell_has_value(r, c))


def clause_row_has_value(r, k):
    return [(r, c, k, 1) for c in VALUES]


def clause_row_unique(r, k):
    return _unique(clause_row_has_value(r, k))


def clause_col_has_value(c, k):
    return [(r, c, k, 1) for r in VALUES]


def clause_col_unique(c, k):
    return _unique(clause_col_has_value(c, k))


def clause_block_has_value(b, k):
    return [(r, c, k, 1) for r, c in block_cells(b)]


def clause_block_unique(b, k):
    return _unique(clause_block_has_value(b, k))


def clause_prefilled(board):
    if len(board) != N or any(len(row) != N for row in board):
        raise ValueError("O tabuleiro precisa ter 4 linhas e 4 colunas.")
    clues = []
    for r, row in enumerate(board, 1):
        for c, k in enumerate(row, 1):
            if not isinstance(k, Integral) or isinstance(k, bool) or not 0 <= k <= N:
                raise ValueError("Use inteiros de 0 a 4.")
            if k:
                clues.append([(r, c, k, 1)])
    return clues


def build_kb(board: List[List[int]]) -> List[Clause]:
    """R1 a R4 ocupam 112 cláusulas cada, nessa ordem. R5 vem no fim."""
    clauses = []
    for group in (clause_cell_has_value, clause_row_has_value,
                  clause_col_has_value, clause_block_has_value):
        for i in VALUES:
            for j in VALUES:
                clause = group(i, j)
                clauses.append(clause)
                clauses.extend(_unique(clause))
    return clauses + clause_prefilled(board)


# DIMACS
def var_index(r: int, c: int, k: int) -> int:
    """(r,c,k) 1-indexado -> inteiro 1..64 para DIMACS."""
    return (r - 1) * (N * N) + (c - 1) * N + k

def write_cnf(clauses: List[Clause], path: str) -> None:
    """Exporta a KB para o formato DIMACS CNF.

    Formato de cada linha do arquivo:
        <lit1> <lit2> ... <litn> 0
    onde lit > 0 codifica x_{r,c,k} e lit < 0 codifica NOT x_{r,c,k}.

    Uso típico (validação cruzada com SAT solver externo):
        from sudoku.kb import build_kb, write_cnf
        kb = build_kb(board)
        write_cnf(kb, "sudoku.cnf")
        # depois: minisat sudoku.cnf resultado.txt

    Compatível com Minisat, Glucose, CryptoMiniSat e pySAT.
    """
    n_vars = N * N * N
    with open(path, "w") as f:
        f.write(f"p cnf {n_vars} {len(clauses)}\n")
        for cl in clauses:
            lits = []
            for (r, c, k, sign) in cl:
                idx = var_index(r, c, k)
                lits.append(idx if sign == +1 else -idx)
            f.write(" ".join(map(str, lits)) + " 0\n")
if __name__ == "__main__":
    print("KB sem pistas:", len(build_kb([[0] * N for _ in VALUES])), "cláusulas")

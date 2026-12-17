"""Geração programática da KB do Sudoku 9x9 (bônus).

Mesma construção do Sudoku 4x4, com N = 9 e blocos 3x3:
  * 9 x 9 x 9 = 729 variáveis x_{r,c,k} ("a célula (r,c) contém k");
  * cada regra (R1..R4) tem 81 grupos; cada grupo gera 1 cláusula "pelo menos
    um" (9 literais) e C(9,2) = 36 cláusulas binárias "no máximo um";
  * RULE_SIZE = 81 x 37 = 2997 cláusulas por regra, 4 x 2997 = 11 988 no total
    (324 de tamanho 9 + 11 664 binárias), mais uma unitária por pista (R5).
Nada é removido, nem as cláusulas repetidas (as binárias de linha/coluna que
caem dentro de um bloco aparecem em R2/R3 e de novo em R4).
"""
from __future__ import annotations

from itertools import combinations
from math import comb
from numbers import Integral
from typing import List, Tuple

N = 9
BLOCK = 3
N_BLOCKS = (N // BLOCK) ** 2          # 9 blocos 3x3
VALUES = range(1, N + 1)

# Literal = (r, c, k, sinal), com r, c, k em 1..9 e sinal = +1 (x) ou -1 (NOT x).
Literal = Tuple[int, int, int, int]
Clause = List[Literal]

RULE_SIZE = N * N * (1 + comb(N, 2))  # 81 x (1 + 36) = 2997 cláusulas por regra
N_BASE = 4 * RULE_SIZE                # 11 988 = R1..R4 (sem R5)


def block_cells(b: int) -> List[Tuple[int, int]]:
    """As 9 células do bloco b (1..9), em ordem de linha."""
    r0 = ((b - 1) // BLOCK) * BLOCK
    c0 = ((b - 1) % BLOCK) * BLOCK
    return [(r0 + dr, c0 + dc) for dr in range(1, BLOCK + 1)
                                 for dc in range(1, BLOCK + 1)]


def block_of(r: int, c: int) -> int:
    """Bloco b (1..9) que contém a célula (r, c)."""
    return ((r - 1) // BLOCK) * BLOCK + ((c - 1) // BLOCK) + 1


def _unique(clause: Clause) -> List[Clause]:
    """Proíbe dois literais positivos do mesmo grupo ao mesmo tempo (De Morgan)."""
    return [[(r, c, k, -1) for r, c, k, _ in pair] for pair in combinations(clause, 2)]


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


def _check_board(board) -> None:
    if len(board) != N or any(len(row) != N for row in board):
        raise ValueError(f"O tabuleiro precisa ter {N} linhas e {N} colunas.")
    for r, row in enumerate(board, 1):
        for c, k in enumerate(row, 1):
            if not isinstance(k, Integral) or isinstance(k, bool) or not 0 <= k <= N:
                raise ValueError(
                    f"Valor {k!r} inválido na célula ({r},{c}): use 0 (vazio) ou 1 a {N}.")


def clause_prefilled(board) -> List[Clause]:
    """R5: uma cláusula unitária [(r,c,k,+1)] por pista."""
    _check_board(board)
    return [[(r, c, k, 1)] for r, row in enumerate(board, 1)
            for c, k in enumerate(row, 1) if k]


def build_kb(board: List[List[int]]) -> List[Clause]:
    """KB = R1 U R2 U R3 U R4 U R5, nessa ordem. Total: 11 988 + nº de pistas.

    Cada regra ocupa RULE_SIZE posições seguidas; rule_of_clause usa isso para
    dizer de qual regra veio a cláusula de índice i.
    """
    clauses: List[Clause] = []
    for group in (clause_cell_has_value, clause_row_has_value,
                  clause_col_has_value, clause_block_has_value):
        for i in VALUES:
            for j in VALUES:
                clause = group(i, j)
                clauses.append(clause)
                clauses.extend(_unique(clause))
    return clauses + clause_prefilled(board)


def rule_of_clause(i: int, n_clauses: int | None = None) -> str:
    """Rótulo 'R1'..'R5' da i-ésima cláusula de build_kb (IndexError se fora)."""
    limite = N_BASE + N * N if n_clauses is None else n_clauses
    if not 0 <= i < limite:
        raise IndexError(f"Índice de cláusula {i} fora de 0..{limite - 1}.")
    return f"R{min(i // RULE_SIZE, 4) + 1}"


# --------------------------------------------------------------------------- #
# Tabuleiros: leitura, impressão e validade
# --------------------------------------------------------------------------- #
def parse_board(text: str) -> List[List[int]]:
    """Lê um tabuleiro de 81 dígitos. '0', '.' e '_' são células vazias.

    Aceita uma linha só (81 caracteres) ou 9 linhas; espaços, vírgulas e as
    linhas/colunas de moldura ('|', '-', '+') são ignorados, assim como as linhas
    que começam com '#' (comentários).
    """
    text = "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    chars = [ch for ch in text if ch in "0123456789._"]
    if len(chars) != N * N:
        raise ValueError(f"Esperava {N * N} células, encontrei {len(chars)}.")
    values = [0 if ch in "._" else int(ch) for ch in chars]
    board = [values[i:i + N] for i in range(0, N * N, N)]
    _check_board(board)
    return board


def format_board(board, empty: str = ".") -> str:
    """Texto 9x9 com moldura dos blocos 3x3."""
    sep = "+".join("-" * (2 * BLOCK + 1) for _ in range(N // BLOCK))
    lines = []
    for r, row in enumerate(board):
        if r and r % BLOCK == 0:
            lines.append(sep)
        cells = [str(v) if v else empty for v in row]
        groups = [" ".join(cells[i:i + BLOCK]) for i in range(0, N, BLOCK)]
        lines.append(" | ".join(groups))
    return "\n".join(lines)


def is_solution(board) -> bool:
    """True se a grade está completa e cada linha, coluna e bloco tem 1..9."""
    try:
        _check_board(board)
    except ValueError:
        return False
    full = set(VALUES)
    if any(set(row) != full for row in board):
        return False
    if any({board[r][c] for r in range(N)} != full for c in range(N)):
        return False
    for b in range(1, N_BLOCKS + 1):
        if {board[r - 1][c - 1] for r, c in block_cells(b)} != full:
            return False
    return True


# --------------------------------------------------------------------------- #
# DIMACS
# --------------------------------------------------------------------------- #
def var_index(r: int, c: int, k: int) -> int:
    """(r,c,k) 1-indexado -> inteiro 1..729 para DIMACS."""
    return (r - 1) * (N * N) + (c - 1) * N + k


def write_cnf(clauses: List[Clause], path: str) -> None:
    """Exporta a KB em DIMACS CNF (Minisat, Glucose, CryptoMiniSat, PySAT)."""
    with open(path, "w") as f:
        f.write(f"p cnf {N ** 3} {len(clauses)}\n")
        for cl in clauses:
            lits = [var_index(r, c, k) * sign for (r, c, k, sign) in cl]
            f.write(" ".join(map(str, lits)) + " 0\n")


if __name__ == "__main__":
    # Autoverificação rápida:  python -m sudoku_9x9.kb
    vazio = [[0] * N for _ in range(N)]
    kb = build_kb(vazio)
    n9 = sum(len(cl) == N for cl in kb)
    n2 = sum(len(cl) == 2 for cl in kb)
    assert len(kb) == 11_988 and (n9, n2) == (324, 11_664), "R1-R4 devem somar 11 988"
    print(f"KB sem pistas: {len(kb)} cláusulas ({n9} de tamanho {N} + {n2} binárias)  OK")

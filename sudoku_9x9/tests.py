"""Testes do Sudoku 9x9. Na raiz do repositório:

    python -m unittest sudoku_9x9.tests -v           # testes rápidos (~10 s)
    SUDOKU9_SLOW=1 python -m unittest sudoku_9x9.tests -v   # inclui resolver com LBM e LTN
"""
import os
import random
import tempfile
import unittest

from . import kb
from .kb import N, N_BASE, RULE_SIZE, build_kb, is_solution, parse_board, rule_of_clause
from .maxsat_repair import (HEURISTICS, count_violations, repair, violated_clauses)
from .referencia import count_solutions, random_solution, solve_exact

PUZZLE = ("530070000600195000098000060800060003400803001700020006060000280000419005000080079")


class TestKB(unittest.TestCase):
    def test_contagens(self):
        vazio = [[0] * N for _ in range(N)]
        clauses = build_kb(vazio)
        self.assertEqual(RULE_SIZE, 2997)
        self.assertEqual(len(clauses), N_BASE)
        self.assertEqual(N_BASE, 11_988)
        self.assertEqual(sum(len(c) == 9 for c in clauses), 324)
        self.assertEqual(sum(len(c) == 2 for c in clauses), 11_664)

    def test_r5_e_regra_da_clausula(self):
        board = parse_board(PUZZLE)
        pistas = sum(v > 0 for row in board for v in row)
        clauses = build_kb(board)
        self.assertEqual(len(clauses), N_BASE + pistas)
        self.assertEqual(rule_of_clause(0), "R1")
        self.assertEqual(rule_of_clause(RULE_SIZE), "R2")
        self.assertEqual(rule_of_clause(3 * RULE_SIZE), "R4")
        self.assertEqual(rule_of_clause(N_BASE), "R5")
        with self.assertRaises(IndexError):
            rule_of_clause(len(clauses), len(clauses))

    def test_valores_invalidos(self):
        for bad in (10, -1, 2.5, "3", True):
            board = [[0] * N for _ in range(N)]
            board[0][0] = bad
            with self.assertRaises(ValueError):
                build_kb(board)
        with self.assertRaises(ValueError):
            build_kb([[0] * N] * (N - 1))
        with self.assertRaises(ValueError):
            parse_board("123")

    def test_semantica_solucao_satisfaz_e_erro_viola(self):
        board = parse_board(PUZZLE)
        sol = solve_exact(board)[0]
        self.assertTrue(is_solution(sol))
        clauses = build_kb(board)
        self.assertEqual(count_violations(sol, clauses), 0)
        errada = [row[:] for row in sol]
        errada[0][0], errada[0][1] = errada[0][1], errada[0][0]      # troca duas células
        self.assertFalse(is_solution(errada))
        self.assertGreater(count_violations(errada, clauses), 0)
        por_regra = {rule_of_clause(i, len(clauses)) for i in violated_clauses(errada, clauses)}
        self.assertTrue(por_regra & {"R2", "R3", "R4", "R5"})

    def test_dimacs(self):
        board = parse_board(PUZZLE)
        clauses = build_kb(board)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.cnf")
            kb.write_cnf(clauses, path)
            lines = open(path).read().splitlines()
        self.assertEqual(lines[0], f"p cnf 729 {len(clauses)}")
        self.assertEqual(len(lines), len(clauses) + 1)
        usados = {abs(int(t)) for ln in lines[1:] for t in ln.split()[:-1]}
        self.assertTrue(usados <= set(range(1, 730)))


class TestReferencia(unittest.TestCase):
    def test_solucao_unica_e_gerador(self):
        board = parse_board(PUZZLE)
        self.assertEqual(count_solutions(board), 1)
        grade = random_solution(random.Random(1))
        self.assertTrue(is_solution(grade))
        vazio = [[0] * N for _ in range(N)]
        self.assertEqual(count_solutions(vazio, 2), 2)      # tabuleiro vazio: várias soluções
        contraditorio = parse_board("11" + "0" * 79)
        self.assertEqual(count_solutions(contraditorio), 0)


class TestReparo(unittest.TestCase):
    def test_laco_libera_pista_errada(self):
        """Solver de mentira que ignora a pista (1,1)=9 e devolve a solução do tabuleiro sem ela."""
        board = parse_board(PUZZLE)
        sol = solve_exact(board)[0]
        torto = [row[:] for row in board]
        torto[0][0] = 9                                     # pista errada (a certa seria 5)
        clauses = build_kb(torto)

        def solver(b):
            grade = [row[:] for row in sol]                 # grade completa e válida...
            grade[0][0] = b[0][0] or sol[0][0]              # ...que obedece à pista (1,1) se ela existir
            return {"board": grade}

        for h in HEURISTICS:
            res = repair(torto, solver, clauses, h, max_iter=3, verbose=False)
            first = res["history"][0]["reset_cells"]
            self.assertEqual(len(first), 1, h)
            if h != "random":                               # degree e greedy acham a pista culpada
                self.assertEqual(first, [(1, 1)], h)
                self.assertEqual(res["n_repairs"], 1, h)
            else:
                self.assertGreaterEqual(res["n_repairs"], 1)
            # a pista (errada) liberada ainda conta na KB original: a conferência final falha em R5
            self.assertFalse(res["solved"], h)


@unittest.skipUnless(os.environ.get("SUDOKU9_SLOW"), "defina SUDOKU9_SLOW=1 para rodar")
class TestSolvers(unittest.TestCase):
    def setUp(self):
        self.board = parse_board(PUZZLE)

    def test_lbm_resolve(self):
        from .lbm_solver import LogicalBoltzmannMachine
        lbm = LogicalBoltzmannMachine(build_kb(self.board))
        r = lbm.solve(self.board, seed=0, keep_trace=False)
        self.assertTrue(r["converged"])
        self.assertEqual(r["board"], solve_exact(self.board)[0])

    def test_lbm_energia_confere(self):
        from .lbm_solver import LogicalBoltzmannMachine, board_to_state
        lbm = LogicalBoltzmannMachine(build_kb(self.board))
        x = board_to_state(self.board, rng=0)
        self.assertEqual(lbm.energy(x), lbm.lam * lbm.n_violations(x))

    def test_ltn_resolve(self):
        from .ltn_solver import solve
        r = solve(self.board, seed=0, keep_trace=False)
        self.assertTrue(r["converged"])
        self.assertEqual(r["board"], solve_exact(self.board)[0])


if __name__ == "__main__":
    unittest.main()

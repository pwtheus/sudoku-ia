import unittest
from collections import Counter
from itertools import product

from sudoku.kb import build_kb, var_index
from sudoku.maxsat_repair import count_violations

EMPTY = [[0] * 4 for _ in range(4)]
VALID = [[1, 2, 3, 4], [3, 4, 1, 2], [2, 1, 4, 3], [4, 3, 2, 1]]


class TestKB(unittest.TestCase):
    def test_contagem(self):
        kb = build_kb(EMPTY)
        self.assertEqual(Counter(map(len, kb)), {4: 64, 2: 384})
        ids = {var_index(*p) for p in product(range(1, 5), repeat=3)}
        self.assertEqual(ids, set(range(1, 65)))
        self.assertEqual(len(build_kb(VALID)), 464)

    def test_regras(self):
        kb = build_kb(VALID)
        self.assertEqual(count_violations(VALID, kb), 0)
        for start in range(0, 448, 112):
            self.assertGreater(count_violations(EMPTY, kb[start:start+112]), 0)
        # Quadrado latino com linhas e colunas corretas, mas blocos inválidos.
        latin = [[(i + j) % 4 + 1 for j in range(4)] for i in range(4)]
        self.assertEqual(count_violations(latin, kb[:336]), 0)
        self.assertGreater(count_violations(latin, kb[336:448]), 0)
        self.assertEqual(count_violations(latin, kb[448:]), 10)

    def test_entrada(self):
        for board in ([], [[0] * 3] * 4, [[5] * 4] * 4, [[1.5] * 4] * 4):
            with self.assertRaises(ValueError):
                build_kb(board)


class TestSolvers(unittest.TestCase):
    def test_ltn_gradiente(self):
        import torch
        from sudoku.ltn_solver import LTNSudoku, ltn_loss, satisfaction
        model = LTNSudoku()
        loss = ltn_loss(model, VALID)
        loss.backward()
        grad = model.x_tensor.grad
        self.assertTrue(torch.isfinite(grad).all())
        self.assertLess(grad[0, 0, 0].item(), 0)
        with torch.no_grad():
            mask = torch.tensor(VALID).unsqueeze(-1) == torch.arange(1, 5)
            model.x_tensor.copy_(torch.where(mask, 15.0, -15.0))
            self.assertGreater(satisfaction(model).item(), 0.99)

    def test_energia(self):
        from sudoku.lbm_solver import LogicalBoltzmannMachine, board_to_state
        m = LogicalBoltzmannMachine(build_kb(VALID))
        x = board_to_state(VALID)
        self.assertEqual(m.energy(x), 0)
        x[0] = 0
        self.assertEqual(m.n_violations(x), 5)
        self.assertEqual(m.energy(x), 50)
        x[0] = 1
        y, energy, trace = m.sample(1 - x, n_steps=200, rng=17)
        self.assertEqual(energy, m.energy(y))
        self.assertEqual(energy, min(e for _, e, _ in trace))

    def test_solvers(self):
        from sudoku.lbm_solver import LogicalBoltzmannMachine
        from sudoku.ltn_solver import solve
        board = [row[:] for row in VALID]
        board[0][1] = 0
        kb = build_kb(board)
        for result in (solve(board, max_iter=150, lr=0.15),
                       LogicalBoltzmannMachine(kb).solve(board, n_steps=500)):
            self.assertEqual(result["board"], VALID)
            self.assertEqual(len(result["trace"]), result["iters"] + 1)
            self.assertTrue(result["converged"])
        self.assertEqual(board[0][1], 0)


class TestReparo(unittest.TestCase):
    def test_heuristicas(self):
        from sudoku.maxsat_repair import HEURISTICS, repair
        wrong = [row[:] for row in VALID]
        wrong[0][0] = 2
        for h in HEURISTICS:
            answers = iter([wrong, VALID])
            result = repair(VALID, lambda b: {"board": next(answers)},
                            heuristic=h, verbose=False)
            self.assertTrue(result["solved"])
            self.assertEqual(result["n_repairs"], 1)
            self.assertEqual(len(result["history"][0]["reset_cells"]), 1)
            self.assertEqual(result["history"][1]["reset_cells"], [])

    def test_pista_inconsistente(self):
        from sudoku.maxsat_repair import repair
        wrong = [row[:] for row in VALID]
        wrong[0][0] = 2
        result = repair(wrong, lambda b: {"board": VALID}, verbose=False)
        self.assertFalse(result["solved"])
        self.assertEqual(result["n_viol"], 1)
        self.assertEqual(result["n_repairs"], 1)
        self.assertEqual(wrong[0][0], 2)

    def test_benchmark(self):
        from pathlib import Path
        from sudoku.experiments import load_benchmark, run_one
        df = load_benchmark(Path("data/benchmark.csv"))
        self.assertEqual(df.difficulty.value_counts().to_dict(),
                         {"easy": 10, "medium": 10, "hard": 10})
        self.assertEqual(df.board.astype(str).nunique(), 30)
        self.assertEqual(len(load_benchmark(Path("data/sample_boards.csv"))), 6)
        for method in ("ltn", "lbm"):
            self.assertTrue(run_one(VALID, method)["solved"])
            result = run_one(EMPTY, method, timeout=0)
            self.assertTrue(result["timeout"])
            self.assertEqual(result["iters"], 0)

    def test_escolha_de_pistas(self):
        from random import Random
        from sudoku.maxsat_repair import (heuristic_degree, heuristic_greedy,
                                           heuristic_random, violated_clauses)
        board = [row[:] for row in VALID]
        board[0][0] = 2
        kb = build_kb(EMPTY)
        failed = violated_clauses(board, kb)
        self.assertEqual(heuristic_degree(board, kb, failed), [(1, 1)])
        self.assertEqual(heuristic_greedy(board, kb, failed), [(1, 1)])
        sample = heuristic_random(board, kb, failed, k=2, rng=Random(1))
        self.assertEqual(len(set(sample)), 2)
        involved = {(r, c) for i in failed for r, c, _, _ in kb[i]}
        self.assertTrue(set(sample) <= involved)
        self.assertEqual(board[0][0], 2)

    def test_greedy_reavalia_conflitos(self):
        from sudoku.maxsat_repair import heuristic_greedy, violated_clauses
        # A primeira retirada já cobre os dois conflitos entre A e B.
        a, b, c, d = [(1, j, 1, -1) for j in range(1, 5)]
        clauses = [[a, b], [a, b], [c, d]]
        board = [[1] * 4 for _ in range(4)]
        failed = violated_clauses(board, clauses)
        self.assertEqual(heuristic_greedy(board, clauses, failed, 2), [(1, 1), (1, 3)])
        self.assertEqual(heuristic_greedy(EMPTY, clauses, failed), [])


class TestExperimentos(unittest.TestCase):
    def test_media_de_passos(self):
        import pandas as pd
        from sudoku.experiments import summarize
        rows = pd.DataFrame(dict(method=["lbm"] * 3, heuristic=["-"] * 3,
                                 difficulty=["easy", "easy", "hard"],
                                 solved=[True, False, False], time=[1, 3, 4],
                                 iters=[10, 100, 100], n_viol=[0, 2, 3], n_repairs=[0, 0, 0]))
        summary = summarize(rows)
        easy = summary.loc[("lbm", "-", "easy")]
        self.assertEqual(easy["iters"], 10)
        self.assertEqual(easy["solved"], 0.5)
        self.assertEqual(easy["time"], 2)
        self.assertTrue(pd.isna(summary.loc[("lbm", "-", "hard"), "iters"]))
        self.assertEqual(rows["iters"].tolist(), [10, 100, 100])

    def test_lbm_sem_historico_detalhado(self):
        from sudoku.lbm_solver import LogicalBoltzmannMachine
        lbm = LogicalBoltzmannMachine(build_kb(EMPTY))
        for steps in (0, 20):
            full = lbm.solve(EMPTY, n_restarts=2, n_steps=steps)
            short = lbm.solve(EMPTY, n_restarts=2, n_steps=steps, keep_trace=False)
            self.assertEqual(short["trace"], [])
            self.assertEqual(short["iters"], 2 * steps)
            for key in ("board", "iters", "energy", "n_viol", "converged"):
                self.assertEqual(short[key], full[key])

    def test_ltn_sem_historico_detalhado(self):
        from sudoku.ltn_solver import solve
        full = solve(EMPTY, max_iter=4)
        short = solve(EMPTY, max_iter=4, keep_trace=False)
        self.assertEqual(short["trace"], [])
        for key in ("board", "iters", "sat", "n_viol", "converged"):
            self.assertEqual(short[key], full[key])

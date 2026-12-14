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

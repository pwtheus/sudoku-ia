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

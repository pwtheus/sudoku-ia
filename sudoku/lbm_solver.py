"""LBM com uma penalidade por cláusula e amostragem por recozimento simulado."""
import math
import time

import numpy as np

from .kb import N, var_index


class LogicalBoltzmannMachine:
    def __init__(self, clauses, lam=10.0):
        self.clauses = clauses
        self.lam = lam
        self._clause_idx = self._precompute()
        self.occurrences = [[] for _ in range(N**3)]
        for j, clause in enumerate(self._clause_idx):
            for i, sign in clause:
                self.occurrences[i].append((j, sign))

    def _precompute(self):
        return [[(var_index(r, c, k) - 1, sign) for r, c, k, sign in clause]
                for clause in self.clauses]

    def clause_violation(self, x, i):
        return math.prod(1.0 - x[j] if sign > 0 else x[j]
                         for j, sign in self._clause_idx[i])

    def energy(self, x):
        return self.lam * sum(self.clause_violation(x, i) for i in range(len(self.clauses)))

    def n_violations(self, x):
        return sum(self.clause_violation(x, i) > 0 for i in range(len(self.clauses)))

    def sample(self, x_init, n_steps=20_000, tau_init=5.0, tau_final=0.05,
               rng=None, *, free=None, deadline=None, keep_trace=True):
        """Sem o histórico completo, devolve só o último passo para a contagem."""
        rng = np.random.default_rng(rng)
        x = np.asarray(x_init, dtype=int).tolist()
        if free is None:
            free = range(len(x))
        # A troca de um bit só altera as cláusulas em que ele aparece.
        hits = [sum(x[i] == (sign > 0) for i, sign in clause)
                for clause in self._clause_idx]
        violations = hits.count(0)
        best, minimum = x.copy(), violations
        trace = [(0, self.lam * violations, violations)] if keep_trace else []
        step = 0
        tau = tau_init
        cooling = (tau_final / tau_init) ** (1 / max(1, n_steps - 1))
        while step < n_steps:
            if not minimum or not len(free) or (deadline and time.perf_counter() >= deadline):
                break
            step += 1
            i = free[rng.integers(len(free))]
            flip = 1 - 2 * x[i]
            delta = 0
            for j, sign in self.occurrences[i]:
                delta += int(hits[j] + flip * sign == 0) - int(hits[j] == 0)
            if delta <= 0 or rng.random() < math.exp(-self.lam * delta / tau):
                x[i] += flip
                for j, sign in self.occurrences[i]:
                    hits[j] += flip * sign
                violations += delta
                if violations < minimum:
                    best, minimum = x.copy(), violations
            if keep_trace:
                trace.append((step, self.lam * violations, violations))
            tau *= cooling
        if not keep_trace:
            trace.append((step, self.lam * violations, violations))
        return np.array(best), self.lam * minimum, trace

    def solve(self, board, n_restarts=3, n_steps=20_000, seed=0, *, deadline=None,
              keep_trace=True):
        rng = np.random.default_rng(seed)
        free = np.flatnonzero(np.repeat(np.asarray(board).ravel() == 0, N)).tolist()
        trace = []
        total_steps = 0
        best_energy = math.inf
        for restart in range(n_restarts):
            initial = board_to_state(board, rng=rng)
            x, energy, steps = self.sample(initial, n_steps, tau_init=self.lam,
                                           rng=rng, free=free, deadline=deadline,
                                           keep_trace=keep_trace)
            total_steps += steps[-1][0]
            if keep_trace:
                trace.extend((restart, *s) for s in steps)
            if energy < best_energy:
                best, best_energy = x, energy
            if best_energy == 0 or not free or (deadline and time.perf_counter() >= deadline):
                break
        return dict(x=best, board=state_to_board(best, board), energy=best_energy,
                    n_viol=self.n_violations(best), trace=trace,
                    iters=total_steps, converged=best_energy == 0)


def board_to_state(board, noise=0.1, rng=None):
    rng = np.random.default_rng(rng)
    clues = np.asarray(board)[..., None]
    bits = clues == np.arange(1, N + 1)
    noise_bits = rng.random(bits.shape) < noise
    return np.where(clues == 0, noise_bits, bits).astype(int).ravel()


def state_to_board(x, original):
    values = np.asarray(x).reshape(N, N, N).argmax(axis=2) + 1
    return np.where(np.asarray(original) > 0, original, values).tolist()

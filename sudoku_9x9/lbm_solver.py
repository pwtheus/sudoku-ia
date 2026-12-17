"""LBM para Sudoku 9x9: energia lógica + amostragem por recozimento simulado.

Cada cláusula C_i vira phi_i(x) = prod_{l in C_i} (1 - val_x(l)), que vale 0 se
a cláusula é satisfeita e 1 se é violada (x binário). A energia é
E(x) = lambda * sum_i phi_i(x) e p(x) ∝ exp(-E(x)).  Amostramos com
Metropolis-Hastings e temperatura decrescente (simulated annealing).

Dois tipos de proposta (parâmetro `move`):
  * "bit"  : inverte um bit livre (igual ao 4x4). Com 729 bits isso quase sempre
             quebra R1 ("exatamente um número na célula") e a busca é muito lenta;
  * "cell" : troca o dígito de uma célula livre (desliga o bit antigo e liga o
             novo, numa única proposta). R1 continua satisfeita e a busca fica só
             sobre R2-R4. É o padrão no 9x9. A regra de aceitação é a mesma.
As células com pista ficam fixas (evidência, como as unidades observadas de uma RBM).
"""
from __future__ import annotations

import math
import time

import numpy as np

from .kb import N, block_of, var_index


class LogicalBoltzmannMachine:
    def __init__(self, clauses, lam=10.0):
        self.clauses = clauses
        self.lam = lam
        self._clause_idx = [[(var_index(r, c, k) - 1, sign) for r, c, k, sign in clause]
                            for clause in clauses]
        self.occurrences = [[] for _ in range(N ** 3)]
        for j, clause in enumerate(self._clause_idx):
            for i, sign in clause:
                self.occurrences[i].append((j, sign))

    # ---- energia (definição direta, usada para conferir) ------------------- #
    def clause_violation(self, x, i):
        return math.prod(1.0 - x[j] if sign > 0 else x[j] for j, sign in self._clause_idx[i])

    def energy(self, x):
        return self.lam * sum(self.clause_violation(x, i) for i in range(len(self.clauses)))

    def n_violations(self, x):
        return sum(self.clause_violation(x, i) > 0 for i in range(len(self.clauses)))

    # ---- amostragem -------------------------------------------------------- #
    def sample(self, x_init, n_steps=300_000, tau_init=7.0, tau_final=7.0, rng=None, *,
               free_cells=None, move="cell", deadline=None, keep_trace=True,
               trace_every=1000):
        """SA com Metropolis. Devolve (melhor x, melhor energia, trace, passos).

        free_cells: lista de células (r, c) 0-indexadas que podem mudar (as sem pista).
        A temperatura decai geometricamente de tau_init a tau_final. Para ao achar E = 0.
        Como E = lambda * (nº de cláusulas violadas), só importa a razão lambda / tau.
        Padrão do 9x9: tau = 7 constante com lambda = 10 (calibrado nos tabuleiros de
        data/benchmark_9x9.csv: com tau <= 4 a cadeia congelou em mínimos locais nos
        médios; tau entre 7 e 8 foi o que resolveu mais rápido. O 4x4 usava um
        resfriamento de 10 a 0,05, frio demais aqui).
        trace = [(passo, energia, violações)] com um ponto a cada trace_every passos.
        """
        if move not in ("cell", "bit"):
            raise ValueError("move deve ser 'cell' ou 'bit'.")
        rng = np.random.default_rng(rng)
        x = np.asarray(x_init, dtype=int).tolist()
        lam, occ = self.lam, self.occurrences
        if free_cells is None:
            free_cells = [(r, c) for r in range(N) for c in range(N)]
        base = [(r * N + c) * N for r, c in free_cells]          # 1º bit de cada célula
        # dígito atual (índice 0..8) de cada célula livre; -1 se não houver bit ligado
        cur = []
        for b in base:
            on = [d for d in range(N) if x[b + d]]
            cur.append(on[0] if len(on) == 1 else -1)
        if move == "cell" and -1 in cur:
            raise ValueError("move='cell' exige uma célula one-hot em x_init.")
        free_bits = [b + d for b in base for d in range(N)]

        hits = [sum(x[i] == (sign > 0) for i, sign in clause) for clause in self._clause_idx]
        violations = hits.count(0)
        best, best_viol = x[:], violations
        trace = [(0, lam * violations, violations)] if keep_trace else []
        n_free = len(base) if move == "cell" else len(free_bits)
        cooling = (tau_final / tau_init) ** (1 / max(1, n_steps - 1))
        tau, step = tau_init, 0
        randint, random_ = rng.integers, rng.random
        # sorteios em lote: bem mais rápidos que um por passo
        batch = 8192
        picks = draws = digits = None
        while step < n_steps and violations and n_free:
            if step % batch == 0:
                picks = randint(n_free, size=batch).tolist()
                digits = randint(N - 1, size=batch).tolist()
                draws = random_(batch).tolist()
                if deadline and time.perf_counter() >= deadline:
                    break
            u, k = draws[step % batch], picks[step % batch]
            step += 1
            chg = {}
            if move == "cell":
                old = cur[k]
                new = digits[(step - 1) % batch]
                new += new >= old                     # sorteia um dígito diferente
                a, b = base[k] + old, base[k] + new
                for j, s in occ[a]:
                    chg[j] = chg.get(j, 0) - s
                for j, s in occ[b]:
                    chg[j] = chg.get(j, 0) + s
            else:
                a = free_bits[k]
                flip = 1 - 2 * x[a]
                for j, s in occ[a]:
                    chg[j] = flip * s
            d = 0
            for j, ch in chg.items():
                if ch:
                    h = hits[j]
                    d += (h + ch == 0) - (h == 0)
            if d <= 0 or u < math.exp(-lam * d / tau):
                for j, ch in chg.items():
                    hits[j] += ch
                if move == "cell":
                    x[a], x[b] = 0, 1
                    cur[k] = new
                else:
                    x[a] += flip
                violations += d
                if violations < best_viol:
                    best, best_viol = x[:], violations
            if keep_trace and step % trace_every == 0:
                trace.append((step, lam * violations, violations))
            tau = max(tau_final, tau * cooling)
        if keep_trace and trace[-1][0] != step:
            trace.append((step, lam * violations, violations))
        return np.array(best), lam * best_viol, trace, step

    def solve(self, board, n_restarts=6, n_steps=300_000, seed=0, *, move="cell",
              tau_init=7.0, tau_final=7.0, init="candidates", deadline=None,
              keep_trace=True, trace_every=1000):
        """Roda o SA a partir do tabuleiro, com até n_restarts partidas.

        Devolve dict(x, board, energy, n_viol, trace, iters, converged). A semente
        fixa o resultado. A KB da LBM deve ser build_kb(board) do mesmo tabuleiro.
        """
        rng = np.random.default_rng(seed)
        free_cells = [(r, c) for r in range(N) for c in range(N) if board[r][c] == 0]
        trace, total, best, best_energy = [], 0, None, math.inf
        for restart in range(max(1, n_restarts)):
            x0 = board_to_state(board, rng=rng, init=init, one_hot=(move == "cell"))
            x, energy, tr, steps = self.sample(
                x0, n_steps, tau_init, tau_final, rng, free_cells=free_cells, move=move,
                deadline=deadline, keep_trace=keep_trace, trace_every=trace_every)
            trace.extend((restart, total + s, e, v) for s, e, v in tr)
            total += steps
            if energy < best_energy:
                best, best_energy = x, energy
            if best_energy == 0 or not free_cells or (deadline and time.perf_counter() >= deadline):
                break
        return dict(x=best, board=state_to_board(best, board), energy=best_energy,
                    n_viol=self.n_violations(best), trace=trace, iters=total,
                    converged=best_energy == 0)


def _candidates(board, r, c):
    """Dígitos que não repetem nenhuma PISTA da linha, coluna ou bloco de (r, c)."""
    used = {board[r][j] for j in range(N)} | {board[i][c] for i in range(N)}
    b = block_of(r + 1, c + 1)
    used |= {board[i][j] for i in range(N) for j in range(N) if block_of(i + 1, j + 1) == b}
    cand = [k for k in range(1, N + 1) if k not in used]
    return cand or list(range(1, N + 1))


def board_to_state(board, noise=0.1, rng=None, *, init="candidates", one_hot=True):
    """Tabuleiro 9x9 -> x (729,) em one-hot. Pistas fixas.

    Células vazias:
      one_hot=True : um dígito sorteado (init='candidates': só entre os que não
                     repetem uma pista dos vizinhos; init='random': qualquer um);
      one_hot=False: ruído de Bernoulli(noise) em cada bit (igual ao 4x4).
    """
    rng = np.random.default_rng(rng)
    x = np.zeros(N ** 3, dtype=int)
    for r in range(N):
        for c in range(N):
            base = (r * N + c) * N
            k = board[r][c]
            if k:
                x[base + k - 1] = 1
            elif one_hot:
                cand = _candidates(board, r, c) if init == "candidates" else range(1, N + 1)
                cand = list(cand)
                x[base + cand[rng.integers(len(cand))] - 1] = 1
            else:
                x[base:base + N] = rng.random(N) < noise
    return x


def state_to_board(x, original):
    """x (729,) -> tabuleiro 9x9 (argmax por célula; as pistas ficam como estão)."""
    values = np.asarray(x).reshape(N, N, N).argmax(axis=2) + 1
    return np.where(np.asarray(original) > 0, original, values).tolist()

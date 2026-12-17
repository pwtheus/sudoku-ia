"""LTN para Sudoku 9x9 (raciocínio por diferenciação).

Os eixos do tensor de parâmetros são (linha, coluna, número).

Diferenças em relação ao 4x4 (calibradas em tabuleiros 9x9 reais; ver README):
  * os graus de verdade de uma célula são softmax(theta[r, c, :]) em vez de nove
    sigmoides independentes. Assim "cada célula tem um número" (R1) vale por
    construção e o gradiente se concentra em R2-R4. Com sigmoides independentes a
    LTN travou em 8-24 violações mesmo em tabuleiros fáceis;
  * as pistas entram como evidência: os logits das células com pista são fixos
    (+8 no dígito dado, -8 nos outros) e não treinam. Isso substitui o termo
    lambda * erro_nas_pistas da perda do 4x4;
  * reinícios: cada tentativa usa uma semente nova (seed, seed+1, ...).

Cada grupo de 9 graus (um número numa linha, coluna ou bloco) recebe
    exatamente_um(a) = [1 - prod(1 - a_i)] * prod_{i<j} (1 - a_i a_j)
(OU probabilístico + t-norma produto nos 36 pares proibidos). Cada regra agrega
seus 81 grupos com pMeanError (o "para todo" do LTNtorch, p = 2) e SatAgg junta
R1..R4. A perda é  L = 1 - SatAgg(R1, R2, R3, R4).
"""
from __future__ import annotations

import time

import torch
from ltn import fuzzy_ops as fuzzy

from .kb import BLOCK, N, build_kb
from .maxsat_repair import count_violations

PAIRS = torch.triu_indices(N, N, offset=1)          # os 36 pares (i < j)
FORALL = fuzzy.AggregPMeanError(p=2)
SAT_AGG = fuzzy.SatAgg()
NB = N // BLOCK                                      # blocos por eixo (3)
CLUE_LOGIT = 8.0


class LTNSudoku(torch.nn.Module):
    def __init__(self, board=None):
        super().__init__()
        self.x_tensor = torch.nn.Parameter(torch.zeros(N, N, N))
        clues = torch.zeros(N, N, dtype=torch.long) if board is None else torch.as_tensor(board)
        onehot = clues.unsqueeze(-1) == torch.arange(1, N + 1)
        self.register_buffer("has_clue", (clues > 0).unsqueeze(-1))
        self.register_buffer("clue_logits", torch.where(onehot, CLUE_LOGIT, -CLUE_LOGIT))

    def probs(self):
        """Graus de verdade x_{r,c,k} em (0, 1); somam 1 sobre k em cada célula."""
        logits = torch.where(self.has_clue, self.clue_logits, self.x_tensor)
        return logits.softmax(dim=2)


def _exactly_one(groups):
    """groups: tensor (G, 9). Grau de "exatamente um" agregado sobre os G grupos."""
    i, j = PAIRS
    exists = 1 - (1 - groups).prod(dim=1)
    unique = (1 - groups[:, i] * groups[:, j]).prod(dim=1)
    return FORALL(exists * unique, dim=0)


def compute_R1(p):   # cada célula tem exatamente um número: grupos (r, c) sobre k
    return _exactly_one(p.reshape(-1, N))


def compute_R2(p):   # cada número 1x por linha: grupos (r, k) sobre c
    return _exactly_one(p.permute(0, 2, 1).reshape(-1, N))


def compute_R3(p):   # cada número 1x por coluna: grupos (c, k) sobre r
    return _exactly_one(p.permute(1, 2, 0).reshape(-1, N))


def compute_R4(p):   # cada número 1x por bloco: grupos (bloco, k) sobre as 9 posições
    blocks = p.reshape(NB, BLOCK, NB, BLOCK, N).permute(0, 2, 4, 1, 3)
    return _exactly_one(blocks.reshape(-1, N))


def satisfaction(model):
    p = model.probs()
    return SAT_AGG(compute_R1(p), compute_R2(p), compute_R3(p), compute_R4(p))


def ltn_loss(model, *, sat=None):
    return 1 - (satisfaction(model) if sat is None else sat)


def extract_solution(model, board):
    """argmax_k x_{r,c,k}; as pistas ficam como estão."""
    values = model.probs().detach().argmax(dim=2) + 1
    clues = torch.as_tensor(board)
    return torch.where(clues > 0, clues, values).tolist()


def solve(board, max_iter=400, lr=0.1, seed=0, n_restarts=8, *, check_every=10,
          deadline=None, keep_trace=True):
    """Treina com Adam, com até n_restarts tentativas, e devolve a melhor grade.

    Cada tentativa tem até max_iter passos e para quando a grade decodificada não
    viola nenhuma cláusula da KB. A contagem de violações percorre ~12 000
    cláusulas, então é feita a cada `check_every` passos. Retorna dict(board, sat,
    iters, converged, n_viol, restarts, trace); iters soma todas as tentativas e
    trace = [(passo acumulado, satisfação)].
    """
    clauses = build_kb(board)
    best, trace, total = None, [], 0
    for attempt in range(max(1, n_restarts)):
        model = LTNSudoku(board)
        # Sem ruído inicial, os nove números de uma célula vazia empatam.
        with torch.no_grad():
            gen = torch.Generator().manual_seed(seed + attempt)
            model.x_tensor.normal_(std=0.15, generator=gen)
        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        violations, candidate, sat = None, None, None
        for step in range(max_iter + 1):
            sat = satisfaction(model)
            if keep_trace:
                trace.append((total + step, sat.item()))
            last = step == max_iter or (deadline and time.perf_counter() >= deadline)
            if step % check_every == 0 or last:
                candidate = extract_solution(model, board)
                violations = count_violations(candidate, clauses)
                if not violations or last:
                    break
            optimizer.zero_grad()
            ltn_loss(model, sat=sat).backward()
            optimizer.step()
        total += step
        if best is None or violations < best["n_viol"]:
            best = dict(board=candidate, sat=sat.item(), n_viol=violations, restarts=attempt)
        if not best["n_viol"] or (deadline and time.perf_counter() >= deadline):
            break
    best.update(iters=total, converged=best["n_viol"] == 0, trace=trace)
    return best

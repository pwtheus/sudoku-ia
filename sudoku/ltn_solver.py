"""LTN para Sudoku 4x4. Os eixos do tensor representam r, c e k."""
import time

import torch
from ltn import fuzzy_ops as fuzzy

from .kb import N, build_kb
from .maxsat_repair import count_violations

PAIRS = torch.triu_indices(N, N, offset=1)
FORALL = fuzzy.AggregPMeanError(p=2)
SAT_AGG = fuzzy.SatAgg()


class LTNSudoku(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.x_tensor = torch.nn.Parameter(torch.zeros(N, N, N))

    def x(self, r, c, k):
        return self.x_tensor[r, c, k].sigmoid()

    def x_block(self, b, dr, dc, k):
        return self.x(2 * (b // 2) + dr, 2 * (b % 2) + dc, k)


def _exactly_one(values, first, second):
    """Cada linha contém quatro graus de verdade de um mesmo grupo."""
    groups = values.reshape(-1, N)
    # OU probabilístico e conjunção produto dos seis pares proibidos.
    exists = 1 - (1 - groups).prod(dim=1)
    unique = (1 - groups[:, first] * groups[:, second]).prod(dim=1)
    return FORALL(exists * unique, dim=0)


def compute_R1(x_fn, r, c, k, k1, k2):
    return _exactly_one(x_fn(r, c, k), k1, k2)


def compute_R2(x_fn, r, c, k, c1, c2):
    return _exactly_one(x_fn(r, c, k).movedim(1, -1), c1, c2)


def compute_R3(x_fn, r, c, k, r1, r2):
    return _exactly_one(x_fn(r, c, k).movedim(0, -1), r1, r2)


def compute_R4(x_fn_block, b, k, dr, dc, dr1, dc1, dr2, dc2):
    values = x_fn_block(b, dr, dc, k)
    return _exactly_one(values, 2 * dr1 + dc1, 2 * dr2 + dc2)


def satisfaction(model):
    ids = torch.arange(N)
    r, c, k = torch.meshgrid(ids, ids, ids, indexing="ij")
    # Para blocos, os três eixos passam a ser bloco, número e posição.
    b, digit, pos = r, c, k
    i, j = PAIRS
    return SAT_AGG(
        compute_R1(model.x, r, c, k, i, j),
        compute_R2(model.x, r, c, k, i, j),
        compute_R3(model.x, r, c, k, i, j),
        compute_R4(model.x_block, b, digit, pos // 2, pos % 2,
                   i // 2, i % 2, j // 2, j % 2),
    )


def prefilled_loss(x_tensor, board):
    mask = torch.as_tensor(board).unsqueeze(-1) == torch.arange(1, N + 1)
    return (1 - x_tensor.sigmoid()[mask]).square().sum()


def ltn_loss(model, board, lambda_prefilled=10.0, *, sat=None):
    if sat is None:
        sat = satisfaction(model)
    return 1 - sat + lambda_prefilled * prefilled_loss(model.x_tensor, board)


def extract_solution(model, board):
    values = model.x_tensor.detach().sigmoid().argmax(dim=2) + 1
    clues = torch.as_tensor(board)
    return torch.where(clues > 0, clues, values).tolist()


def solve(board, max_iter=2000, lr=1e-2, lambda_prefilled=10.0, seed=0,
          *, deadline=None, keep_trace=True):
    clauses = build_kb(board)
    model = LTNSudoku()
    # Sem ruído inicial, os quatro números de uma célula vazia empatam.
    with torch.no_grad():
        model.x_tensor.normal_(std=0.15, generator=torch.Generator().manual_seed(seed))
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    trace = []
    previous = None
    for step in range(max_iter + 1):
        sat = satisfaction(model)
        if keep_trace:
            trace.append((step, sat.item()))
        candidate = extract_solution(model, board)
        if candidate != previous:
            violations = count_violations(candidate, clauses)
            previous = candidate
        if not violations or step == max_iter or (deadline and time.perf_counter() >= deadline):
            break
        loss = ltn_loss(model, board, lambda_prefilled, sat=sat)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return dict(board=candidate, sat=sat.item(), iters=step, converged=violations == 0,
                n_viol=violations, trace=trace)

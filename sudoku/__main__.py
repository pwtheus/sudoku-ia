"""Mostra o reparo registrado para o tabuleiro 12, sem treinar de novo."""
import json
from pathlib import Path

from .kb import build_kb
from .maxsat_repair import count_violations


def main():
    path = Path(__file__).resolve().parents[1] / "results.traces.json"
    case = json.loads(path.read_text(encoding="utf-8"))["degree"]
    initial = case["initial"]
    rules = build_kb(initial)
    first, final = case["history"]

    print(f"Sudoku 4x4 | Tabuleiro {case['board_idx']} | Execução gravada da LTN")
    print("\nEntrada           1ª tentativa      Após o reparo")
    for rows in zip(initial, first["board"], final["board"]):
        print("           ".join(" ".join(str(n or ".") for n in row) for row in rows))

    r, c = first["reset_cells"][0]
    print(f"\nA primeira tentativa teve {count_violations(first['board'], rules)} violações.")
    print(f"O MaxSAT liberou o {initial[r-1][c-1]} da linha {r}, coluna {c}, por uma tentativa.")
    print(f"Conferência com as pistas originais: {count_violations(final['board'], rules)} violações.")


if __name__ == "__main__":
    main()

# Sudoku 4×4 com LTN, LBM e MaxSAT

Trabalho 3 de Fundamentos de IA, ICOMP/UFAM. Professor Edjard Mota.

**Equipe** — Camila dos Santos Soares, Daniel Nunes Santos, José Eduardo Araujo Costa Melo, Nicoly Lima de Souza, Pedro Matheus Melo Pereira e Pedro Vinícius Díaz de Alencar.

Comparamos duas formas de completar o mesmo Sudoku. A **LTN** acertou mais vezes. A **LBM** foi mais rápida. Quando a resposta tinha erros, usamos um reparo inspirado em **MaxSAT** para tentar de novo.

## Demonstração em um minuto

Na pasta do projeto, rode com Python 3.11 ou superior. A demonstração usa apenas o Python e os dados salvos.

~~~bash
python -m sudoku
~~~

O comando mostra o [tabuleiro 12](docs/ANALISE.md#41-tabuleiro-12-com-degree-e-semente-0) e confere as duas respostas com as regras originais. Os pontos marcam casas vazias.

1. **Entrada.** Temos seis pistas. Precisamos completar cada linha, coluna e bloco de 2 × 2 com os números de 1 a 4, sem repetir.
2. **Primeira tentativa.** A segunda linha ficou `2 4 1 2`. O 2 se repetiu e faltou o 3. A grade inteira teve seis violações.
3. **Reparo.** O MaxSAT liberou o 1 da terceira linha, segunda coluna, por uma tentativa. A LTN tentou de novo. A segunda linha virou `2 3 1 4`, o 1 voltou à posição original e a grade ficou com **zero violações**.

## Como funciona

| Parte | O que faz |
|---|---|
| [Regras](sudoku/kb.py) | Verificam as casas, linhas, colunas, blocos e pistas. |
| [LTN](sudoku/ltn_solver.py) | Ajusta uma nota para cada opção e escolhe a maior em cada casa vazia. |
| [LBM](sudoku/lbm_solver.py) | Sorteia mudanças e favorece as que diminuem os conflitos. |
| [MaxSAT](sudoku/maxsat_repair.py) | Escolhe uma pista para liberar, pede outra tentativa e confere a resposta com todas as pistas originais. |

Para escolher uma pista, **degree** conta os conflitos em que ela aparece, **random** sorteia entre as candidatas e **greedy** testa qual retirada deixa menos conflitos definidos. Com uma pista por vez e o mesmo desempate, degree e greedy escolhem a mesma casa.

## Resultados

Usamos 30 tabuleiros e três sementes por configuração. São 90 tentativas por linha e 720 no total. A melhor taxa foi **85/90 (94,4%)**, seis acertos a mais que a LTN sozinha.

| Método | Fáceis | Médios | Difíceis | Total | Taxa |
|---|---:|---:|---:|---:|---:|
| LTN | 30/30 | 29/30 | 20/30 | 79/90 | 87,8% |
| LBM | 30/30 | 23/30 | 17/30 | 70/90 | 77,8% |
| LTN + MaxSAT (degree) | 30/30 | 30/30 | 25/30 | 85/90 | 94,4% |
| LTN + MaxSAT (random) | 30/30 | 30/30 | 24/30 | 84/90 | 93,3% |
| LTN + MaxSAT (greedy) | 30/30 | 30/30 | 25/30 | 85/90 | 94,4% |
| LBM + MaxSAT (degree) | 30/30 | 24/30 | 17/30 | 71/90 | 78,9% |
| LBM + MaxSAT (random) | 30/30 | 29/30 | 17/30 | 76/90 | 84,4% |
| LBM + MaxSAT (greedy) | 30/30 | 24/30 | 17/30 | 71/90 | 78,9% |

A [análise](docs/ANALISE.md) detalha a [execução original](results.csv), com tempos, comparações e três exemplos. O ajuste de greedy preservou as taxas de acerto. Os tempos variam conforme a máquina. Para baixar os dados da versão atual, abra a [execução mais recente](https://github.com/pwtheus/sudoku-ia/actions/workflows/testes.yml) e procure o arquivo `resultados` em **Artifacts**.

## Como repetir os testes

A instalação abaixo é necessária para executar os modelos. Usamos Python 3.11 em CPU. Na pasta do projeto, com o ambiente virtual ativo, rode os comandos na ordem indicada.

~~~bash
python -m pip install -r requirements.txt
python -m unittest -v
~~~

O comando abaixo testa os seis exemplos do professor.

~~~bash
python -m sudoku.experiments --benchmark data/sample_boards.csv --out out.csv
~~~

O experimento completo gera `reproducao.csv` e `reproducao.traces.json` sem substituir os resultados originais.

~~~bash
python -m sudoku.experiments --benchmark data/benchmark.csv --out reproducao.csv --seeds 0 1 2 --heuristics degree random greedy --timeout 120
~~~

O resumo mostra a média de passos (`iters`) só nos acertos. As médias de tempo, violações e reparos incluem todas as tentativas.

[Enunciado](ENUNCIADO.pdf) · [Experimentos](sudoku/experiments.py) · [Testes](test_sudoku.py)

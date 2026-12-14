# Sudoku 4×4 com LTN, LBM e MaxSAT

Trabalho 3 de Fundamentos de IA, ICOMP/UFAM. Professor Edjard Mota.

**Equipe** — Camila dos Santos Soares, Daniel Nunes Santos, José Eduardo Araujo Costa Melo, Nicoly Lima de Souza, Pedro Matheus Melo Pereira e Pedro Vinícius Díaz de Alencar.

A [análise](docs/ANALISE.md) compara as respostas para cada tabuleiro e mostra três casos completos de reparo. O [enunciado](ENUNCIADO.pdf) e os seis exemplos originais estão no repositório.

## Como executar

Baixe o repositório, extraia o ZIP e abra o terminal na pasta que contém este README. Usamos Python 3.11 em CPU.

No Windows, pelo PowerShell, crie e ative o ambiente.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

No Linux ou macOS, use os comandos abaixo.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
~~~

Com o ambiente ativo, instale as dependências e execute os testes.

~~~bash
python -m pip install -r requirements.txt
python -m sudoku.kb
python -m unittest -v
~~~

A primeira verificação imprime 448 cláusulas sem pistas. A segunda executa dez testes próprios. O ZIP recebido não continha o arquivo `_grader.py` citado no modelo. O pacote `LTNtorch` fornece os operadores do módulo `ltn` para PyTorch.

Para uma demonstração curta com os seis exemplos do professor, execute o comando a seguir.

~~~bash
python -m sudoku.experiments --benchmark data/sample_boards.csv --out out.csv --timeout 120
~~~

Para repetir o experimento completo, use uma linha só.

~~~bash
python -m sudoku.experiments --benchmark data/benchmark.csv --out reproducao.csv --seeds 0 1 2 --heuristics degree random greedy --timeout 120
~~~

O comando grava `reproducao.csv` e `reproducao.traces.json`. Usar outro nome de saída preserva os resultados entregues. O tempo depende da máquina. Para reproduzir o ambiente da [execução registrada](https://github.com/pwtheus/sudoku-ia/actions/runs/49188206534), usamos Ubuntu, Python 3.11, PyTorch 2.15.0 em CPU, LTNtorch 1.0.2, NumPy 2.4.6 e pandas 3.1.2.

## O que cada arquivo faz

| Arquivo | Função |
|---|---|
| [kb.py](sudoku/kb.py) | Monta as regras de casa, linha, coluna, bloco e pistas. |
| [ltn_solver.py](sudoku/ltn_solver.py) | Ajusta 64 graus de verdade com Adam e escolhe o maior em cada casa. |
| [lbm_solver.py](sudoku/lbm_solver.py) | Sorteia uma mudança de bit e usa a energia e a temperatura para decidir se aceita. |
| [maxsat_repair.py](sudoku/maxsat_repair.py) | Examina os conflitos, relaxa uma pista e chama o mesmo método novamente. |
| [experiments.py](sudoku/experiments.py) | Executa as combinações, mede tempo e conta as violações das pistas e regras originais. |
| [test_sudoku.py](test_sudoku.py) | Verifica a base, os dois métodos, as heurísticas, a leitura das entradas e o limite de tempo. |

## Resultados

O [benchmark](data/benchmark.csv) contém 30 grades distintas, dez por dificuldade. Cada linha contém as 16 casas em ordem de leitura e a dificuldade. Zero representa casa vazia. Cada grade foi executada com as sementes 0, 1 e 2 nas oito configurações abaixo. São 720 linhas no [CSV original da execução](results.csv), sem estouros do limite de 120 segundos.

| Método | Fáceis | Médios | Difíceis | Total | Taxa | Tempo médio (s) | Violações médias |
|---|---:|---:|---:|---:|---:|---:|---:|
| LTN | 30/30 | 29/30 | 20/30 | 79/90 | 87,8% | 0,06518 | 0,80 |
| LBM | 30/30 | 23/30 | 17/30 | 70/90 | 77,8% | 0,01344 | 1,31 |
| LTN + MaxSAT (degree) | 30/30 | 30/30 | 25/30 | 85/90 | 94,4% | 0,07389 | 0,29 |
| LTN + MaxSAT (random) | 30/30 | 30/30 | 24/30 | 84/90 | 93,3% | 0,07362 | 0,31 |
| LTN + MaxSAT (greedy) | 30/30 | 30/30 | 25/30 | 85/90 | 94,4% | 0,07324 | 0,30 |
| LBM + MaxSAT (degree) | 30/30 | 24/30 | 17/30 | 71/90 | 78,9% | 0,02150 | 0,73 |
| LBM + MaxSAT (random) | 30/30 | 29/30 | 17/30 | 76/90 | 84,4% | 0,01842 | 0,49 |
| LBM + MaxSAT (greedy) | 30/30 | 24/30 | 17/30 | 71/90 | 78,9% | 0,02008 | 0,58 |

A LTN com degree ou greedy resolveu mais casos. A LBM pura levou menos tempo em média. As falhas entram nas médias de tempo e violações. A coluna `solution` contém a proposta final, inclusive quando `solved` é falso. A numeração de `board_idx` começa em 1.

A LTN usou até 100 passos, taxa de aprendizado 0,15 e peso 10 nas pistas. A LBM usou até duas inicializações de 3.500 propostas, com peso 10 e temperatura de 10 a 0,05. O laço de reparo admitiu até três retiradas, uma por chamada, somando 1 à semente a cada nova tentativa. Ele para quando resolve, esgota o limite ou não encontra mais pistas envolvidas nos conflitos.

As colunas `sat` e `energy` mostram a última chamada do método correspondente. Energia zero após retirar uma pista pode indicar uma solução que contradiz a entrada original. Por isso o critério de sucesso é `n_viol = 0` na base original. Os [rastros](results.traces.json) registram cada passo dos três casos da seção 4 da análise.

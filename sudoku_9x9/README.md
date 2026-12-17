# Bônus — Sudoku 9×9 com LTN, LBM e MaxSAT

Extensão do Trabalho 3 (Sudoku 4×4) para o tabuleiro 9×9.

O que existe aqui: a KB do 9×9, o solver LTN, o solver LBM, o laço de reparo
inspirado em MaxSAT (3 heurísticas), um runner de experimentos, uma CLI para
resolver um tabuleiro, testes e um gerador de tabuleiros com solução única.


## 1. Estrutura

```
sudoku_9x9/
├── kb.py              # KB (R1–R5), leitura/impressão de tabuleiros, DIMACS
├── ltn_solver.py      # LTN (gradiente, Adam)
├── lbm_solver.py      # LBM (energia + recozimento simulado)
├── maxsat_repair.py   # reparo: heurísticas degree / random / greedy
├── experiments.py     # roda os 4 métodos num benchmark e gera um CSV
├── __main__.py        # CLI: resolve um tabuleiro (python -m sudoku_9x9)
├── referencia.py      # solucionador exato (só para validar e gerar tabuleiros)
├── gerar_benchmark.py # gera tabuleiros 9x9 com solução única
├── tests.py           # testes (unittest)
├── requirements.txt
└── data/
    ├── benchmark_9x9.csv           # 12 tabuleiros: 4 fáceis (40 pistas), 4 médios (32), 4 difíceis (26)
    ├── exemplo_tabuleiro.txt       # exemplo de arquivo para a opção --file
    └── resultados_exemplo_9x9.csv  # resultado bruto da rodada da seção 5
```

## 2. Instalação

Python 3.10 ou mais novo. **Execute tudo a partir da raiz do repositório**, a pasta
que contém `sudoku/` e `sudoku_9x9/`.

```bash
pip uninstall -y ltn          # o pacote "ltn" do PyPI é a versão TensorFlow, com o mesmo nome de módulo
pip install -r sudoku_9x9/requirements.txt
```

No Windows (PowerShell), ative o ambiente virtual antes: `.\.venv\Scripts\Activate.ps1`.

## 3. Como rodar

**Resolver um tabuleiro** (a saída mostra a entrada, a grade encontrada, as
violações, os passos e o tempo; o código de saída é 0 se resolveu):

```bash
python -m sudoku_9x9                                   # exemplo fácil, método lbm
python -m sudoku_9x9 --example medium --method ltn
python -m sudoku_9x9 --method lbm+maxsat --heuristic greedy --file sudoku_9x9/data/exemplo_tabuleiro.txt
python -m sudoku_9x9 --board "530070000600195000098000060800060003400803001700020006060000280000419005000080079"
python -m sudoku_9x9 --help
```

Métodos (`--method`): `ltn`, `lbm`, `ltn+maxsat`, `lbm+maxsat`. Heurísticas
(`--heuristic`, só com `+maxsat`): `degree`, `random`, `greedy`. Outras opções:
`--seed`, `--timeout` (segundos, padrão 120) e `--max-repairs` (padrão 3).
O tabuleiro é dado por `--board` (81 dígitos, `0` ou `.` = vazio), `--file` (texto;
moldura e linhas que começam com `#` são ignoradas) ou `--example easy|medium|hard`.

**Rodar o benchmark inteiro** (gera um CSV por execução e imprime um resumo):

```bash
python -m sudoku_9x9.experiments --benchmark sudoku_9x9/data/benchmark_9x9.csv \
    --out sudoku_9x9/results_9x9.csv --seed 0 --timeout 60 --heuristics degree random greedy
```

Com `--heuristics degree` e 1 semente leva uns 8 minutos (os tabuleiros difíceis
que não resolvem gastam o tempo todo). Para ir mais rápido, use
`--methods lbm ltn` (sem reparo) ou um `--timeout` menor.

**Gerar outros tabuleiros** (solução única, conferida pelo solver exato):

```bash
python -m sudoku_9x9.gerar_benchmark --out sudoku_9x9/data/meus_tabuleiros.csv --per-level 10 --seed 1
```

**Testes**:

```bash
python -m unittest sudoku_9x9.tests -v                        # rápidos, cerca de 1 s
SUDOKU9_SLOW=1 python -m unittest sudoku_9x9.tests -v         # inclui resolver com LBM e LTN (~10 s)
```

No Windows (PowerShell): `$env:SUDOKU9_SLOW=1; python -m unittest sudoku_9x9.tests -v`.

## 4. Como funciona

**KB** (`kb.py`). Variáveis `x_{r,c,k}` (729). Cada regra R1 (célula), R2 (linha),
R3 (coluna) e R4 (bloco 3×3) tem 81 grupos, e cada grupo gera 1 cláusula "pelo menos
um" (9 literais) e C(9,2) = 36 cláusulas binárias "no máximo um". São
81 × 37 = **2997 cláusulas por regra e 11 988 no total**, mais uma unitária por pista
(R5). Como no 4×4, as cláusulas repetidas não são removidas, e `rule_of_clause(i)`
diz de que regra veio a cláusula `i`. `write_cnf` exporta em DIMACS.

**LTN** (`ltn_solver.py`). Graus de verdade em um tensor 9×9×9. Cada grupo de 9 graus
recebe `[1 − ∏(1−aᵢ)] · ∏ᵢ<ⱼ(1 − aᵢaⱼ)` (OU probabilístico + t-norma produto); cada
regra agrega seus 81 grupos com `pMeanError` (p = 2) e `SatAgg` junta R1–R4. A perda é
`1 − SatAgg`. Adam, lr = 0,1, até 400 passos por tentativa e até 8 tentativas
(sementes `seed`, `seed+1`, …). Para quando a grade decodificada (argmax) não viola
nenhuma cláusula.

**LBM** (`lbm_solver.py`). Cada cláusula vira `φᵢ(x) = ∏(1 − val(l))` e a energia é
`E(x) = λ·Σφᵢ(x)`, λ = 10, com `p(x) ∝ exp(−E(x))`. Amostragem por
Metropolis–Hastings com temperatura (recozimento): τ = 7 constante, 300 000 propostas por
partida, até 6 partidas. A atualização de energia é incremental (só as cláusulas que
contêm os bits alterados). Células com pista ficam fixas.

**Reparo MaxSAT** (`maxsat_repair.py`). Igual ao do 4×4: R1–R4 são duras e as pistas
são moles. Se a grade tem cláusulas violadas, a heurística escolhe uma pista que
participa delas (`degree`: a que aparece em mais cláusulas violadas; `random`:
sorteada; `greedy`: a retirada que deixa menos conflitos), ela é apagada e o solver
roda de novo. O sucesso é sempre medido contra a KB **original**, com todas as
pistas. Não é um solver MaxSAT exato, é busca local.

### O que mudou em relação ao 4×4, e por quê

Não dá para só trocar `N = 4` por `N = 9`: com os parâmetros do 4×4, nenhum método
resolveu tabuleiros 9×9 reais. As mudanças abaixo foram **calibradas em tabuleiros do
`benchmark_9x9.csv`**, e valem para este benchmark; outros tabuleiros podem pedir outros valores.

| Parte | 4×4 | 9×9 | Motivo |
|---|---|---|---|
| LTN: graus de verdade | 4 sigmoides por célula | `softmax` por célula | Com sigmoides, a LTN travou em 8 a 24 violações até num tabuleiro fácil (testado com p do ∀ de 2 a 16, lr de 0,05 a 0,3 e até 3000 passos). Com `softmax`, R1 vale por construção e o gradiente se concentra em R2–R4. |
| LTN: pistas | termo `λ·erro` na perda | logits fixos (+8 / −8) | Trata as pistas como evidência, sem otimizá-las. |
| LTN: reinícios | 100 passos, 1 tentativa | 400 passos × até 8 tentativas | A taxa de sucesso por tentativa é baixa nos médios; reiniciar ajuda mais que treinar mais. |
| LBM: proposta | inverte 1 bit | troca o dígito de 1 célula (`move="cell"`) | Com 729 bits, inverter um bit quase sempre quebra R1 e a busca não anda. A troca de dígito mantém R1 e a regra de aceitação é a mesma. `move="bit"` continua disponível. |
| LBM: temperatura | resfriamento de 10 a 0,05 | τ = 7 constante | Com τ ≤ 4, a cadeia congelou em mínimos locais em tabuleiros médios; τ entre 7 e 8 resolveu fáceis e médios mais rápido (testados τ de 3 a 10, constantes ou com resfriamento). |
| LBM: estado inicial | one-hot + ruído de Bernoulli | um dígito sorteado por célula livre, entre os que não repetem uma pista vizinha | Mantém uma célula = um dígito. `init="random"` sorteia entre todos. |

## 5. Resultados de fumaça

12 tabuleiros de `data/benchmark_9x9.csv` (4 por nível, solução única), **1 semente (0)**,
heurística `degree`, limite de 60 s por execução, numa máquina com 2 CPUs. Os dados brutos
estão em `data/resultados_exemplo_9x9.csv`.

| Método | Fácil (40 pistas) | Médio (32) | Difícil (26) |
|---|---|---|---|
| LTN | 4/4 · 1,4 s | 2/4 · 4,9 s | 0/4 · 7,2 s |
| LBM | 4/4 · 0,8 s | 4/4 · 6,4 s | 3/4 · 10,3 s |
| LTN + MaxSAT (degree) | 4/4 · 1,1 s | 2/4 · 6,4 s | 0/4 · 25,6 s |
| LBM + MaxSAT (degree) | 4/4 · 0,9 s | 4/4 · 6,4 s | 3/4 · 19,0 s |

(resolvidos/4 · tempo médio por tabuleiro). Cláusulas violadas, em média, nas execuções que
falharam: LTN 5,0 (médios) e 5,5 (difíceis); LBM 4,0 (difíceis); com reparo, LTN 1,0 (médios)
e LBM 2,0 (difíceis). Nas 34 execuções resolvidas, a grade coincide com a única solução do
tabuleiro (conferido com `referencia.py`).

Como ler: **neste benchmark, a LBM resolveu mais que a LTN**, e a LTN só foi confiável
nos fáceis (com 4 tabuleiros por nível e 1 semente, isso é um indício, não uma comparação
estatística). **O reparo não aumentou o número de acertos**: LTN+MaxSAT baixou as violações
residuais nos médios (de 5,0 para 1,0 nas execuções que falharam), mas sem resolver. É esperado, porque os tabuleiros têm solução única e consistente, então nenhuma pista está errada, e liberar uma
pista (cuja volta é exigida na conferência final) funciona só como um novo ponto de partida.
O reparo tem sentido em tabuleiros com pistas incorretas, que é o caso que
`tests.py::test_laco_libera_pista_errada` cobre.

## 6. Limitações

- **Amostra pequena**: 12 tabuleiros, 1 semente, 1 heurística. Não dá para afirmar
  diferenças entre `degree`, `random` e `greedy` nem comparar estatisticamente LTN e LBM.
- **Hiperparâmetros calibrados nesse mesmo benchmark** (e só por busca manual), então os
  números tendem a ser otimistas para tabuleiros novos.
- **Dificuldade = nº de pistas** (40, 32 e 26). A posição das pistas também pesa, e há
  tabuleiros 9×9 muito mais difíceis (17 a 24 pistas) que não foram testados.
- **A LTN não resolve os difíceis** e é probabilística; reiniciar com outras sementes
  pode resolver alguns, e aumentar `n_restarts` ou `max_iter` aumenta o custo linearmente.
- **A LBM depende do acaso**: com 6 partidas, 1 dos 4 difíceis falhou na rodada da seção 5
  (e 3 de 8 numa rodada anterior, com 2 sementes); use outra `--seed` ou mais partidas
  (`n_restarts`) se o seu tabuleiro não convergir.
- **Tempos** são de uma máquina específica e incluem o cálculo de violações em Python puro.
- O `greedy` está como no 4×4 (retira a pista que deixa menos conflitos), e com uma
  retirada por vez escolhe a mesma célula que o `degree`.

## 7. Entrega no repositório

Copie a pasta `sudoku_9x9/` inteira para a **raiz** do repositório (ao lado de
`sudoku/`), faça o commit e confira com `python -m sudoku_9x9` e
`python -m unittest sudoku_9x9.tests`. Se o repositório já tem um `requirements.txt`
na raiz, basta que ele inclua `torch`, `LTNtorch`, `numpy` e `pandas`.

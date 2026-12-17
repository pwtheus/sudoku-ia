# Análise crítica do Sudoku 4×4

**Equipe** — Camila dos Santos Soares, Daniel Nunes Santos, José Eduardo Araujo Costa Melo, Nicoly Lima de Souza, Pedro Matheus Melo Pereira e Pedro Vinícius Díaz de Alencar.

**Repositório** — [pwtheus/sudoku-ia](https://github.com/pwtheus/sudoku-ia)

**Divisão da redação e revisão**

| Seção | Responsáveis |
|---|---|
| 1. Contexto e abordagens | Pedro Matheus Melo Pereira |
| 2. Resultados | Camila dos Santos Soares e Pedro Matheus Melo Pereira |
| 3. Discussão | Daniel Nunes Santos e José Eduardo Araujo Costa Melo |
| 4. Trace de resolução | Pedro Vinícius Díaz de Alencar e Nicoly Lima de Souza |
| 5. Referências consultadas | Pedro Vinícius Díaz de Alencar |

## 1. Contexto e abordagens

Uma casa pode aceitar o número 2 pela linha e rejeitá-lo pela coluna. Por isso precisamos conferir as escolhas em conjunto. O Sudoku 4×4 tem 16 casas e quatro opções por casa. Usamos 64 variáveis. Por exemplo, x(3, 2, 1) significa que a casa da linha 3, coluna 2, contém o número 1.

Usamos a mesma ideia de “exatamente um” quatro vezes. Ela vale para os números de uma casa (R1) e para as posições de cada número em uma linha (R2), coluna (R3) e bloco (R4). Em cada grupo há uma cláusula que exige pelo menos uma escolha e seis que proíbem pares. São 16 grupos por regra, portanto 4 × 16 × 7 = 448 cláusulas. Cada pista acrescenta uma cláusula unitária (R5).

A **LTN** dá uma nota de 0 a 1 para cada opção. O algoritmo Adam usa o gradiente para ajustar essas notas. A **LBM** sorteia mudanças e dá preferência às combinações que violam menos regras. Ela é generativa porque consegue criar uma grade mesmo quando começa sem pistas. Se uma tentativa falhar, o **MaxSAT** pode liberar uma pista por vez e chamar o mesmo método outra vez.

## 2. Resultados

Testamos os [seis exemplos](../data/sample_boards.csv) do professor e montamos [30 tabuleiros](../data/benchmark.csv) para a comparação. Partimos de uma grade correta, trocamos números e permutamos linhas e colunas sem quebrar os blocos. Depois escondemos alguns números. Assim, cada entrada tem pelo menos uma solução.

Os fáceis têm dez pistas e os médios têm seis. Os difíceis têm três, exceto o último, que está vazio. Essa divisão serve para comparar grupos. A posição das pistas também influencia a dificuldade e algumas grades aceitam mais de uma resposta.

Os números das tabelas vêm do [CSV da execução original](../results.csv). Cada linha reúne dez tabuleiros, cada um com as sementes 0, 1 e 2. Só contamos um acerto se a resposta respeitou todas as pistas originais. O tempo, as violações e os reparos são médias das 30 tentativas. A média de passos inclui apenas os acertos. Um passo da LTN é um ajuste das notas. Na LBM, é uma proposta de mudança, aceita ou rejeitada.

Na [execução de referência](https://github.com/pwtheus/sudoku-ia/actions/runs/49188206534), a LTN usou até 100 passos e taxa de aprendizado de 0,15. A LBM fez até duas inicializações de 3.500 propostas, com temperatura de 10 a 0,05. O peso das pistas na LTN e o das cláusulas na LBM foram 10. Permitimos até três reparos e 120 segundos por execução.

### 2.1 Tabuleiros fáceis (10)

| Método | Acertos | Tempo (s) | Passos até resolver | Violações | Reparos |
|---|---:|---:|---:|---:|---:|
| LTN | 30/30 | 0,02990 | 16,43 | 0,00 | 0,00 |
| LBM | 30/30 | 0,00351 | 263,60 | 0,00 | 0,00 |
| LTN + MaxSAT (degree) | 30/30 | 0,02556 | 16,43 | 0,00 | 0,00 |
| LTN + MaxSAT (random) | 30/30 | 0,02537 | 16,43 | 0,00 | 0,00 |
| LTN + MaxSAT (greedy) | 30/30 | 0,02511 | 16,43 | 0,00 | 0,00 |
| LBM + MaxSAT (degree) | 30/30 | 0,00352 | 263,60 | 0,00 | 0,00 |
| LBM + MaxSAT (random) | 30/30 | 0,00318 | 263,60 | 0,00 | 0,00 |
| LBM + MaxSAT (greedy) | 30/30 | 0,00313 | 263,60 | 0,00 | 0,00 |

As duas técnicas acertaram todas as tentativas e chegaram às mesmas grades. Como ninguém precisou retirar pistas, as pequenas diferenças de tempo entre as versões com reparo vêm da medição.

### 2.2 Tabuleiros médios (10)

| Método | Acertos | Tempo (s) | Passos até resolver | Violações | Reparos |
|---|---:|---:|---:|---:|---:|
| LTN | 29/30 | 0,06087 | 41,48 | 0,20 | 0,00 |
| LBM | 23/30 | 0,01441 | 1464,74 | 1,47 | 0,00 |
| LTN + MaxSAT (degree) | 30/30 | 0,06313 | 45,20 | 0,00 | 0,03 |
| LTN + MaxSAT (random) | 30/30 | 0,06283 | 45,20 | 0,00 | 0,03 |
| LTN + MaxSAT (greedy) | 30/30 | 0,06270 | 45,20 | 0,00 | 0,03 |
| LBM + MaxSAT (degree) | 24/30 | 0,02319 | 1719,21 | 0,30 | 0,43 |
| LBM + MaxSAT (random) | 29/30 | 0,01856 | 2949,90 | 0,07 | 0,30 |
| LBM + MaxSAT (greedy) | 24/30 | 0,02527 | 1719,21 | 0,27 | 0,40 |

A LTN  errou somente o tabuleiro 12 com a semente 0. As três estratégias corrigiram esse caso. A LBM errou sete vezes. Com random, corrigiu seis desses erros. Com degree ou greedy, corrigiu um. Foi nos médios que o sorteio mais ajudou a LBM.

### 2.3 Tabuleiros difíceis (10)

| Método | Acertos | Tempo (s) | Passos até resolver | Violações | Reparos |
|---|---:|---:|---:|---:|---:|
| LTN | 20/30 | 0,10476 | 65,40 | 2,20 | 0,00 |
| LBM | 17/30 | 0,02240 | 2580,47 | 2,47 | 0,00 |
| LTN + MaxSAT (degree) | 25/30 | 0,13296 | 86,20 | 0,87 | 0,27 |
| LTN + MaxSAT (random) | 24/30 | 0,13267 | 83,04 | 0,93 | 0,27 |
| LTN + MaxSAT (greedy) | 25/30 | 0,13192 | 86,20 | 0,90 | 0,27 |
| LBM + MaxSAT (degree) | 17/30 | 0,03778 | 2580,47 | 1,90 | 0,60 |
| LBM + MaxSAT (random) | 17/30 | 0,03351 | 2580,47 | 1,40 | 0,53 |
| LBM + MaxSAT (greedy) | 17/30 | 0,03185 | 2580,47 | 1,47 | 0,57 |

Nos difíceis, os dois métodos acertaram juntos em 11 tentativas e só deram a mesma resposta em três. No tabuleiro 29, semente 0, a LTN com random acertou linhas, colunas e blocos, mas mudou uma pista. Essa resposta foi rejeitada. A LBM ficou com 17 acertos com ou sem reparo.

### 2.4 Heurísticas do MaxSAT

Os valores abaixo são da execução original. Os [resultados atuais](https://github.com/pwtheus/sudoku-ia/actions/workflows/testes.yml) ficam disponíveis junto com os testes da versão atual.

| Heurística | Acertos em 180 | Reparos totais | Reparos médios | Tempo médio (s) |
|---|---:|---:|---:|---:|
| degree | 156 | 40 | 0,222 | 0,04769 |
| random | 160 | 34 | 0,189 | 0,04602 |
| greedy | 156 | 38 | 0,211 | 0,04666 |

Cada estratégia teve 90 tentativas com a LTN e 90 com a LBM. Em apenas 27 das 180 foi possível liberar uma pista. Nas demais, a primeira resposta já estava correta ou nenhuma pista participava dos conflitos.

**Como escolhemos a pista.** Degree escolhe a que aparece em mais conflitos. Random sorteia uma das candidatas. Greedy testa cada retirada e escolhe a que deixa menos conflitos definidos.

**O que mudou em greedy.** Na execução original, a casa vazia podia gerar erros provisórios. Agora, se uma regra depende da casa liberada, deixamos essa regra pendente até a próxima tentativa. A conferência final continua exigindo todas as pistas. Com uma retirada por vez, eliminar o maior número de conflitos deixa o menor número de conflitos restantes. Por isso, com o mesmo desempate, greedy e degree escolhem a mesma casa.

O ajuste mantém os acertos da tabela. Greedy passa a fazer 9 reparos na LTN e 31 na LBM, totalizando 40. Para cada dificuldade, os passos e as violações de greedy passam a coincidir com os de degree. A tabela preserva os tempos e as contagens originais para permitir a conferência com o CSV.

## 3. Discussão

### 3.1 Comparação direta LTN × LBM

#### 1. As soluções foram idênticas?

Comparamos as 16 casas das propostas sem reparo, sempre com o mesmo tabuleiro e a mesma semente. O número indica quantas casas diferem. **V** significa que ambos acertaram, **L** que só a LTN acertou, **B** que só a LBM acertou e **F** que ambos falharam.

| Tabuleiro | Semente 0 | Semente 1 | Semente 2 |
|---|---:|---:|---:|
| 1 | 0 V | 0 V | 0 V |
| 2 | 0 V | 0 V | 0 V |
| 3 | 0 V | 0 V | 0 V |
| 4 | 0 V | 0 V | 0 V |
| 5 | 0 V | 0 V | 0 V |
| 6 | 0 V | 0 V | 0 V |
| 7 | 0 V | 0 V | 0 V |
| 8 | 0 V | 0 V | 0 V |
| 9 | 0 V | 0 V | 0 V |
| 10 | 0 V | 0 V | 0 V |
| 11 | 2 L | 0 V | 4 V |
| 12 | 7 F | 3 L | 0 V |
| 13 | 0 V | 4 V | 0 V |
| 14 | 0 V | 4 V | 4 V |
| 15 | 0 V | 2 L | 0 V |
| 16 | 0 V | 4 V | 5 L |
| 17 | 0 V | 2 L | 0 V |
| 18 | 0 V | 2 L | 0 V |
| 19 | 0 V | 0 V | 4 V |
| 20 | 0 V | 0 V | 0 V |
| 21 | 8 V | 4 L | 8 L |
| 22 | 2 L | 7 L | 4 V |
| 23 | 6 B | 8 V | 8 V |
| 24 | 9 B | 12 L | 8 V |
| 25 | 12 V | 6 B | 0 V |
| 26 | 13 L | 8 F | 6 L |
| 27 | 6 B | 0 V | 10 B |
| 28 | 10 V | 8 F | 7 L |
| 29 | 9 F | 0 V | 5 L |
| 30 | 10 V | 15 B | 16 F |

Em 50 dos 90 pares as grades foram iguais. Em outros 14, as duas respostas foram válidas e diferentes. No tabuleiro 25, com a semente 0, mudaram 12 casas. Ainda assim, as duas grades respeitaram todas as pistas. Comparar com um único gabarito descartaria uma solução correta.

#### 2. Qual convergiu primeiro?

A LBM foi mais rápida nas três dificuldades. Para não tratar uma falha rápida como convergência, separamos os 64 pares em que ambos resolveram.

| Dificuldade | Pares válidos | LTN (s) | LBM (s) |
|---|---:|---:|---:|
| Fácil | 30 | 0,02990 | 0,00351 |
| Média | 23 | 0,05939 | 0,00880 |
| Difícil | 11 | 0,09845 | 0,01156 |
| Geral | 64 | 0,05228 | 0,00680 |

Incluindo também as falhas, a LTN levou em média 65,18 ms e a LBM, 13,44 ms. A LBM só atualiza as cláusulas afetadas pela mudança de um bit. A LTN recalcula as regras e seus gradientes a cada passo. Os tempos dependem da máquina.

#### 3. Como os resultados variaram com a semente?

Para medir a estabilidade, comparamos três execuções de cada tabuleiro. Calculamos a variância amostral dos tempos e das violações em cada trio. Depois tiramos a média das 30 variâncias. Assim, comparamos o efeito da semente sem misturar tabuleiros de dificuldades diferentes.

| Método | Variância do tempo (s²) | Variância das violações | Grades que variaram | Duas ou mais respostas válidas distintas |
|---|---:|---:|---:|---:|
| LTN | 0,00059535 | 4,80 | 16/30 | 14/30 |
| LBM | 0,00009749 | 6,40 | 19/30 | 9/30 |

A LTN acertou 21 tabuleiros nas três sementes. A LBM acertou 17. Uma mudança de grade tanto pode indicar uma falha quanto outra solução válida. Por isso, a última coluna conta apenas variações entre respostas corretas.

#### 4. Quando uma falhou, a outra também falhou?

| LTN / LBM | LBM acertou | LBM falhou | Total |
|---|---:|---:|---:|
| LTN acertou | 64 | 15 | 79 |
| LTN falhou | 6 | 5 | 11 |
| Total | 70 | 20 | 90 |

As duas falharam juntas em cinco pares de tabuleiro e semente. Foram (12, 0), (26, 1), (28, 1), (29, 0) e (30, 2). Em 21 pares, apenas uma acertou. Nos 64 acertos em comum, ambas tiveram zero violações e a mesma qualidade pelo critério do trabalho.

#### 5. Quais regras falharam?

| Método | Tentativas com erro | R1 | R2 | R3 | R4 | R5 |
|---|---:|---:|---:|---:|---:|---:|
| LTN | 11 | 0 | 24 | 24 | 24 | 0 |
| LBM | 20 | 0 | 46 | 50 | 22 | 0 |

Os números contam cláusulas, não tabuleiros. Uma repetição pode vir acompanhada da ausência de outro número. Na LTN houve empate entre linhas, colunas e blocos. Na LBM apareceram mais violações de coluna, seguidas de perto pelas de linha. A amostra é pequena para afirmar que a LBM tem uma dificuldade especial com colunas.

R1 ficou em zero porque, na resposta final, escolhemos um único número por casa. Mesmo que duas opções empatem, a função argmax devolve apenas uma delas. R5 ficou em zero porque os métodos sem reparo mantêm as pistas. Depois de um reparo, voltamos a conferir todas as pistas.

### 3.2 Discussão geral

**6. Quando a LTN foi melhor?** Nos médios, a LTN teve seis acertos a mais. Nos difíceis, teve três a mais. Ela ajusta as 64 notas ao mesmo tempo. A função de perda combina a insatisfação das regras com uma penalidade para erros nas pistas. Mesmo uma nota alta pode levar a uma grade errada, como no tabuleiro 12.

**7. Quando a LBM foi melhor?** Foi mais rápida nas três dificuldades e acertou seis casos difíceis que a LTN errou. Cada cláusula violada acrescenta dez unidades à energia. A LBM aceita mudanças que mantêm ou diminuem essa energia. No início, pode aceitar uma piora para sair de uma situação ruim. Conforme a temperatura cai, isso fica menos provável.

**8. Qual estratégia teve mais acertos?** Random acertou quatro vezes a mais no total. Uma pista pode aparecer em muitos conflitos mesmo estando correta. Sortear outra pista ajudou em alguns casos, mas só houve 27 oportunidades de reparo. O resultado pode mudar em outro conjunto de tabuleiros.

**9. Quem aproveitou mais o reparo?** Cada método ganhou seis acertos com sua melhor estratégia. A LTN recuperou 6 de 11 falhas e a LBM, 6 de 20. A recuperação proporcional foi maior na LTN. Como aumentamos a semente em uma unidade a cada nova tentativa, parte da melhora pode vir da mudança no ponto de partida.

**10. A LBM gerou soluções a partir do vazio?** Sim. No tabuleiro 30 ela produziu duas grades válidas, uma para cada uma das sementes 0 e 1. Podemos conferir que até as primeiras linhas são diferentes.

| Linha | Semente 0 | Semente 1 |
|---|---|---|
| 1 | 2 3 1 4 | 3 1 2 4 |
| 2 | 4 1 3 2 | 2 4 3 1 |
| 3 | 3 4 2 1 | 4 3 1 2 |
| 4 | 1 2 4 3 | 1 2 4 3 |

Com a semente 2, a LBM deixou oito violações. Não havia pistas para relaxar. O exemplo ilustra tanto a geração a partir das regras quanto a possibilidade de a amostragem terminar sem encontrar uma configuração válida.

**11. Quais são os limites?** A LTN pode atingir o limite de passos antes de resolver. A LBM pode esfriar cedo demais. O reparo também pode liberar uma pista importante e terminar com uma solução que só funciona sem ela. Na execução original, isso aconteceu em 39 das 270 tentativas da LBM com reparo que avaliamos. Por isso, mesmo com energia zero, conferimos a grade contra a entrada original.

## 4. Trace de resolução

Usamos três tabuleiros diferentes, um por estratégia. Zero representa uma casa vazia. A chamada 0 é a primeira tentativa. A chamada 1 é a nova tentativa depois de liberar uma pista. As tabelas expansíveis mostram a satisfação a cada passo. Os valores completos estão no [arquivo de rastros](../results.traces.json).

### 4.1 Tabuleiro 12 com degree e semente 0

Entrada

~~~text
0 0 3 0
0 0 0 0
4 1 2 3
3 0 0 0
~~~

| Chamada | Passos | Violações | Pista retirada | Proposta por linha |
|---:|---:|---:|---|---|
| 0 | 100 | 6 | (3, 2) | 1234 / 2412 / 4123 / 3241 |
| 1 | 53 | 0 | Nenhuma | 1432 / 2314 / 4123 / 3241 |

Solução final após 1 reparo

~~~text
1 4 3 2
2 3 1 4
4 1 2 3
3 2 4 1
~~~

<details>
<summary>Satisfação da LTN em cada iteração</summary>

| Passo | Chamada 0 | Chamada 1 |
|---:|---:|---:|
| 0 | 0,163262 | 0,172782 |
| 1 | 0,202390 | 0,214242 |
| 2 | 0,244181 | 0,258224 |
| 3 | 0,286648 | 0,302454 |
| 4 | 0,327650 | 0,344492 |
| 5 | 0,365211 | 0,382110 |
| 6 | 0,397798 | 0,413628 |
| 7 | 0,424477 | 0,438130 |
| 8 | 0,444973 | 0,455547 |
| 9 | 0,459649 | 0,466603 |
| 10 | 0,469412 | 0,472622 |
| 11 | 0,475523 | 0,475221 |
| 12 | 0,479345 | 0,475976 |
| 13 | 0,482112 | 0,476184 |
| 14 | 0,484790 | 0,476777 |
| 15 | 0,488054 | 0,478336 |
| 16 | 0,492314 | 0,481161 |
| 17 | 0,497770 | 0,485342 |
| 18 | 0,504459 | 0,490815 |
| 19 | 0,512285 | 0,497397 |
| 20 | 0,521043 | 0,504817 |
| 21 | 0,530441 | 0,512732 |
| 22 | 0,540115 | 0,520754 |
| 23 | 0,549661 | 0,528485 |
| 24 | 0,558674 | 0,535562 |
| 25 | 0,566804 | 0,541713 |
| 26 | 0,573819 | 0,546811 |
| 27 | 0,579661 | 0,550907 |
| 28 | 0,584463 | 0,554228 |
| 29 | 0,588534 | 0,557135 |
| 30 | 0,592281 | 0,560041 |
| 31 | 0,596130 | 0,563338 |
| 32 | 0,600436 | 0,567326 |
| 33 | 0,605434 | 0,572187 |
| 34 | 0,611222 | 0,577979 |
| 35 | 0,617779 | 0,584654 |
| 36 | 0,625000 | 0,592096 |
| 37 | 0,632738 | 0,600153 |
| 38 | 0,640848 | 0,608676 |
| 39 | 0,649215 | 0,617544 |
| 40 | 0,657773 | 0,626679 |
| 41 | 0,666507 | 0,636050 |
| 42 | 0,675433 | 0,645662 |
| 43 | 0,684582 | 0,655537 |
| 44 | 0,693968 | 0,665697 |
| 45 | 0,703570 | 0,676151 |
| 46 | 0,713314 | 0,686884 |
| 47 | 0,723075 | 0,697866 |
| 48 | 0,732681 | 0,709056 |
| 49 | 0,741933 | 0,720412 |
| 50 | 0,750628 | 0,731899 |
| 51 | 0,758583 | 0,743492 |
| 52 | 0,765658 | 0,755179 |
| 53 | 0,771775 | 0,766974 |
| 54 | 0,776931 | — |
| 55 | 0,781197 | — |
| 56 | 0,784701 | — |
| 57 | 0,787604 | — |
| 58 | 0,790064 | — |
| 59 | 0,792215 | — |
| 60 | 0,794146 | — |
| 61 | 0,795906 | — |
| 62 | 0,797508 | — |
| 63 | 0,798942 | — |
| 64 | 0,800192 | — |
| 65 | 0,801248 | — |
| 66 | 0,802117 | — |
| 67 | 0,802825 | — |
| 68 | 0,803413 | — |
| 69 | 0,803928 | — |
| 70 | 0,804408 | — |
| 71 | 0,804875 | — |
| 72 | 0,805329 | — |
| 73 | 0,805760 | — |
| 74 | 0,806152 | — |
| 75 | 0,806491 | — |
| 76 | 0,806775 | — |
| 77 | 0,807013 | — |
| 78 | 0,807220 | — |
| 79 | 0,807410 | — |
| 80 | 0,807597 | — |
| 81 | 0,807784 | — |
| 82 | 0,807970 | — |
| 83 | 0,808147 | — |
| 84 | 0,808310 | — |
| 85 | 0,808455 | — |
| 86 | 0,808580 | — |
| 87 | 0,808692 | — |
| 88 | 0,808797 | — |
| 89 | 0,808900 | — |
| 90 | 0,809005 | — |
| 91 | 0,809112 | — |
| 92 | 0,809219 | — |
| 93 | 0,809321 | — |
| 94 | 0,809417 | — |
| 95 | 0,809507 | — |
| 96 | 0,809591 | — |
| 97 | 0,809672 | — |
| 98 | 0,809753 | — |
| 99 | 0,809835 | — |
| 100 | 0,809917 | — |

</details>

A primeira resposta repetiu o 2 na segunda linha, na segunda coluna e no bloco superior esquerdo. Cada repetição também deixou um número faltando. Isso explica as seis violações. Ao liberar o 1 da posição (3, 2), a LTN encontrou uma solução em mais 53 passos e recolocou o 1. A satisfação caiu de 0,80992 para 0,76697, mas a nova resposta passou em todas as regras.

### 4.2 Tabuleiro 24 com random e semente 0

Entrada

~~~text
0 0 0 0
0 0 0 3
0 0 3 1
0 0 0 0
~~~

| Chamada | Passos | Violações | Pista retirada | Proposta por linha |
|---:|---:|---:|---|---|
| 0 | 100 | 6 | (2, 4) | 3214 / 2423 / 4231 / 1342 |
| 1 | 96 | 0 | Nenhuma | 3142 / 4213 / 2431 / 1324 |

Solução final após 1 reparo

~~~text
3 1 4 2
4 2 1 3
2 4 3 1
1 3 2 4
~~~

<details>
<summary>Satisfação da LTN em cada iteração</summary>

| Passo | Chamada 0 | Chamada 1 |
|---:|---:|---:|
| 0 | 0,163262 | 0,172782 |
| 1 | 0,206998 | 0,219063 |
| 2 | 0,253822 | 0,267913 |
| 3 | 0,301092 | 0,316338 |
| 4 | 0,345874 | 0,361121 |
| 5 | 0,385397 | 0,399350 |
| 6 | 0,417523 | 0,428945 |
| 7 | 0,441118 | 0,449051 |
| 8 | 0,456213 | 0,460172 |
| 9 | 0,463925 | 0,463965 |
| 10 | 0,466120 | 0,462742 |
| 11 | 0,464919 | 0,458862 |
| 12 | 0,462248 | 0,454277 |
| 13 | 0,459578 | 0,450352 |
| 14 | 0,457870 | 0,447892 |
| 15 | 0,457660 | 0,447269 |
| 16 | 0,459157 | 0,448555 |
| 17 | 0,462353 | 0,451623 |
| 18 | 0,467078 | 0,456208 |
| 19 | 0,473057 | 0,461952 |
| 20 | 0,479928 | 0,468431 |
| 21 | 0,487276 | 0,475182 |
| 22 | 0,494654 | 0,481736 |
| 23 | 0,501623 | 0,487661 |
| 24 | 0,507803 | 0,492617 |
| 25 | 0,512921 | 0,496408 |
| 26 | 0,516868 | 0,499019 |
| 27 | 0,519716 | 0,500628 |
| 28 | 0,521707 | 0,501568 |
| 29 | 0,523194 | 0,502250 |
| 30 | 0,524568 | 0,503079 |
| 31 | 0,526174 | 0,504374 |
| 32 | 0,528253 | 0,506321 |
| 33 | 0,530923 | 0,508970 |
| 34 | 0,534181 | 0,512246 |
| 35 | 0,537927 | 0,515996 |
| 36 | 0,542004 | 0,520033 |
| 37 | 0,546240 | 0,524182 |
| 38 | 0,550477 | 0,528313 |
| 39 | 0,554606 | 0,532365 |
| 40 | 0,558570 | 0,536351 |
| 41 | 0,562374 | 0,540347 |
| 42 | 0,566070 | 0,544477 |
| 43 | 0,569741 | 0,548885 |
| 44 | 0,573486 | 0,553715 |
| 45 | 0,577398 | 0,559090 |
| 46 | 0,581560 | 0,565099 |
| 47 | 0,586029 | 0,571791 |
| 48 | 0,590842 | 0,579169 |
| 49 | 0,596013 | 0,587194 |
| 50 | 0,601541 | 0,595789 |
| 51 | 0,607414 | 0,604841 |
| 52 | 0,613611 | 0,614212 |
| 53 | 0,620114 | 0,623743 |
| 54 | 0,626899 | 0,633272 |
| 55 | 0,633946 | 0,642637 |
| 56 | 0,641229 | 0,651693 |
| 57 | 0,648714 | 0,660317 |
| 58 | 0,656354 | 0,668414 |
| 59 | 0,664087 | 0,675922 |
| 60 | 0,671839 | 0,682814 |
| 61 | 0,679533 | 0,689093 |
| 62 | 0,687101 | 0,694803 |
| 63 | 0,694489 | 0,700023 |
| 64 | 0,701668 | 0,704867 |
| 65 | 0,708623 | 0,709485 |
| 66 | 0,715347 | 0,714046 |
| 67 | 0,721828 | 0,718728 |
| 68 | 0,728042 | 0,723696 |
| 69 | 0,733956 | 0,729075 |
| 70 | 0,739525 | 0,734918 |
| 71 | 0,744703 | 0,741175 |
| 72 | 0,749454 | 0,747682 |
| 73 | 0,753760 | 0,754186 |
| 74 | 0,757632 | 0,760390 |
| 75 | 0,761111 | 0,766025 |
| 76 | 0,764268 | 0,770904 |
| 77 | 0,767186 | 0,774958 |
| 78 | 0,769946 | 0,778225 |
| 79 | 0,772605 | 0,780817 |
| 80 | 0,775178 | 0,782882 |
| 81 | 0,777633 | 0,784567 |
| 82 | 0,779894 | 0,785997 |
| 83 | 0,781868 | 0,787272 |
| 84 | 0,783478 | 0,788470 |
| 85 | 0,784712 | 0,789649 |
| 86 | 0,785640 | 0,790856 |
| 87 | 0,786385 | 0,792129 |
| 88 | 0,787078 | 0,793496 |
| 89 | 0,787801 | 0,794983 |
| 90 | 0,788580 | 0,796620 |
| 91 | 0,789392 | 0,798450 |
| 92 | 0,790195 | 0,800546 |
| 93 | 0,790952 | 0,803018 |
| 94 | 0,791655 | 0,806027 |
| 95 | 0,792334 | 0,809786 |
| 96 | 0,793049 | 0,814560 |
| 97 | 0,793864 | — |
| 98 | 0,794826 | — |
| 99 | 0,795936 | — |
| 100 | 0,797149 | — |

</details>

Na chamada inicial, a segunda linha tinha dois números 2 e faltava o 1. Random retirou o 3 de (2, 4). A nova proposta recuperou esse 3 e passou na conferência das três pistas. O custo total foi 196 passos, contando a primeira tentativa.

### 4.3 Tabuleiro 27 com greedy e semente 0

Entrada

~~~text
0 0 0 0
0 0 0 0
0 0 0 4
4 0 2 0
~~~

| Chamada | Passos | Violações | Pista retirada | Proposta por linha |
|---:|---:|---:|---|---|
| 0 | 100 | 6 | (4, 3) | 1241 / 3412 / 2314 / 4123 |
| 1 | 64 | 0 | Nenhuma | 2143 / 3412 / 1234 / 4321 |

Solução final após 1 reparo

~~~text
2 1 4 3
3 4 1 2
1 2 3 4
4 3 2 1
~~~

<details>
<summary>Satisfação da LTN em cada iteração</summary>

| Passo | Chamada 0 | Chamada 1 |
|---:|---:|---:|
| 0 | 0,163262 | 0,172782 |
| 1 | 0,206973 | 0,218898 |
| 2 | 0,253729 | 0,267699 |
| 3 | 0,300873 | 0,316219 |
| 4 | 0,345461 | 0,361237 |
| 5 | 0,384726 | 0,399794 |
| 6 | 0,416556 | 0,429740 |
| 7 | 0,439852 | 0,450151 |
| 8 | 0,454690 | 0,461485 |
| 9 | 0,462215 | 0,465395 |
| 10 | 0,464306 | 0,464211 |
| 11 | 0,463079 | 0,460326 |
| 12 | 0,460447 | 0,455725 |
| 13 | 0,457867 | 0,451794 |
| 14 | 0,456292 | 0,449354 |
| 15 | 0,456253 | 0,448788 |
| 16 | 0,457962 | 0,450170 |
| 17 | 0,461415 | 0,453376 |
| 18 | 0,466452 | 0,458143 |
| 19 | 0,472802 | 0,464110 |
| 20 | 0,480112 | 0,470852 |
| 21 | 0,487964 | 0,477897 |
| 22 | 0,495904 | 0,484768 |
| 23 | 0,503479 | 0,491018 |
| 24 | 0,510285 | 0,496293 |
| 25 | 0,516021 | 0,500377 |
| 26 | 0,520550 | 0,503244 |
| 27 | 0,523925 | 0,505062 |
| 28 | 0,526383 | 0,506165 |
| 29 | 0,528297 | 0,506977 |
| 30 | 0,530089 | 0,507931 |
| 31 | 0,532141 | 0,509382 |
| 32 | 0,534732 | 0,511560 |
| 33 | 0,537999 | 0,514551 |
| 34 | 0,541949 | 0,518317 |
| 35 | 0,546480 | 0,522730 |
| 36 | 0,551431 | 0,527627 |
| 37 | 0,556627 | 0,532847 |
| 38 | 0,561922 | 0,538280 |
| 39 | 0,567227 | 0,543881 |
| 40 | 0,572523 | 0,549673 |
| 41 | 0,577858 | 0,555740 |
| 42 | 0,583333 | 0,562200 |
| 43 | 0,589082 | 0,569173 |
| 44 | 0,595245 | 0,576762 |
| 45 | 0,601958 | 0,585027 |
| 46 | 0,609330 | 0,593983 |
| 47 | 0,617442 | 0,603597 |
| 48 | 0,626343 | 0,613805 |
| 49 | 0,636042 | 0,624529 |
| 50 | 0,646505 | 0,635691 |
| 51 | 0,657646 | 0,647231 |
| 52 | 0,669321 | 0,659106 |
| 53 | 0,681320 | 0,671278 |
| 54 | 0,693381 | 0,683692 |
| 55 | 0,705201 | 0,696244 |
| 56 | 0,716474 | 0,708770 |
| 57 | 0,726929 | 0,721045 |
| 58 | 0,736361 | 0,732821 |
| 59 | 0,744662 | 0,743872 |
| 60 | 0,751819 | 0,754047 |
| 61 | 0,757897 | 0,763312 |
| 62 | 0,763017 | 0,771761 |
| 63 | 0,767314 | 0,779604 |
| 64 | 0,770916 | 0,787137 |
| 65 | 0,773928 | — |
| 66 | 0,776430 | — |
| 67 | 0,778483 | — |
| 68 | 0,780142 | — |
| 69 | 0,781466 | — |
| 70 | 0,782519 | — |
| 71 | 0,783364 | — |
| 72 | 0,784066 | — |
| 73 | 0,784675 | — |
| 74 | 0,785230 | — |
| 75 | 0,785753 | — |
| 76 | 0,786253 | — |
| 77 | 0,786731 | — |
| 78 | 0,787184 | — |
| 79 | 0,787612 | — |
| 80 | 0,788018 | — |
| 81 | 0,788406 | — |
| 82 | 0,788788 | — |
| 83 | 0,789172 | — |
| 84 | 0,789567 | — |
| 85 | 0,789977 | — |
| 86 | 0,790407 | — |
| 87 | 0,790860 | — |
| 88 | 0,791343 | — |
| 89 | 0,791863 | — |
| 90 | 0,792435 | — |
| 91 | 0,793069 | — |
| 92 | 0,793776 | — |
| 93 | 0,794560 | — |
| 94 | 0,795414 | — |
| 95 | 0,796324 | — |
| 96 | 0,797268 | — |
| 97 | 0,798219 | — |
| 98 | 0,799148 | — |
| 99 | 0,800034 | — |
| 100 | 0,800858 | — |

</details>

O 1 apareceu duas vezes na primeira linha. A única pista candidata era o 2 da posição (4, 3). Greedy liberou essa casa e a LTN recuperou o 2 na nova tentativa. Ao todo foram 100 passos iniciais, mais 64 depois do reparo.

## 5. Referências consultadas

- Edjard Mota. [Trabalho 3 — Raciocínio em NeSy AI](../ENUNCIADO.pdf). ICOMP/UFAM, 2026. Regras, algoritmos, protocolo e critérios de avaliação.
- Material do professor no ZIP. [Teoria](teoria.md), [resumo de IA neuro-simbólica](neurosymbolic_resumo.md) e README original.
- [LTNtorch, operadores fuzzy](https://github.com/logictensornetworks/LTNtorch/blob/main/ltn/fuzzy_ops.py). Implementação de AggregPMeanError e SatAgg.

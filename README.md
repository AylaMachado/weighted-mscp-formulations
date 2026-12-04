# MC859 — Weighted Minimum Sum Coloring Problem (WMSCP)

Repositório do projeto desenvolvido para a disciplina **MC859 — Projeto em Teoria da Computação** (UNICAMP).

Este trabalho estuda o **Weighted Minimum Sum Coloring Problem (WMSCP)**, uma extensão ponderada do *Minimum Sum Coloring Problem* (MSCP) com motivação no escalonamento hospitalar (priorização de pacientes em jejum e redução do tempo acumulado de espera). O projeto estende e compara três formulações matemáticas exatas resolvidas com **Gurobi** — Formulação Compacta ($\text{MIP}_C$), Formulação por Representantes ($\text{MIP}_R$) e Formulação Estendida via Geração de Colunas ($\text{MIP}_E$) — avaliando o impacto de uma heurística construtiva (**DSATUR Ponderada**) como *warm-start* frente ao *cold-start*.

---

## Estrutura do Repositório

```text
.
├── src/
│   ├── graph_loader.py          # Parser de instâncias DIMACS (.col) e pesos opcionais (.col.w)
│   ├── heuristic_primal.py      # Heurística construtiva DSATUR Ponderada para o WMSCP
│   ├── model_mipc.py            # Formulação Compacta (MIP_C) no Gurobi
│   ├── model_mipr.py            # Formulação por Representantes (MIP_R) no Gurobi
│   ├── model_mipe.py            # Formulação Estendida via Geração de Colunas (MIP_E) no Gurobi
│   └── run_comparison.py        # Script de benchmark (Cold-Start vs. Warm-Start) e exportação CSV
├── instances/                   # Instâncias DIMACS (.col) e arquivos de pesos (.col.w)
├── plots/                       # Gráficos gerados dos experimentos
├── results/                     # Resultados consolidados em CSV (formulations_comparison.csv)
└── README.md
```

---

## Pré-requisitos

* **Python 3.10+**
* **Gurobi Optimizer** com licença ativa (acadêmica ou comercial) e o pacote `gurobipy`
* Bibliotecas Python:
  * `gurobipy`
  * `networkx`
  * `pandas`

---

## Instalação

1. Clone o repositório:
   ```bash
   git clone git@github.com:AylaMachado/weighted-mscp-formulations.git
   cd weighted-mscp-formulations
   ```

2. Instale as dependências:
   ```bash
   pip install gurobipy networkx pandas
   ```

---

## Formato das Instâncias

As instâncias devem estar no diretório `instances/`:

* **Grafo (`.col`):** Formato padrão DIMACS (linhas `p edge <n> <m>` e `e <u> <v>`, com vértices indexados a partir de 1).
* **Pesos (`.col.w`, opcional):** Arquivo com o mesmo nome da instância acrescido de `.w` (ex.: `myciel3.col.w`), contendo um peso numérico $w_v > 0$ por linha para cada vértice. Caso o arquivo `.col.w` não exista, o carregador assume automaticamente $w_v = 1.0$ para todos os vértices (MSCP clássico).

---

## Execução dos Experimentos

### Benchmark completo (`MIP_C` vs. `MIP_R` vs. `MIP_E`)

Para executar a comparação geral nos modos *Cold-Start* e *Warm-Start* sobre o conjunto de instâncias padrão (`myciel3.col`, `myciel4.col`, `queen5_5.col`, `queen6_6.col`, `2-Insertions_3.col` e `huck.col`):

```bash
python run_comparison.py
```

Ao final da execução:
* Uma tabela consolidada é exibida no terminal.
* O relatório completo é salvo em `results/formulations_comparison.csv` com as colunas: `instance`, `n`, `m`, `density`, `formulation`, `mode`, `heuristic_time`, `lower_bound`, `upper_bound`, `colors_found`, `runtime`, `node_count`, `mip_gap` e `status`.

### Execução individual de módulos

Cada arquivo (`graph_loader.py`, `heuristic_primal.py`, `model_mipc.py`, `model_mipr.py` e `model_mipe.py`) possui um bloco de testes comentado ao final para validação isolada em instâncias específicas. Também é possível importar e chamar diretamente as funções em Python:

```python
from model_mipc import solve_mip_compact
from model_mipr import solve_mip_representatives
from model_mipe import solve_column_generation

res = solve_mip_compact("instances/myciel4.col", time_limit=600.0, threads=1, use_warm_start=True)
print(res)
```
---

## Principais Referências

* **Furini, F., Malaguti, E., Martin, S., & Ternier, I.-C. (2018).** *ILP Models and Column Generation for the Minimum Sum Coloring Problem.* Electronic Notes in Discrete Mathematics, 64, 215–224.
* **Kubicka, E., & Schwenk, A. J. (1989).** *An Introduction to Chromatic Sums.* Proceedings of the 17th ACM Annual Computer Science Conference, 39–45.
* **Cardoen, B., Demeulemeester, E., & Beliën, J. (2010).** *Operating Room Planning and Scheduling: A Literature Review.* European Journal of Operational Research, 201(3), 921–932.
* **Campêlo, M., Corrêa, R., & Frota, Y. (2004).** *Cliques, Holes and the Vertex Coloring Polytope.* Information Processing Letters, 89(4), 159–164.
* **Li, Y., Lucet, C., Moukrim, A., & Sghiouer, K. (2009).** *Greedy Algorithms for the Minimum Sum Coloring Problem.* Logistique et Transports Conference.
* **Brélaz, D. (1979).** *New Methods to Color the Vertices of a Graph.* Communications of the ACM, 22(4), 251–256.

---

## Autoria

* **Aluna:** Ayla Cristine Pereira Machado 
* **Disciplina:** MC859 — Projeto em Teoria da Computação (2º semestre de 2026)
* **Instituição:** Instituto de Computação — UNICAMP
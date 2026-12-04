import os
import time
import gurobipy as gp
from gurobipy import GRB
from graph_loader import load_dimacs_graph, load_dimacs_weights
from heuristic_primal import dsatur_weighted_mscp

def solve_mip_compact(graph_path: str, time_limit: float = 600.0, threads: int = 1, use_warm_start: bool = False):
    """
    Resolve o WMSCP via MIP_C.
    Se use_warm_start=True, executa previamente a heurística gulosa DSATUR Ponderada nas variaveis x[v, i].Start
    do Gurobi para acelerar a convergência.
    """

    G, n, m, density, k = load_dimacs_graph(graph_path)  # Carrega a estrutura do grafo
    nodes = sorted(list(G.nodes()))                      # Lista com todos os vértices
    node_weights = load_dimacs_weights(graph_path, n)    # Carrega os pesos de prioridade de cada vértice

    # Se warm-start estiver ativo, executa a heurística primeiro para obter uma solução inicial viável
    heuristic_sol = None
    heuristic_time = 0.0
    if use_warm_start:
        t_h0 = time.time()                                                   # Registra o tempo inicial
        heuristic_res = dsatur_weighted_mscp(G, node_weights=node_weights)   # Executa a heurística
        heuristic_time = time.time() - t_h0                                  # Registra o tempo gasto pela heurística
        heuristic_sol = heuristic_res["assignment"]                          # Guarda o dicionário de cores atribuídas a cada vértice
        k = max(k, heuristic_res["max_color"])                               # Se a heurística precisar de mais cores que o limite inicial k, expande o espaço de cores

    colors = list(range(1, k + 1))  # Define o conjunto de cores disponíveis (de 1 até k)
    model = gp.Model(f"MSCP_Compact_{os.path.basename(graph_path)}")  # Inicializa o modelo no Gurobi

    # Parametrização do solver
    model.setParam(GRB.Param.OutputFlag, 0)          # Desativa os logs detalhados no terminal
    model.setParam(GRB.Param.TimeLimit, time_limit)  # Define o limite máximo de tempo (segundos)
    model.setParam(GRB.Param.Threads, threads)       # Define o número de threads de CPU

    # Variáveis de decisão: x[v, i] (1 se o vértice 'v' recebe a cor 'i', 0 caso contrário) total: n x k variáveis
    x = model.addVars(nodes, colors, vtype=GRB.BINARY, name="x")

    # Se a heurística estiver ativa, alimenta o atributo .Start do Gurobi (que permite injetar uma solução inicial)
    if use_warm_start and heuristic_sol is not None:
        for v in nodes:
            c_assigned = heuristic_sol[v]  # Cor que a heurística escolheu para o vértice v
            for i in colors:
                # Atribui 1 para a cor escolhida pela heurística e 0 para as restantes variáveis daquele vértice
                x[v, i].Start = 1 if i == c_assigned else 0

    # Definição da função objetivo: Minimiza a soma de (peso do vértice * custo da cor * x[v, i])
    model.setObjective(
        gp.quicksum(node_weights[v] * i * x[v, i] for v in nodes for i in colors),  # Soma ponderada das cores atribuídas aos vértices
        sense=GRB.MINIMIZE  # Define que o objetivo é minimizar a função
    )

    # RESTRIÇÕES

    # Garante que os vértices 'u' e 'v' não compartilhem a mesma cor
    for u, v in G.edges():
        for i in colors:
            model.addConstr(x[u, i] + x[v, i] <= 1, name=f"edge_{u}_{v}_c{i}")  # name: atribui um nome único para cada restrição no solver

    # Garante que cada vértice receba exatamente uma cor
    for v in nodes:
        model.addConstr(gp.quicksum(x[v, i] for i in colors) == 1, name=f"assign_{v}")

    t0 = time.time()               # Registra o tempo inicial de resolução do solver
    model.optimize()               # Executa o Branch-and-Bound do Gurobi
    solve_time = time.time() - t0  # Calcula o tempo total de execução

    colors_found = 0
    if model.SolCount > 0:
        colors_found = max(i for v in nodes for i in colors if x[v, i].X > 0.5)  # Descobre a maior cor utilizada

    # Dicionário estruturado com as principais métricas e resultados
    results = {
        "instance": os.path.basename(graph_path),
        "n": n,
        "m": m,
        "warm_start": use_warm_start,
        "heuristic_time": round(heuristic_time, 4),
        "status": model.Status,                                                   # código de estado final devolvido pelo Gurobi
        "lower_bound": int(round(model.ObjBound)),
        "upper_bound": int(round(model.ObjVal)) if model.SolCount > 0 else None,
        "colors_found": colors_found,
        "runtime": round(solve_time, 3),                                          # tempo total de execução do solver (em segundos)
        "node_count": int(model.NodeCount),                                       # número de nós explorados na árvore de Branch-and-Bound
        "mip_gap": round(model.MIPGap * 100, 2) if model.SolCount > 0 else None   # percentual de gap entre a melhor solução encontrada e o limitante inferior
    }

    return results


# ===================== BLOCO DE TESTES =====================

# samples = os.path.join("instances", "myciel4.col")
# print(f"Executando validacao de Warm-Start para {samples} ...")
# res = solve_mip_compact(samples, use_warm_start=True)

# print("\n" + "=" * 45)
# print("RESULTADO EXPERIMENTAL COM A HEURÍSTICA")
# print("=" * 45)
# for k, v in res.items():
#     print(f"{k:<15}: {v}")
# print("=" * 45)
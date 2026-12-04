from collections import defaultdict
import os
import time
import gurobipy as gp
from gurobipy import GRB
from graph_loader import load_dimacs_graph, load_dimacs_weights
from heuristic_primal import dsatur_weighted_mscp

def solve_mip_representatives(graph_path: str, time_limit: float = 600.0, threads: int = 1, use_warm_start: bool = False):
    """
    Resolve o problema de coloração de grafos utilizando a Formulação por Representantes.
    Inclui suporte a pesos de prioridade por vértice e warm-start opcional.
    """

    G, n, m, density, k = load_dimacs_graph(graph_path)     # Carrega a estrutura do grafo
    nodes = sorted(list(G.nodes()))                         # Lista com todos os vértices
    node_weights = load_dimacs_weights(graph_path, n)       # Carrega os pesos de prioridade de cada vértice

    # Se warm-start estiver ativo, executa a heurística primeiro para obter uma solução inicial viável
    heuristic_sol = None
    heuristic_time = 0.0
    if use_warm_start:
        t_h0 = time.time()                                                   # Registra o tempo inicial
        heuristic_res = dsatur_weighted_mscp(G, node_weights=node_weights)   # Executa a heurística
        heuristic_time = time.time() - t_h0                                  # Registra o tempo gasto pela heurística
        heuristic_sol = heuristic_res["assignment"]                          # Guarda o dicionário de cores atribuídas a cada vértice

    model = gp.Model(f"MSCP_Representatives_{os.path.basename(graph_path)}")  # Inicializa o modelo no Gurobi

    # Parametrização do solver
    model.setParam(GRB.Param.OutputFlag, 0)          # Desativa os logs detalhados no terminal
    model.setParam(GRB.Param.TimeLimit, time_limit)  # Define o limite máximo de tempo (segundos)
    model.setParam(GRB.Param.Threads, threads)       # Define o número de threads de CPU

    # Pré-computa não-vizinhos sem conflito/arestas com v
    N_minus = {v: [u for u in nodes if u < v and not G.has_edge(u, v)] for v in nodes}  # Vértices anteriores que podem representar v
    N_plus = {v: [u for u in nodes if u > v and not G.has_edge(u, v)] for v in nodes}   # Vértices posteriores que podem ser representados por v

    # Variáveis de decisão: x[v, u] (1 se o vértice 'v' é representado pelo representante 'u', 0 caso contrário)
    x = {}
    for v in nodes:
        x[v, v] = model.addVar(vtype=GRB.BINARY, name=f"x_{v}_{v}")      # 1 se o vértice v é o 'representante' da sua cor
        for u in N_minus[v]:
            x[u, v] = model.addVar(vtype=GRB.BINARY, name=f"x_{u}_{v}")  # 1 se o representante u representa o vértice v

    # Se a heurística estiver ativa, inicializa todas as variáveis x[v, u] com 0 e depois ativa os representantes e seus representados
    if use_warm_start and heuristic_sol is not None:
        for var in x.values():
            var.Start = 0

        # Agrupa os vértices por cor escolhida pela heurística
        color_groups = defaultdict(list)
        for v in nodes:
            color_groups[heuristic_sol[v]].append(v)

        # Para cada cor, escolhe o menor vértice para ser o representante (x_{uu} = 1)
        for members in color_groups.values():
            members.sort()
            rep = members[0]
            x[rep, rep].Start = 1  # Ativa o representante

            # Todos os outros membros da mesma cor sem aresta com o representante são cobertos por ele
            for member in members[1:]:
                x[rep, member].Start = 1

    # Definição da função objetivo: Minimiza a soma ponderada das cores baseada na ordem dos representantes ativos
    model.setObjective(
        gp.quicksum(
            node_weights[v] * x[u, v] * gp.quicksum(x[i, i] for i in nodes if i <= u)   # Calcula a cor do representante u (quantidade de representantes ativos até u)
            for v in nodes
            for u in N_minus[v] + [v]
        ),
        sense=GRB.MINIMIZE
    )

    # RESTRIÇÕES

    # Garante que cada vértice v deve ser representado por pelo menos um representante u (que pode ser ele mesmo)
    for v in nodes:
        model.addConstr(
            gp.quicksum(x[u, v] for u in N_minus[v] + [v]) >= 1,   
            name=f"cover_{v}"
        )

    # Garante que se u e w são vizinhos, então não podem ser representados pelo mesmo representante v
    for v in nodes:
        n_plus_v = N_plus[v]
        for i in range(len(n_plus_v)): # Itera sobre todos os pares de vizinhos (u, w) de v
            u = n_plus_v[i]
            for j in range(i + 1, len(n_plus_v)):   # Evita duplicação de pares (u, w) e garante que w > u
                w = n_plus_v[j]
                if G.has_edge(u, w):
                    model.addConstr(
                        x[v, u] + x[v, w] <= x[v, v],
                        name=f"conflict_{v}_{u}_{w}"
                    )

    # Garante que se u é vizinho de v, então u não pode ser representado por v
    for v in nodes:
        for u in N_plus[v]:
            model.addConstr(
                x[v, u] <= x[v, v],
                name=f"link_{v}_{u}"
            )

    t0 = time.time()               # Registra o tempo inicial de resolução do solver
    model.optimize()               # Executa o Branch-and-Bound do Gurobi
    solve_time = time.time() - t0  # Calcula o tempo total de execução

    colors_found = 0
    if model.SolCount > 0:
        colors_found = sum(1 for v in nodes if x[v, v].X > 0.5)  # Conta quantos representantes ativos foram encontrados

    # Dicionário estruturado com as principais métricas e resultados
    results = {
        "instance": os.path.basename(graph_path),
        "n": n,
        "m": m,
        "warm_start": use_warm_start,
        "heuristic_time": round(heuristic_time, 4),
        "status": model.Status,
        "lower_bound": int(round(model.ObjBound)) if model.SolCount > 0 else None,
        "upper_bound": int(round(model.ObjVal)) if model.SolCount > 0 else None,
        "colors_found": colors_found,
        "runtime": round(solve_time, 3),
        "node_count": int(model.NodeCount),
        "mip_gap": round(model.MIPGap * 100, 2) if model.SolCount > 0 else None
    }

    return results


# ===================== BLOCO DE TESTES =====================

# samples = os.path.join("instances", "myciel3.col")
# print(f"Executando formulação por representantes com Warm-Start para: {samples}")
# res = solve_mip_representatives(samples, use_warm_start=True) 

# print("\n" + "=" * 45)
# print("RESULTADO EXPERIMENTAL COM A HEURÍSTICA")
# print("=" * 45)
# for key, value in res.items():
#     print(f"  {key:<15}: {value}")
# print("=" * 45)

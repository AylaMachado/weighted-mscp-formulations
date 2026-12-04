from collections import defaultdict
import os
import time
import gurobipy as gp
from gurobipy import GRB
from graph_loader import load_dimacs_graph, load_dimacs_weights
from heuristic_primal import dsatur_weighted_mscp

def solve_column_generation(graph_path: str, time_limit: float = 600.0, threads: int = 1, use_warm_start: bool = False):
    """
    Resolve o WMSCP via MIP_E (Geração de Colunas).
    Se use_warm_start=True, utiliza a heurística DSATUR Ponderada para semear colunas iniciais.
    Se use_warm_start=False, inicia apenas com colunas triviais para garantir viabilidade.
    """

    G, n, m, density, k = load_dimacs_graph(graph_path)     # Carrega a estrutura do grafo
    nodes = sorted(list(G.nodes()))                         # Lista com todos os vértices
    node_weights = load_dimacs_weights(graph_path, n)       # Carrega os pesos de prioridade de cada vértice

    # Se warm-start estiver ativo, executa a heurística primeiro para obter uma solução inicial viável
    heuristic_sol = {}
    heuristic_time = 0.0
    if use_warm_start:
        t_h0 = time.time()                                                   # Registra o tempo inicial
        heuristic_res = dsatur_weighted_mscp(G, node_weights=node_weights)   # Executa a heurística
        heuristic_time = time.time() - t_h0                                  # Registra o tempo gasto pela heurística
        heuristic_sol = heuristic_res["assignment"]                          # Guarda o dicionário de cores atribuídas a cada vértice
    # Se warm-start não estiver ativo, gera uma solução trivial para garantir viabilidade
    else:
        for v in nodes:
            used_colors = {heuristic_sol[u] for u in G.neighbors(v) if u in heuristic_sol}  # Conjunto de cores já usadas pelos vizinhos do vértice v
            c = 1
            # Atribui a menor cor disponível ao vértice v
            while c in used_colors:
                c += 1
            heuristic_sol[v] = c

    # Atualiza o limite de cores k, se necessário
    if heuristic_sol:
        k = max(k, max(heuristic_sol.values()))

    colors = list(range(1, k + 1))  # Define o conjunto de cores disponíveis (de 1 até k)

    # Agrupa os vértices por cor
    color_groups = defaultdict(set)
    for v, c in heuristic_sol.items():
        color_groups[c].add(v)

    # Adiciona os conjuntos independentes ao pool de colunas iniciais
    columns = [(c, frozenset(s_set)) for c, s_set in color_groups.items()]
    columns_set = set(columns)

    t0 = time.time()  # Registra o tempo inicial
    iter_count = 0    # Contador de iterações

    while True:
        iter_count += 1

        # Parametrização do solver
        model = gp.Model(f"MSCP_Extended_{os.path.basename(graph_path)}")  # Inicializa o modelo linear restrito no Gurobi (Master Problem Restrito - RMP)
        model.setParam(GRB.Param.OutputFlag, 0)                            # Desativa os logs detalhados no terminal
        model.setParam(GRB.Param.Threads, threads)                         # Define o número de threads de CPU
        
        # Variáveis de decisão contínuas lambda para cada coluna
        lam = {}
        for idx, (c, S) in enumerate(columns):
            lam[idx] = model.addVar(lb=0.0, ub=1.0, vtype=GRB.CONTINUOUS, name=f"lam_{c}_{idx}")

        # Definição da função objetivo: Minimiza o custo ponderado das colunas selecionadas
        model.setObjective(
            gp.quicksum(c * sum(node_weights[v] for v in S) * lam[idx] for idx, (c, S) in enumerate(columns)),
            sense=GRB.MINIMIZE
        )

        # RESTRIÇÕES

        # Garante que cada cor c pode ser atribuída a no máximo um conjunto independente
        constr_color = {}   # Dicionário para armazenar as restrições de cores
        for c in colors:
            cols_c = [idx for idx, (col_c, S) in enumerate(columns) if col_c == c]  # Lista de índices das colunas que correspondem à cor c
            # Se houver colunas para a cor c, adiciona a restrição ao modelo
            if cols_c:
                constr_color[c] = model.addConstr(
                    gp.quicksum(lam[idx] for idx in cols_c) <= 1,
                    name=f"color_limit_{c}"
                )

        # Garante que cada vértice v deve ser coberto por pelo menos um conjunto independente
        constr_vertex = {}  # Dicionário para armazenar as restrições de cobertura de vértices
        for v in nodes:
            cols_v = [idx for idx, (c, S) in enumerate(columns) if v in S]  # Lista de índices das colunas que contêm o vértice v
            # Se houver colunas que contenham o vértice v, adiciona a restrição ao modelo
            if cols_v: 
                constr_vertex[v] = model.addConstr(
                    gp.quicksum(lam[idx] for idx in cols_v) >= 1,
                    name=f"cover_{v}"
                )

        model.optimize()  # Resolve a relaxação linear do RMP

        # Extração das variáveis duais para o problema de geração de colunas
        pi = {c: constr_color[c].Pi if c in constr_color else 0.0 for c in colors}      # Dicionário de variáveis duais para cada cor
        mu = {v: constr_vertex[v].Pi if v in constr_vertex else 0.0 for v in nodes}     # Dicionário de variáveis duais para cada vértice

        added_new_column = False
        # Para cada cor, resolve o subproblema de pricing de conjunto independente para achar colunas com custo reduzido negativo
        for c in colors:
            pricing = gp.Model(f"Pricing_Color_{c}")        # Inicializa o modelo do subproblema para a cor c
            pricing.setParam(GRB.Param.OutputFlag, 0)       # Desativa os logs detalhados no terminal
            pricing.setParam(GRB.Param.Threads, threads)    # Define o número de threads de CPU

            y = pricing.addVars(nodes, vtype=GRB.BINARY, name="y")  # Indica se o vértice v pertence ao conjunto independente gerado para a cor c

            # Definição da função objetivo: Maximiza considerando os pesos duais dos vértices e o custo da cor c * w_v
            pricing.setObjective(
                gp.quicksum((mu[v] - c * node_weights[v]) * y[v] for v in nodes),
                sense=GRB.MAXIMIZE
            )

            # RESTRIÇÕES

            # Garante que vértices adjacentes não podem pertencer ao mesmo conjunto independente
            for u, v in G.edges():
                pricing.addConstr(y[u] + y[v] <= 1)

            pricing.optimize()  # Resolve o subproblema de conjunto independente para a cor c

            # Se o custo reduzido for atrativo, gera uma nova coluna
            if pricing.Status == GRB.OPTIMAL and pricing.ObjVal > pi[c] + 1e-5:
                stable_set = frozenset(v for v in nodes if y[v].X > 0.5)    # Conjunto independente gerado para a cor c
                # Adiciona a nova coluna apenas se ela ainda não estiver no pool de colunas
                if stable_set and (c, stable_set) not in columns_set:
                    columns.append((c, stable_set))
                    columns_set.add((c, stable_set))
                    added_new_column = True

        # Critério de parada do loop de geração de colunas
        if not added_new_column or iter_count >= 60 or (time.time() - t0) >= time_limit:
            break

    # Calcula o lower bound a partir da solução ótima do RMP
    lower_bound = int(round(model.ObjVal)) if model.Status == GRB.OPTIMAL else None

    # Converte as variáveis lambda para binárias para resolver o RMP inteiro (Upper Bound)
    for var in lam.values():
        var.VType = GRB.BINARY

    model.setParam(GRB.Param.TimeLimit, max(1.0, time_limit - (time.time() - t0)))  # Define o limite máximo de tempo restante (segundos)
    model.optimize()               # Executa o Branch-and-Bound do Gurobi no pool de colunas
    solve_time = time.time() - t0  # Calcula o tempo total de execução

    colors_found = 0
    if model.SolCount > 0:
        colors_found = len({columns[idx][0] for idx in lam if lam[idx].X > 0.5})  # Número de cores distintas utilizadas

    # Dicionário estruturado com as principais métricas e resultados
    results = {
        "instance": os.path.basename(graph_path),
        "n": n,
        "m": m,
        "warm_start": use_warm_start,
        "heuristic_time": round(heuristic_time, 4),
        "status": model.Status,
        "lower_bound": lower_bound,
        "upper_bound": int(round(model.ObjVal)) if model.SolCount > 0 else None,
        "colors_found": colors_found,
        "runtime": round(solve_time, 3),
        "node_count": len(columns),  # Total de colunas geradas no processo
        "mip_gap": round(model.MIPGap * 100, 2) if model.SolCount > 0 else None
    }

    return results


# ===================== BLOCO DE TESTES =====================

# samples = os.path.join("instances", "myciel3.col")
# print(f"Executando Geração de Colunas COM Warm-Start para: {samples}")
# res = solve_column_generation(samples, use_warm_start=True)

# print("\n" + "=" * 45)
# print("RESULTADO EXPERIMENTAL (COLUMN GENERATION)")
# print("=" * 45)
# for key, value in res.items():
#     print(f"  {key:<15}: {value}")
# print("=" * 45)

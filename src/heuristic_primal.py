import os             
import time            
import networkx as nx  
from graph_loader import load_dimacs_graph, load_dimacs_weights

def dsatur_weighted_mscp(G: nx.Graph, node_weights: dict = None):
    """
    Heurística gulosa adaptada do DSATUR para o Weighted MSCP (com pesos de prioridade).
    Objetivo: Minimizar a soma ponderada sum(w_v * c(v)).
    Critério de escolha gulosa:
      1. Maior peso de prioridade (w_v).
      2. Maior grau de saturação (número de cores distintas já atribuídas aos vértices vizinhos).
      3. Maior grau não colorido (número de arestas ligadas ao vértice).
    Critério de coloração:
      Menor cor disponível para antecipar vértices prioritários nas primeiras cores.
    """

    t0 = time.time()           # Registra o tempo inicial para calcular a duração da execução da heurística
    n = G.number_of_nodes()    # Obtém o número total de vértices do grafo
    
    # Se os pesos não forem fornecidos, assume peso padrão w_v = 1.0 para todos os vértices
    if node_weights is None:
        node_weights = {v: 1.0 for v in G.nodes()}
    
    color_assignment = {}        # Inicializa um dicionário vazio para guardar a cor atribuída a cada vértice {vértice: cor}
    neighbor_colors = {v: set() for v in G.nodes()}  # Cria um dicionário que mapeia cada vértice a um conjunto de cores já usadas pelos seus vizinhos
    degrees = dict(G.degree())   # Cria um dicionário com o grau original de cada vértice para usar como critério de desempate

    while len(color_assignment) < n:  # Continua o loop enquanto houver vértices sem cor
        uncolored = [v for v in G.nodes() if v not in color_assignment]  # Lista todos os vértices ainda não coloridos
        
        # Prioriza vértices com maior peso (w_v) e maior satuação, desempatando pelo maior grau.
        best_vertex = max(
            uncolored,
            key=lambda v: (node_weights[v], len(neighbor_colors[v]), degrees[v])
        )
        
        c = 1                                       # Começa a testar a partir da menor cor inteira positiva (1)
        while c in neighbor_colors[best_vertex]:    # Enquanto a cor 'c' estiver sendo usada por um vizinho, incrementa para testar a próxima cor
            c += 1                  
            
        color_assignment[best_vertex] = c           # Atribui a cor 'c' ao vértice selecionado
        
        for neighbor in G.neighbors(best_vertex):   # Itera sobre os vizinhos do vértice colorido
            if neighbor not in color_assignment:    # Se o vizinho não estiver colorido, adiciona a cor ao conjunto de restrições do vizinho
                neighbor_colors[neighbor].add(c)    
                
    elapsed = time.time() - t0      # Calcula o tempo total decorrido
    
    # Cálculo da soma ponderada das cores: sum(w_v * c(v))
    weighted_sum_colors = sum(node_weights[v] * color_assignment[v] for v in G.nodes())
    max_color_used = max(color_assignment.values()) if color_assignment else 0  # Máximo de cores distintas usadas
    
    # Verifica se os vértices adjacentes possuem cores distitas
    is_valid = all(color_assignment[u] != color_assignment[v] for u, v in G.edges())

    # Retorna um dicionário com os resultados da heurística
    results = {
        "valid": is_valid,
        "weighted_sum": weighted_sum_colors,
        "max_color": max_color_used,
        "time": round(elapsed, 4),
        "assignment": color_assignment
    }

    return results


# ===================== BLOCO DE TESTES =====================

# samples = ["myciel3.col", "myciel4.col", "myciel5.col"]

# print("=" * 75)
# print("VALIDAÇÃO DA HEURÍSTICA COM PESOS DE PRIORIDADE (WMSCP)")
# print("=" * 75)
# print(f"{'Instância':<15} | {'Viável?':<8} | {'Soma Ponderada':<15} | {'Cores':<6} | {'Tempo (s)':<10}")
# print("-" * 75)

# for filename in samples:
#     sample = os.path.join("instances", filename)

#     G, n, m, d, k = load_dimacs_graph(sample)
#     weights = load_dimacs_weights(sample, n)

#     res = dsatur_weighted_mscp(G, node_weights=weights)
#     print(f"{filename:<15} | {str(res['valid']):<8} | {res['weighted_sum']:<15.2f} | {res['max_color']:<6} | {res['time']:<10.4f}")
#     # print(f"{res['assignment']}")

# print("-" * 75, "\n")
import os              
import networkx as nx 

def load_dimacs_graph(filepath: str): 
    """
    Lê uma instância no formato padrão DIMACS (.col) e retorna:
    - G: grafo 
    - n: número de vértices
    - m: número de arestas
    - density: densidade do grafo
    - k_bound: limitante superior no número de cores Delta(G) + 1
    """

    G = nx.Graph()  # Inicializa um grafo não direcionado vazio

    with open(filepath, 'r') as f:                  # Abre o arquivo
        for line in f:              
            tokens = line.strip().split()           # Remove espaços em branco nas pontas e divide a linha
            if not tokens or tokens[0] == 'c':      # Ignora a linha se estiver vazia ou se começar com 'c' (comentário)
                continue                           
            elif tokens[0] == 'p':                
                n_nodes = int(tokens[2])            # Extrai o número total de vértices
                G.add_nodes_from(range(n_nodes))    # Adiciona todos os vértices ao grafo
            elif tokens[0] == 'e':                  
                u = int(tokens[1]) - 1              # Converte os vértices para inteiro, subtraindo 1 para ajustar para o índice 0-based
                v = int(tokens[2]) - 1              
                G.add_edge(u, v)                    # Adiciona a aresta ao grafo

    n = G.number_of_nodes()       # Obtém o número total de vértices
    m = G.number_of_edges()       # Obtém o número total de arestas
    density = (2.0 * m) / (n * (n - 1)) if n > 1 else 0   # Calcula a densidade do grafo evitando divisão por zero se n for menor ou igual a 1
    
    degrees = dict(G.degree()).values()  # Cria um dicionário com os graus de cada vértice
    max_degree = max(degrees) if degrees else 0  # Determina o grau máximo (Delta) do grafo ou 0 caso a lista de graus esteja vazia
    k_bound = max_degree + 1      # Calcula o limitante superior de cores teórico k = Delta(G) + 1

    return G, n, m, density, k_bound  # Retorna os dados do grafo


def load_dimacs_weights(filepath: str, n_nodes: int):
    """
    Lê um arquivo de pesos (.col.w) ou gera pesos (1.0) por padrão.
    """
    node_weights = {}                  # Inicializa um dicionário vazio para guardar os pesos de cada vértice {vértice: peso}
    weight_filepath = filepath + ".w"  # Constrói o caminho completo do arquivo de pesos adicionando '.w' ao final do caminho do grafo
    
    if os.path.exists(weight_filepath):  # Verifica se o arquivo de pesos existe 
        with open(weight_filepath, 'r', encoding='utf-8') as wf:  # Abre o arquivo
            for idx, line in enumerate(wf):                      
                line = line.strip()                               # Remove espaços em branco e quebras de linha nas extremidades
                if line and idx < n_nodes:                      
                    node_weights[idx] = float(line)               # Atribui o peso ao vértice correspondente
        # print(f"Pesos carregados de: {os.path.basename(weight_filepath)}")  # Imprime os pesos
    else:
        node_weights = {v: 1.0 for v in range(n_nodes)}     # Caso não exista arquivo .w, assume peso 1.0 para todos
        
    return node_weights  # Retorna o dicionário final de pesos


# ===================== BLOCO DE TESTES =====================

# samples = ["myciel3.col", "myciel4.col"]  

# for filename in samples:
#     sample = os.path.join("instances", filename) 

# G, n, m, d, k = load_dimacs_graph(sample)  
# weights = load_dimacs_weights(sample, n)   

# print("--- Parser DIMACS Validado ---")     
# print("=" * 75)                              
# print(f"Instância  : {sample}")             
# print(f"Vértices   : {n}")                
# print(f"Arestas    : {m}")               
# print(f"Densidade  : {d:.4f}")          
# print(f"Limite k   : {k}")                
# print(f"Pesos (amostra): {list(weights.items())[:8]}") 
# print("=" * 75, "\n")                           

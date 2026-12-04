import os
import pandas as pd
from graph_loader import load_dimacs_graph
from model_mipc import solve_mip_compact
from model_mipr import solve_mip_representatives
from model_mipe import solve_column_generation 

# Instâncias de teste
samples = [
    "myciel3.col",
    "myciel4.col",
    "queen5_5.col",
    "queen6_6.col",
    "2-Insertions_3.col",
    "huck.col"
]

comparisons = []

print("=" * 70)
print("COMPARAÇÃO GERAL: MIP_C vs MIP_R vs MIP_E (COM E SEM HEURÍSTICA)")
print("=" * 70)

# Itera sobre cada instância de teste
for filename in samples:
    sample = os.path.join("instances", filename)
    if not os.path.exists(sample):
        print(f"Instância {filename} não encontrada no diretório instances/.")
        continue

    print(f"\nTestando instância: {filename}")

    # Carrega as propriedades do grafo
    graph, n, m, density, k_bound = load_dimacs_graph(sample)

    # ============================ #
    # 1. MODELO COMPACTO (MIP_C)
    # ============================ #
    for warm in [False, True]:
        mode_name = "Warm-Start" if warm else "Cold-Start"
        res = solve_mip_compact(sample, use_warm_start=warm)
        row = res.copy()
        row["formulation"] = "MIP_C"
        row["mode"] = mode_name
        row["density"] = round(density, 4)
        comparisons.append(row)

    # ========================================== #
    # 2. FORMULAÇÃO POR REPRESENTANTES (MIP_R)
    # ========================================== #
    for warm in [False, True]:
        mode_name = "Warm-Start" if warm else "Cold-Start"
        res = solve_mip_representatives(sample, use_warm_start=warm)
        row = res.copy()
        row["formulation"] = "MIP_R"
        row["mode"] = mode_name
        row["density"] = round(density, 4)
        comparisons.append(row)

    # =============================== #
    # 3. GERAÇÃO DE COLUNAS (MIP_E)
    # =============================== #
    for warm in [False, True]:
        mode_name = "Warm-Start" if warm else "Cold-Start"
        res = solve_column_generation(sample, use_warm_start=warm)
        row = res.copy()
        row["formulation"] = "MIP_E"
        row["mode"] = mode_name
        row["density"] = round(density, 4)
        comparisons.append(row)

# Consolida em DataFrame e exporta para CSV
df_comp = pd.DataFrame(comparisons)
os.makedirs("results", exist_ok=True)
csv_path = os.path.join("results", "formulations_comparison.csv")

# Organiza a ordem das colunas para facilitar a visualização analítica
cols_order = [
    "instance", "n", "m", "density", "formulation", "mode", "heuristic_time", 
    "lower_bound", "upper_bound", "colors_found", "runtime", "node_count", "mip_gap", "status"
]

# Garante que apenas as colunas existentes sejam reordenadas
cols_order = [c for c in cols_order if c in df_comp.columns]
df_comp = df_comp[cols_order]
df_comp.to_csv(csv_path, index=False)

# Tabela formatada
print("\n" + "=" * 155)
print("TABELA CONSOLIDADA DE DESEMPENHO: MIP_C vs MIP_R vs MIP_E")
print("=" * 155)
print(df_comp.to_string(index=False))
print(f"\nRelatório comparativo salvo em: {csv_path}")
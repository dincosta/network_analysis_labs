import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# =========================
# Task 1: Load the data
# =========================
edges = pd.read_csv("data/caeivne_edges.csv", low_memory=False)
vertices = pd.read_csv("data/caeivne_vertex.csv")

print("Edges shape:", edges.shape)
print("Vertices shape:", vertices.shape)
print(edges.head())
print(vertices.head())

#
# Os ficheiros correspondentes à lista de arestas e aos atributos dos vértices foram carregados com sucesso
# para Python. O conjunto de dados das arestas possui 295 231 linhas e 6 colunas, enquanto o conjunto de
# dados dos vértices possui 336 linhas e 32 colunas.
#
# A tabela de arestas contém as relações transacionais entre setores de atividade, incluindo o setor de
# origem (from), o setor de destino (to), o valor das vendas (sales), a fração das vendas mensais
# (month_sales_frac) e os identificadores temporais (cal_year_id e cal_month_id). Já a tabela de vértices
# contém atributos associados a cada setor CAE, como o respetivo código (name), a secção
# económica (section), o valor médio (avg_value) e outros indicadores relevantes para etapas posteriores
# da análise e visualização da rede.
#
# A pré-visualização dos dados confirma que ambos os ficheiros foram importados corretamente e estão
# prontos para as fases seguintes de limpeza, verificação de consistência e construção do grafo.
# Uma observação inicial importante é que a coluna from surge como variável numérica com notação decimal
# (por exemplo, 46.0), enquanto os identificadores da tabela de vértices (name) estão armazenados como
# texto, como "01" ou "02". Isto indica que será necessário uniformizar os identificadores dos setores
# antes da construção da rede.
#

# =========================
# Task 2: Explore the edge dataset
# Look at: from, to, cal_month_id, sales, month_sales_frac
# What does each row represent?
# =========================
print("\nRelevant edge columns:")
print(edges[["from", "to", "cal_month_id", "sales", "month_sales_frac"]].head(10))

print("\nColumn info:")
print(edges[["from", "to", "cal_month_id", "sales", "month_sales_frac"]].info())

# Interpretation:
# Each row represents the total sales from one CAE sector ("from")
# to another CAE sector ("to") in a specific month ("cal_month_id"),
# with "sales" giving the sales value and "month_sales_frac"
# giving the fraction of that month's total outgoing sales from the "from" CAE
# that went to the "to" CAE.

#
# Cada linha do dataset de arestas representa uma relação comercial agregada entre dois setores
# de atividade económica num determinado mês. A coluna from identifica o setor vendedor de origem,
# a coluna to identifica o setor comprador de destino, e cal_month_id indica o mês da transação
# no formato AAAAMM. A coluna sales contém o valor total das vendas do setor de origem para o setor
# de destino nesse mês, enquanto month_sales_frac representa a proporção dessas vendas no total
# das vendas mensais do setor de origem.

# No exemplo mostrado, o setor 46 vende ao setor 47 em vários meses, e em maio de 2018 (201805)
# essas vendas totalizaram cerca de 1.261 mil milhões, correspondendo a aproximadamente 27,5%
# do total vendido nesse mês pelo setor 46.

# Também vale a pena referir uma observação técnica sobre os dados: a coluna from está em float64,
# o que sugere que existem valores em falta e que os códigos foram lidos como números decimais
# (46.0 em vez de "46"), enquanto to já está como texto. Isso indica que, nas próximas tarefas,
# será conveniente uniformizar ambos os identificadores para string.
#

# =========================
# Task 3: Check data consistency
# 1) Does month_sales_frac sum to 1 for each from CAE in each month?
# 2) Which years have complete monthly coverage (12 months)?
# =========================

# Optional cleaning for consistency in node IDs
edges["from"] = edges["from"].astype("string")
edges["to"] = edges["to"].astype("string")

frac_check = (
    edges
    .dropna(subset=["from", "cal_month_id", "month_sales_frac"])
    .groupby(["from", "cal_month_id"], as_index=False)["month_sales_frac"]
    .sum()
    .rename(columns={"month_sales_frac": "frac_sum"})
)

# Allow tiny floating-point tolerance
frac_check["is_close_to_1"] = frac_check["frac_sum"].round(8).eq(1.0)

print("\nTask 3.1 - month_sales_frac sums by (from, month):")
print(frac_check.head(20))

print("\nRows where sum is not 1:")
print(frac_check[~frac_check["is_close_to_1"]].head(20))

# Extract year from cal_month_id (expected format YYYYMM)
edges["year"] = edges["cal_month_id"].astype(str).str[:4]
edges["month"] = edges["cal_month_id"].astype(str).str[4:6]

monthly_coverage = (
    edges[["year", "month"]]
    .drop_duplicates()
    .groupby("year")
    .size()
    .reset_index(name="n_months")
    .sort_values("year")
)

complete_years = monthly_coverage[monthly_coverage["n_months"] == 12]

print("\nTask 3.2 - Monthly coverage by year:")
print(monthly_coverage)

print("\nYears with complete 12-month coverage:")
print(complete_years)

#
# Os resultados mostram que month_sales_frac é consistente com a interpretação do dataset:
# para cada setor de origem (from) em cada mês (cal_month_id), a soma das frações é igual a 1.
# Isto confirma que a variável representa corretamente a distribuição percentual das vendas mensais
# de cada CAE pelos seus destinos. Não foram encontrados casos em que essa soma fosse diferente de 1.
#
# Quanto à cobertura temporal dos dados, verifica-se que 2018 e 2019 têm cobertura mensal completa,
# com 12 meses cada. Já 2020 apresenta apenas 3 meses, pelo que não corresponde a um ano completo
# no dataset.
#

# =========================
# Task 4: Check and fix missing data
# 1) Missing values in from or to?
# 2) How much sales volume goes to/from undetermined CAEs each year?
# 3) Replace missing from/to with 'UNKW'
# 4) Replace missing name/section in vertices with 'UNKW'
# =========================

print("\nTask 4.1 - Missing values:")
print("Missing 'from':", edges["from"].isna().sum())
print("Missing 'to':", edges["to"].isna().sum())

# Sales involving undetermined CAEs BEFORE filling missings:
# treat missing as undetermined
edges_tmp = edges.copy()
edges_tmp["from_filled"] = edges_tmp["from"].fillna("UNKW")
edges_tmp["to_filled"] = edges_tmp["to"].fillna("UNKW")

sales_undetermined = (
    edges_tmp[
        (edges_tmp["from_filled"] == "UNKW") |
        (edges_tmp["to_filled"] == "UNKW")
    ]
    .groupby("year", as_index=False)["sales"]
    .sum()
    .rename(columns={"sales": "sales_with_undetermined_cae"})
)

print("\nTask 4.2 - Sales volume involving undetermined CAEs by year:")
print(sales_undetermined)

# Fix missing values
edges["from"] = edges["from"].fillna("UNKW")
edges["to"] = edges["to"].fillna("UNKW")

vertices["name"] = vertices["name"].fillna("UNKW")
vertices["section"] = vertices["section"].fillna("UNKW")

print("\nTask 4.3 - After filling missing values:")
print("Missing 'from':", edges["from"].isna().sum())
print("Missing 'to':", edges["to"].isna().sum())
print("Missing vertex 'name':", vertices["name"].isna().sum())
print("Missing vertex 'section':", vertices["section"].isna().sum())

#
# A verificação dos dados revelou a existência de valores em falta nas colunas que identificam
# os setores da rede: existem 3197 valores omissos em from e 2582 em to. Isto mostra que parte
# das transações está associada a CAEs não determinados, o que pode afetar a construção e interpretação
# da rede se esses casos não forem tratados.
#
# Ao medir o volume de vendas associado a CAEs indeterminados, observa-se que o valor é significativo
# em todos os anos do conjunto de dados: em 2018, as vendas de ou para setores não determinados totalizam
# aproximadamente 2.79 × 10¹⁰; em 2019, cerca de 2.41 × 10¹⁰; e em 2020, cerca de 4.91 × 10⁹.
# Isto confirma que os valores em falta não são residuais e devem ser tratados explicitamente.
#
# Para corrigir o problema, os valores omissos em from e to foram substituídos por "UNKW", representando
# setores desconhecidos. O mesmo procedimento foi aplicado à tabela de vértices, substituindo valores
# em falta nas colunas name e section por "UNKW". Depois desta limpeza, deixaram de existir valores
# omissos nestas variáveis, ficando os dados consistentes para as etapas seguintes de análise e
# construção do grafo.
#

# =========================
# Task 5: Create a subset
# January 2018 and month_sales_frac >= 0.1
# =========================
subset = edges[
    (edges["cal_month_id"] == 201801) &
    (edges["month_sales_frac"] >= 0.1)
].copy()

print("\nTask 5 - Subset shape:", subset.shape)
print(subset.head())

#
# Foi criado um subconjunto dos dados contendo apenas as transações referentes a janeiro de 2018
# (cal_month_id == 201801) e em que a fração das vendas mensais é de pelo menos 10%
# (month_sales_frac >= 0.1). Após esta filtragem, o subconjunto resultante contém 167 observações e
# 8 colunas.
#
# Este subconjunto representa, portanto, apenas as ligações comerciais mais relevantes em janeiro de 2018,
# isto é, aquelas em que o setor de destino absorve pelo menos 10% das vendas mensais do setor de origem.
# A filtragem reduz o ruído da rede e torna a análise mais focada nas relações económicas mais
# significativas.
#
# Nos exemplos apresentados, observa-se que alguns setores têm como destino outros CAEs específicos,
# como o setor 46.0 a vender para 47, enquanto outros fluxos envolvem o destino UNKW, o que indica vendas
# associadas a setores não determinados mesmo após o processo de limpeza dos dados.
#

# =========================
# Task 6: Create a directed graph
# =========================

subset = subset.copy()

subset["from"] = (
    subset["from"]
    .fillna("UNKW")
    .astype(str)
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
)

subset["to"] = (
    subset["to"]
    .fillna("UNKW")
    .astype(str)
    .str.strip()
    .str.replace(r"\.0$", "", regex=True)
)

G = nx.from_pandas_edgelist(
    subset,
    source="from",
    target="to",
    edge_attr=["sales", "month_sales_frac", "cal_month_id"],
    create_using=nx.DiGraph()
)

print("\nTask 6 - Directed graph created")
print("Number of nodes:", G.number_of_nodes())
print("Number of edges:", G.number_of_edges())

#
# A partir do subconjunto filtrado na tarefa anterior, foi construído um grafo dirigido (DiGraph)
# em que cada nó representa um setor de atividade económica e cada aresta representa um fluxo de vendas
# de um setor de origem para um setor de destino. Como se trata de uma rede dirigida, a direção da aresta
# preserva o sentido da transação, isto é, de quem vende para quem compra.
#
# O grafo resultante possui 121 nós e 167 arestas. Isto significa que, no subconjunto de janeiro de 2018
# com ligações que representam pelo menos 10% das vendas mensais de cada setor de origem, foram
# identificados 121 setores envolvidos e 167 relações comerciais relevantes entre eles.
#

# =========================
# Task 7: Plot the network
# vertex size = 5, remove labels, arrow size = 0.5, curved edges
# =========================
plt.figure(figsize=(12, 9))
pos = nx.spring_layout(G, seed=42)

nx.draw_networkx_nodes(G, pos, node_size=5)
nx.draw_networkx_edges(
    G,
    pos,
    arrows=True,
    arrowsize=5,          # matplotlib/networkx scale; visually corresponds to a small arrow
    connectionstyle="arc3,rad=0.15"
)

plt.title("Directed Trade Network - January 2018")
plt.axis("off")
plt.show()

# =========================
# Task 8: Degree and strength
# in-degree, out-degree, total degree
# weighted degree using sales
# =========================

# Degrees
in_deg = dict(G.in_degree())
out_deg = dict(G.out_degree())
total_deg = dict(G.degree())

degree_df = pd.DataFrame({
    "CAE": list(G.nodes()),
    "in_degree": [in_deg[n] for n in G.nodes()],
    "out_degree": [out_deg[n] for n in G.nodes()],
    "total_degree": [total_deg[n] for n in G.nodes()]
})

print("\nTask 8 - Degree measures:")
print(degree_df.sort_values("total_degree", ascending=False).head(10))

top_seller_degree = degree_df.sort_values("out_degree", ascending=False).iloc[0]
top_buyer_degree = degree_df.sort_values("in_degree", ascending=False).iloc[0]

print("\nCAE with highest out-degree (sells to most CAEs):")
print(top_seller_degree)

print("\nCAE with highest in-degree (buys from most CAEs):")
print(top_buyer_degree)

# Strength = weighted degree using sales
out_strength = dict(G.out_degree(weight="sales"))
in_strength = dict(G.in_degree(weight="sales"))
total_strength = dict(G.degree(weight="sales"))

strength_df = pd.DataFrame({
    "CAE": list(G.nodes()),
    "in_strength": [in_strength[n] for n in G.nodes()],
    "out_strength": [out_strength[n] for n in G.nodes()],
    "total_strength": [total_strength[n] for n in G.nodes()]
})

print("\nTask 8 - Strength measures (weighted by sales):")
print(strength_df.sort_values("total_strength", ascending=False).head(10))

print("\nTop by out-strength:")
print(strength_df.sort_values("out_strength", ascending=False).head(10))

print("\nTop by in-strength:")
print(strength_df.sort_values("in_strength", ascending=False).head(10))

# If you want to compare rankings directly:
comparison = degree_df.merge(strength_df, on="CAE")
print("\nDegree vs strength comparison:")
print(comparison.head(10))

#
# Na análise do degree, verifica-se que o setor 46 é o que recebe ligações de um maior número de
# setores distintos, apresentando o maior in-degree (27). Isto significa que, dentro deste subconjunto
# da rede, é o setor que compra a mais setores diferentes. O setor 47 surge logo a seguir, com
# in-degree = 20, confirmando também uma posição central como destino de fluxos comerciais. Em sentido
# inverso, o maior out-degree corresponde ao setor 59, o que indica que é o setor que vende ao maior
# número de setores distintos.
#
# Quando se passa do número de ligações para o volume de transações, através da strength ponderada por
# sales, a hierarquia mantém alguns dos setores mais centrais, mas revela com maior clareza o seu peso
# económico. O setor 46 apresenta o maior valor de total strength (3.88 × 10^9), seguido do setor 47
# (3.35 × 10^9) e do setor 35 (2.10 × 10^9). Isto mostra que estes setores não apenas estão ligados a
# muitos outros, mas também concentram volumes muito elevados de vendas e compras.
#
# A análise do out-strength mostra que os maiores vendedores em valor monetário são os setores 46, 47,
# 35 e 45, enquanto no in-strength se destacam novamente 46, 47, UNKW e PT. O caso de UNKW é
# particularmente relevante, pois embora não tenha o maior número de ligações, apresenta um valor de
# entrada muito elevado, o que indica que uma parte importante do volume comercial está associada a
# setores não determinados.
#
# Em termos interpretativos, a comparação entre degree e strength mostra que o número de relações
# comerciais e o volume económico dessas relações não são exatamente a mesma coisa. Um setor pode estar
# ligado a muitos outros, mas movimentar menos valor, enquanto outro pode ter menos ligações e ainda assim
# concentrar fluxos monetários muito elevados. Neste subconjunto da rede, os setores 46 e 47 destacam-se
# em ambas as dimensões, assumindo uma posição claramente dominante.
#

# =========================
# Task 9: Betweenness centrality
# Use inverse of sales as weight (higher sales = shorter path)
# =========================

G_bw = G.copy()

for u, v, data in G_bw.edges(data=True):
    sales_value = data.get("sales", 0)

    # avoid division by zero
    if pd.notna(sales_value) and sales_value > 0:
        data["inv_sales"] = 1 / sales_value
    else:
        data["inv_sales"] = float("inf")

betweenness = nx.betweenness_centrality(G_bw, weight="inv_sales", normalized=True)

betweenness_df = pd.DataFrame({
    "CAE": list(betweenness.keys()),
    "betweenness": list(betweenness.values())
}).sort_values("betweenness", ascending=False)

print("\nTask 9 - Betweenness centrality:")
print(betweenness_df.head(10))

print("\nMost important intermediary CAE:")
print(betweenness_df.iloc[0])

#
# A betweenness centrality foi calculada usando o inverso de sales como peso das arestas, de modo que
# fluxos comerciais de maior valor correspondem a caminhos mais curtos na rede. Esta abordagem permite
# identificar os setores que funcionam como intermediários mais importantes entre outros nós do sistema
# económico.
#
# Os resultados mostram que o setor 47 apresenta o maior valor de betweenness centrality (0.011625),
# sendo, portanto, o intermediário mais importante nesta rede de comércio para janeiro de 2018.
# Isto significa que o setor 47 surge com maior frequência nos caminhos mais curtos entre pares de setores,
# desempenhando um papel relevante na ligação entre diferentes partes da rede.
#
# Logo a seguir surgem os setores 46 (0.010580) e UNKW (0.006400), que também revelam uma capacidade
# significativa de intermediação. Outros setores como 61, 60, 64 e 52 apresentam valores positivos,
# mas bastante inferiores, indicando uma função de mediação mais limitada.
#
# Em termos interpretativos, este resultado sugere que o setor 47 não é apenas um dos principais destinos
# e origens de fluxos comerciais, mas também um nó estratégico na estrutura da rede, ajudando a ligar
# setores que de outro modo estariam menos diretamente conectados. Assim, o setor 47 destaca-se
# simultaneamente pela sua conectividade, pelo volume económico associado e pela sua posição estrutural
# como ponte entre diferentes setores.
#

# =========================
# Task 10: Add vertex attributes and visualize by sector
# Use vertices data to attach section and avg_value
# =========================

# Keep only unique vertices by CAE name
vertices_clean = vertices.drop_duplicates(subset=["name"]).copy()

# Build mapping tables
section_map = vertices_clean.set_index("name")["section"].to_dict()

# avg_value may not exist in all datasets; check before using
if "avg_value" in vertices_clean.columns:
    avg_value_map = vertices_clean.set_index("name")["avg_value"].to_dict()
else:
    avg_value_map = {}
    print("\nWarning: 'avg_value' column not found in vertices table.")

# Rebuild graph and attach attributes
G2 = nx.from_pandas_edgelist(
    subset,
    source="from",
    target="to",
    edge_attr=True,
    create_using=nx.DiGraph()
)

for node in G2.nodes():
    G2.nodes[node]["section"] = section_map.get(node, "UNKW")
    G2.nodes[node]["avg_value"] = avg_value_map.get(node, None)

# Color nodes by section
sections = sorted({G2.nodes[n].get("section", "UNKW") for n in G2.nodes()})
section_to_int = {sec: i for i, sec in enumerate(sections)}

node_colors = [section_to_int[G2.nodes[n].get("section", "UNKW")] for n in G2.nodes()]

plt.figure(figsize=(14, 10))
pos = nx.spring_layout(G2, seed=42)

nx.draw_networkx_nodes(
    G2,
    pos,
    node_color=node_colors,
    node_size=80
)

nx.draw_networkx_edges(
    G2,
    pos,
    arrows=True,
    arrowsize=5,
    connectionstyle="arc3,rad=0.15",
    alpha=0.5
)

plt.title("Trade Network by Economic Section - January 2018")
plt.axis("off")

# legend
cmap = plt.get_cmap("tab20", len(sections))
legend_handles = [
    Patch(color=cmap(section_to_int[s]), label=s)
    for s in sections
]
plt.legend(
    handles=legend_handles,
    title="Section",
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

plt.tight_layout()
plt.show()
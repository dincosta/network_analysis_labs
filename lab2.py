import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

# Exercise 1

# 1. Load the data
nodes = pd.read_csv("data/caeivne_vertex.csv")
edges = pd.read_csv("data/caeivne_edges.csv", low_memory=False)

# 2. Keep only domestic CAE sectors (exclude EXP, CONS)
cae_sectors = (
    nodes.loc[
        (~nodes["section"].isin(["EXP", "CONS"])) & (nodes["name"].notna()),
        "name"
    ]
    .astype(str)
    .str.strip()
)

cae_set = set(cae_sectors)

# 3. Aggregate edges to unique from-to pairs
#    Compute total sales and average month_sales_frac
edges_agg = (
    edges.assign(
        from_=edges["from"].apply(
            lambda x: str(int(x)) if pd.notna(x) else None
        ),
        to=edges["to"].astype(str).str.strip()
    )
    .loc[
        lambda df: (
            df["from_"].isin(cae_set) &
            df["to"].isin(cae_set) &
            (df["from_"] != df["to"])
        )
    ]
    .groupby(["from_", "to"], as_index=False)
    .agg(
        weight=("sales", "sum"),
        avg_frac=("month_sales_frac", "mean")
    )
)

# 4. Sparsify: keep only edges where avg_frac >= 0.05
edges_agg = edges_agg.loc[edges_agg["avg_frac"] >= 0.05].copy()

# 5. Build the graph
# As the data is already aggregated, each row becomes one undirected edge
G = nx.from_pandas_edgelist(
    edges_agg,
    source="from_",
    target="to",
    edge_attr=["weight", "avg_frac"],
    create_using=nx.Graph()
)

# Results
density = nx.density(G)
avg_degree = sum(dict(G.degree()).values()) / G.number_of_nodes()

print(
    "Nodes:", G.number_of_nodes(),
    " Edges:", G.number_of_edges(),
    " Density:", round(density, 3),
    " Avg degree:", round(avg_degree, 1)
)

# Optional: inspect aggregated edge list
print(edges_agg.head())

# Optional: quick plot
plt.figure(figsize=(10, 8))
pos = nx.spring_layout(G, seed=42)
nx.draw_networkx_nodes(G, pos, node_size=50)
nx.draw_networkx_edges(G, pos, width=0.8)
plt.title("Domestic CAE Trade Network")
plt.axis("off")
plt.show()
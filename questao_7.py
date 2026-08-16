import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# ============================================================
# 1. CARREGAMENTO DOS DADOS
# ============================================================

products = pd.read_csv("products.csv")
product_variants = pd.read_csv("product_variants.csv")
orders = pd.read_csv("orders.csv")
order_items = pd.read_csv("order_items.csv")


# ============================================================
# 2. CRIAÇÃO DO DATASET DE INTERAÇÕES
# ============================================================

# order_items -> orders
interacoes = order_items.merge(
    orders[["id", "customer_id"]],
    left_on="order_id",
    right_on="id",
    how="inner"
)

# interações -> product_variants
interacoes = interacoes.merge(
    product_variants[["id", "product_id"]],
    left_on="product_variant_id",
    right_on="id",
    how="inner",
    suffixes=("_order", "_variant")
)


# ============================================================
# 3. MATRIZ USUÁRIO × PRODUTO
# ============================================================

# Como a quantidade deve ser ignorada,
# cada combinação cliente-produto recebe valor 1.
interacoes["comprou"] = 1

# Remove repetições do mesmo cliente comprando
# o mesmo produto várias vezes.
interacoes_unicas = interacoes[
    ["customer_id", "product_id", "comprou"]
].drop_duplicates(
    subset=["customer_id", "product_id"]
)

# Matriz:
# linhas = clientes
# colunas = produtos
# valores = 1 comprou / 0 não comprou
matriz_usuario_produto = (
    interacoes_unicas
    .pivot(
        index="customer_id",
        columns="product_id",
        values="comprou"
    )
    .fillna(0)
)

print("Dimensão da matriz:")
print(matriz_usuario_produto.shape)

print("\nExemplo da matriz:")
print(matriz_usuario_produto.head())


# ============================================================
# 4. SIMILARIDADE DE COSSENO PRODUTO × PRODUTO
# ============================================================

# Transpõe a matriz porque queremos comparar produtos,
# e não clientes.
matriz_produto_usuario = matriz_usuario_produto.T

similaridades = cosine_similarity(
    matriz_produto_usuario
)

# DataFrame com IDs dos produtos nas linhas e colunas
matriz_similaridade = pd.DataFrame(
    similaridades,
    index=matriz_produto_usuario.index,
    columns=matriz_produto_usuario.index
)


# ============================================================
# 5. LOCALIZAR O PRODUTO DE REFERÊNCIA
# ============================================================

produto_referencia = "Motor de Popa 1949"

produto = products[
    products["name"] == produto_referencia
]

if produto.empty:
    raise ValueError(
        f"Produto '{produto_referencia}' não encontrado."
    )

produto_id = produto.iloc[0]["id"]

print("\nProduto de referência:")
print(
    f"ID: {produto_id} - "
    f"{produto_referencia}"
)


# ============================================================
# 6. RANKING DOS PRODUTOS MAIS SIMILARES
# ============================================================

ranking = (
    matriz_similaridade[produto_id]
    .drop(index=produto_id)
    .sort_values(ascending=False)
    .head(5)
    .reset_index()
)

ranking.columns = [
    "product_id",
    "similaridade"
]

# Adiciona o nome dos produtos
ranking = ranking.merge(
    products[["id", "name"]],
    left_on="product_id",
    right_on="id",
    how="left"
)

ranking = ranking[
    [
        "product_id",
        "name",
        "similaridade"
    ]
]

print("\nTOP 5 PRODUTOS MAIS SIMILARES:")
print(ranking)


# ============================================================
# 7. PRODUTO COM MAIOR SIMILARIDADE
# ============================================================

mais_similar = ranking.iloc[0]

print("\nProduto com maior similaridade:")
print(mais_similar["name"])

print(
    "Similaridade:",
    round(
        mais_similar["similaridade"],
        4
    )
)
import pandas as pd
from sklearn.metrics import mean_absolute_error

# ============================================================
# 1. CARREGAMENTO DOS ARQUIVOS
# ============================================================

products = pd.read_csv("products.csv")
product_variants = pd.read_csv("product_variants.csv")
orders = pd.read_csv("orders.csv")
order_items = pd.read_csv("order_items.csv")


# ============================================================
# 2. DEFINIÇÃO DO PRODUTO ANALISADO
# ============================================================

produto_nome = "Bússola de Bordo 702"

produtos_alvo = products[
    products["name"] == produto_nome
].copy()

print("Produtos encontrados:")
print(produtos_alvo[["id", "name"]])


# ============================================================
# 3. CONSTRUÇÃO DO DATASET UNIFICADO
# ============================================================

dataset = (
    order_items
    .merge(
        product_variants[["id", "product_id"]],
        left_on="product_variant_id",
        right_on="id",
        suffixes=("_item", "_variant")
    )
    .merge(
        products[["id", "name"]],
        left_on="product_id",
        right_on="id",
        suffixes=("", "_product")
    )
    .merge(
        orders[["id", "created_at"]],
        left_on="order_id",
        right_on="id",
        suffixes=("", "_order")
    )
)


# ============================================================
# 4. FILTRO DO PRODUTO
# ============================================================

dataset_produto = dataset[
    dataset["name"] == produto_nome
].copy()


# ============================================================
# 5. CONVERSÃO DA DATA
# ============================================================

dataset_produto["created_at"] = pd.to_datetime(
    dataset_produto["created_at"]
)

dataset_produto["mes"] = (
    dataset_produto["created_at"]
    .dt.to_period("M")
    .dt.to_timestamp()
)


# ============================================================
# 6. AGREGAÇÃO DAS VENDAS EM BASE MENSAL
# ============================================================

vendas_mensais = (
    dataset_produto
    .groupby("mes")["quantity"]
    .sum()
    .sort_index()
)


# ============================================================
# 7. CALENDÁRIO MENSAL COMPLETO
# ============================================================

periodo_completo = pd.date_range(
    start=vendas_mensais.index.min(),
    end=vendas_mensais.index.max(),
    freq="MS"
)

vendas_mensais = vendas_mensais.reindex(
    periodo_completo,
    fill_value=0
)


# ============================================================
# 8. SEPARAÇÃO ENTRE TREINO E TESTE
# ============================================================

# Treino: somente dados disponíveis até 31/12/2025
treino = vendas_mensais[
    vendas_mensais.index <= "2025-12-01"
].copy()

# Teste: primeiro trimestre de 2026
teste = vendas_mensais[
    (vendas_mensais.index >= "2026-01-01")
    & (vendas_mensais.index <= "2026-03-01")
].copy()


print("\nÚltimos meses do treino:")
print(treino.tail())

print("\nPeríodo de teste:")
print(teste)


# ============================================================
# 9. BASELINE - MÉDIA MÓVEL DE 3 MESES
# ============================================================

# O histórico começa somente com dados até dezembro/2025.
historico = treino.copy()

meses_previsao = pd.date_range(
    start="2026-01-01",
    end="2026-03-01",
    freq="MS"
)

previsoes = []

for mes in meses_previsao:

    # Seleciona apenas os três últimos meses disponíveis
    ultimos_3_meses = historico.tail(3)

    previsao = ultimos_3_meses.mean()

    previsoes.append(previsao)

    # IMPORTANTE:
    # adicionamos a PREVISÃO ao histórico,
    # e não o valor real de 2026.
    historico.loc[mes] = previsao


# ============================================================
# 10. RESULTADOS DA PREVISÃO
# ============================================================

resultado = pd.DataFrame({
    "mes": meses_previsao,
    "venda_real": teste.values,
    "previsao": previsoes
})

resultado["erro_absoluto"] = (
    resultado["venda_real"]
    - resultado["previsao"]
).abs()

print("\nPrevisões:")
print(resultado)


# ============================================================
# 11. CÁLCULO DO MAE
# ============================================================

mae = mean_absolute_error(
    resultado["venda_real"],
    resultado["previsao"]
)

print(
    f"\nMAE: {mae:.2f} unidades"
)


# ============================================================
# 12. SOMA DAS PREVISÕES DO PRIMEIRO TRIMESTRE
# ============================================================

soma_previsoes = resultado["previsao"].sum()

print(
    f"Soma das previsões: "
    f"{soma_previsoes:.2f}"
)

print(
    f"Soma arredondada: "
    f"{round(soma_previsoes)} unidades"
)
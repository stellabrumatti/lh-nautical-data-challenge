WITH metricas_cliente AS (
    SELECT
        customer_id,
        SUM(total) AS faturamento_total,
        COUNT(id) AS frequencia,
        SUM(total) / COUNT(id) AS ticket_medio
    FROM orders
    WHERE customer_id IS NOT NULL
    GROUP BY customer_id
),

diversidade_cliente AS (
    SELECT
        o.customer_id,
        COUNT(DISTINCT p.category_id) AS diversidade_categorias
    FROM orders o
    JOIN order_items oi
        ON oi.order_id = o.id
    JOIN product_variants pv
        ON pv.id = oi.product_variant_id
    JOIN products p
        ON p.id = pv.product_id
    WHERE o.customer_id IS NOT NULL
      AND p.category_id IS NOT NULL
    GROUP BY o.customer_id
),

top_10_clientes AS (
    SELECT
        m.customer_id,
        m.faturamento_total,
        m.frequencia,
        m.ticket_medio,
        d.diversidade_categorias
    FROM metricas_cliente m
    JOIN diversidade_cliente d
        ON d.customer_id = m.customer_id
    WHERE d.diversidade_categorias >= 13
    ORDER BY
        m.ticket_medio DESC,
        m.customer_id ASC
    LIMIT 10
)

SELECT
    customer_id,
    faturamento_total,
    frequencia,
    ticket_medio,
    diversidade_categorias
FROM top_10_clientes
ORDER BY
    ticket_medio DESC,
    customer_id ASC;
WITH limites AS (
    SELECT
        MIN(created_at::timestamp::date) AS data_minima,
        MAX(created_at::timestamp::date) AS data_maxima
    FROM orders
),

calendario AS (
    SELECT
        data::date AS data,

        CASE EXTRACT(DOW FROM data)
            WHEN 0 THEN 'Domingo'
            WHEN 1 THEN 'Segunda-feira'
            WHEN 2 THEN 'Terça-feira'
            WHEN 3 THEN 'Quarta-feira'
            WHEN 4 THEN 'Quinta-feira'
            WHEN 5 THEN 'Sexta-feira'
            WHEN 6 THEN 'Sábado'
        END AS dia_semana,

        EXTRACT(DOW FROM data) AS numero_dia_semana

    FROM limites,
         generate_series(
             data_minima,
             data_maxima,
             INTERVAL '1 day'
         ) AS data
),

vendas_diarias AS (
    SELECT
        created_at::timestamp::date AS data,
        SUM(total) AS valor_vendas
    FROM orders
    WHERE channel = 'pos'
    GROUP BY created_at::timestamp::date
),

calendario_com_vendas AS (
    SELECT
        c.data,
        c.dia_semana,
        c.numero_dia_semana,
        COALESCE(v.valor_vendas, 0) AS vendas_diarias
    FROM calendario c
    LEFT JOIN vendas_diarias v
        ON v.data = c.data
)

SELECT
    dia_semana,
    ROUND(AVG(vendas_diarias), 2) AS media_vendas
FROM calendario_com_vendas
GROUP BY
    dia_semana,
    numero_dia_semana
ORDER BY media_vendas ASC;
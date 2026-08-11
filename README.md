# LH Nautical — Desafio de Dados

Projeto desenvolvido para o desafio técnico da **LH Nautical**, com foco em uma jornada completa de dados: exploração inicial, definição de schema, carregamento de arquivos CSV em PostgreSQL e preparação da base para análises de negócio.

## Objetivo

O desafio simula um cenário real em que os dados operacionais da empresa estão disponíveis apenas em arquivos CSV exportados de um ERP.

O objetivo é transformar esses arquivos brutos em uma estrutura organizada e utilizável para análises futuras, passando por etapas de:

- Análise Exploratória de Dados (EDA)
- Definição automática de schema
- Criação de tabelas em PostgreSQL
- Carregamento automatizado dos CSVs
- Validação dos dados carregados
- Preparação para análises de vendas, clientes, demanda e recomendações

## Tecnologias utilizadas

- Python 3.10
- PostgreSQL
- DBeaver
- SQL
- `csv`, `os`, `re`, `datetime` — biblioteca padrão do Python
- `psycopg2` — conexão e carregamento no PostgreSQL
- Git e GitHub

## Estrutura do projeto

```text
lh-nautical-data-challenge/
│
├── lh_nautical_csv/
│   ├── addresses.csv
│   ├── attributes.csv
│   ├── brands.csv
│   ├── categories.csv
│   ├── customers.csv
│   ├── employees.csv
│   ├── fiscal_invoices.csv
│   ├── goods_receipt_items.csv
│   ├── goods_receipts.csv
│   ├── locations.csv
│   ├── order_items.csv
│   ├── orders.csv
│   ├── payments.csv
│   ├── product_suppliers.csv
│   ├── product_variants.csv
│   ├── products.csv
│   ├── purchase_order_items.csv
│   ├── purchase_orders.csv
│   ├── return_items.csv
│   ├── returns.csv
│   ├── stock_levels.csv
│   ├── stock_movements.csv
│   ├── suppliers.csv
│   └── variant_attribute_values.csv
│
├── questao_2_schema.py
├── questao_3_carregamento.py
├── schema.sql
├── requirements.txt
├── .gitignore
└── README.md
```

> Os arquivos CSV podem ser mantidos fora do repositório caso os dados do desafio não possam ser redistribuídos.

## Questão 1 — EDA

A análise exploratória inicial foi realizada utilizando apenas a tabela `orders`, conforme as premissas do desafio.

Principais resultados:

| Métrica | Resultado |
|---|---:|
| Quantidade de registros | 48.998 |
| Quantidade de colunas | 13 |
| Menor valor em `total` | R$ 32,62 |
| Maior valor em `total` | R$ 127.262,02 |
| Média de `total` | R$ 28.704,99 |

A análise mostrou que a tabela é adequada para exploração inicial, porém existem pontos que precisam ser investigados antes de análises definitivas, como valores potencialmente atípicos e campos nulos.

## Questão 2 — Geração automática do schema

O script `questao_2_schema.py`:

1. percorre automaticamente os arquivos CSV;
2. identifica as colunas de cada arquivo;
3. analisa os valores das colunas;
4. infere tipos compatíveis com PostgreSQL;
5. gera um único arquivo `schema.sql`;
6. cria uma instrução `CREATE TABLE` para cada CSV.

A solução utiliza somente bibliotecas padrão do Python, conforme exigido pelo desafio.

Exemplo:

```sql
CREATE TABLE "orders" (
    "id" INTEGER,
    "order_number" TEXT,
    "customer_id" INTEGER,
    "total" NUMERIC
);
```

### Executando a geração do schema

```bash
python questao_2_schema.py
```

Ao final, será criado:

```text
schema.sql
```

## Questão 3 — Carregamento dos CSVs

O script `questao_3_carregamento.py` realiza a carga automática dos arquivos CSV para as respectivas tabelas PostgreSQL.

A correspondência é baseada no nome do arquivo:

```text
orders.csv -> orders
customers.csv -> customers
products.csv -> products
```

A carga é realizada utilizando o comando `COPY` do PostgreSQL através do `psycopg2`.

Nenhum tratamento de dados é realizado nesta etapa:

- valores nulos não são removidos;
- caracteres especiais não são corrigidos;
- registros não são descartados;
- os dados são carregados em formato bruto.

## Configuração do ambiente

### 1. Criar ambiente virtual

No Windows:

```bash
python -m venv .venv
```

Ativação pelo Git Bash:

```bash
source .venv/Scripts/activate
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Criar o banco PostgreSQL

Exemplo:

```sql
CREATE DATABASE lh_nautical;
```

### 4. Criar as tabelas

Execute o conteúdo de:

```text
schema.sql
```

no banco `lh_nautical`.

### 5. Configurar a conexão

Por segurança, **não armazene senhas reais no GitHub**.

Configure as credenciais localmente antes de executar o carregamento.

Exemplo de configuração:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "lh_nautical",
    "user": "postgres",
    "password": "SUA_SENHA_LOCAL"
}
```

Nunca faça commit da sua senha real.

### 6. Executar o carregamento

```bash
python questao_3_carregamento.py
```

## Validação da carga

Após o carregamento, a quantidade de registros pode ser validada diretamente no PostgreSQL:

```sql
SELECT COUNT(*)
FROM orders;
```

Resultado validado:

```text
48.998
```

Também foi validada a presença de dados nas 24 tabelas do projeto.

Alguns volumes carregados:

| Tabela | Registros |
|---|---:|
| orders | 48.998 |
| order_items | 147.320 |
| payments | 53.546 |
| customers | 2.000 |
| products | 500 |
| product_variants | 1.009 |
| stock_movements | 115.312 |
| fiscal_invoices | 34.365 |
| purchase_orders | 2.000 |
| returns | 980 |
| suppliers | 25 |

## Decisões técnicas

### Inferência conservadora de tipos

Campos que representam documentos, códigos ou identificadores são tratados com cuidado para evitar perda de informação, principalmente quando podem conter zeros à esquerda.

### PostgreSQL como banco de destino

O PostgreSQL foi utilizado conforme solicitado no desafio, permitindo estruturar os dados relacionais e preparar a base para consultas e análises futuras.

### COPY para carregamento

O comando `COPY` foi escolhido por ser uma alternativa eficiente para ingestão de grandes volumes de dados CSV no PostgreSQL.

### Separação entre schema e carregamento

A solução mantém responsabilidades separadas:

```text
CSV
 ↓
questao_2_schema.py
 ↓
schema.sql
 ↓
PostgreSQL
 ↓
questao_3_carregamento.py
 ↓
Dados carregados
```

Essa separação facilita manutenção, testes e entendimento do pipeline.

## Próximas etapas

O projeto seguirá com as etapas de:

- tratamento e validação de dados;
- análise de vendas;
- análise de clientes;
- previsão de demanda;
- sistemas de recomendação;
- dashboard com os principais indicadores e insights.

## Autora

**Stella Brumatti de Oliveira**

Projeto desenvolvido como parte de um desafio técnico de dados.

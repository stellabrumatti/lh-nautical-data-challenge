import csv
import os
import re
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = BASE_DIR
OUTPUT_FILE = os.path.join(BASE_DIR, "schema.sql")

# Colunas que representam códigos/documentos e devem ser preservadas como texto,
# mesmo quando contêm apenas dígitos (ex.: CEP, CPF/CNPJ, EAN, chave da NF-e).
TEXT_HINTS = {
    "postal_code",
    "tax_id",
    "cpf",
    "state_registration",
    "phone",
    "barcode_ean",
    "ncm_code",
    "nfe_number",
    "nfe_access_key",
    "series",
    "supplier_sku",
    "order_number",
    "return_number",
    "po_number",
}


def normalize_identifier(name):
    """Normaliza nomes de tabelas e colunas para PostgreSQL."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")

    if not name:
        name = "column"

    if name[0].isdigit():
        name = "col_" + name

    return name


def is_boolean(value):
    return value.upper() in {"TRUE", "FALSE"}


def is_integer(value):
    try:
        int(value)
        return True
    except ValueError:
        return False


def is_numeric(value):
    try:
        float(value.replace(",", "."))
        return True
    except ValueError:
        return False


def detect_temporal_type(value):
    formats = (
        ("%Y-%m-%d", "DATE"),
        ("%Y-%m-%d %H:%M:%S", "TIMESTAMP"),
        ("%Y-%m-%d %H:%M:%S.%f", "TIMESTAMP"),
        ("%Y-%m-%dT%H:%M:%S", "TIMESTAMP"),
        ("%Y-%m-%dT%H:%M:%S.%f", "TIMESTAMP"),
    )

    for fmt, pg_type in formats:
        try:
            datetime.strptime(value, fmt)
            return pg_type
        except ValueError:
            continue

    return None


def detect_postgresql_type(column_name, values):
    """
    Infere um tipo PostgreSQL de forma conservadora.
    Valores vazios são ignorados durante a inferência.
    """
    non_empty = [
        str(value).strip()
        for value in values
        if value is not None and str(value).strip() != ""
    ]

    if not non_empty:
        return "TEXT"

    # Códigos e documentos devem permanecer texto para preservar zeros à esquerda.
    if column_name in TEXT_HINTS or column_name.endswith("_code"):
        return "TEXT"

    if all(is_boolean(value) for value in non_empty):
        return "BOOLEAN"

    temporal_types = [detect_temporal_type(value) for value in non_empty]
    if all(t is not None for t in temporal_types):
        if "TIMESTAMP" in temporal_types:
            return "TIMESTAMP"
        return "DATE"

    if all(is_integer(value) for value in non_empty):
        integers = [int(value) for value in non_empty]

        if all(-2147483648 <= value <= 2147483647 for value in integers):
            return "INTEGER"

        return "BIGINT"

    if all(is_numeric(value) for value in non_empty):
        return "NUMERIC"

    return "TEXT"


def detect_csv_dialect(file):
    """Tenta identificar automaticamente o delimitador do CSV."""
    sample = file.read(8192)
    file.seek(0)

    try:
        return csv.Sniffer().sniff(sample, delimiters=",;|\t")
    except csv.Error:
        return csv.excel


def read_csv_structure(filepath):
    """Lê o CSV e retorna pares (coluna, tipo_postgresql)."""
    with open(filepath, "r", encoding="utf-8-sig", newline="") as file:
        dialect = detect_csv_dialect(file)
        reader = csv.reader(file, dialect)

        try:
            raw_header = next(reader)
        except StopIteration:
            return []

        header = [normalize_identifier(column) for column in raw_header]
        values_by_column = [[] for _ in header]

        for row in reader:
            for index in range(len(header)):
                value = row[index] if index < len(row) else ""
                values_by_column[index].append(value)

    return [
        (
            column_name,
            detect_postgresql_type(column_name, values_by_column[index]),
        )
        for index, column_name in enumerate(header)
    ]


def generate_schema(input_dir, output_file):
    """Gera um schema.sql contendo uma CREATE TABLE para cada CSV."""
    if not os.path.isdir(input_dir):
        raise FileNotFoundError(
            f"Diretório não encontrado: {input_dir}"
        )

    csv_files = sorted(
        filename
        for filename in os.listdir(input_dir)
        if filename.lower().endswith(".csv")
    )

    if not csv_files:
        raise FileNotFoundError(
            f"Nenhum arquivo CSV encontrado em: {input_dir}"
        )

    tables_created = 0

    with open(output_file, "w", encoding="utf-8") as sql:
        sql.write("-- LH Nautical - Schema PostgreSQL\n")
        sql.write("-- Gerado automaticamente a partir dos arquivos CSV\n")
        sql.write("-- Python 3 + somente bibliotecas da biblioteca padrão\n\n")

        for filename in csv_files:
            filepath = os.path.join(input_dir, filename)
            table_name = normalize_identifier(
                os.path.splitext(filename)[0]
            )

            columns = read_csv_structure(filepath)

            if not columns:
                print(f"Aviso: arquivo vazio ignorado: {filename}")
                continue

            sql.write(f'CREATE TABLE "{table_name}" (\n')

            definitions = [
                f'    "{column_name}" {data_type}'
                for column_name, data_type in columns
            ]

            sql.write(",\n".join(definitions))
            sql.write("\n);\n\n")

            tables_created += 1
            print(
                f"Tabela detectada: {table_name} "
                f"({len(columns)} colunas)"
            )

    print("\nSchema gerado com sucesso.")
    print(f"Arquivo: {output_file}")
    print(f"Tabelas criadas: {tables_created}")


if __name__ == "__main__":
    generate_schema(INPUT_DIR, OUTPUT_FILE)

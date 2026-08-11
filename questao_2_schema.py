import csv
import os
import re
from datetime import datetime

# Diretório que contém os arquivos CSV
INPUT_DIR = "lh_nautical_csv"

# Arquivo SQL que será gerado
OUTPUT_FILE = "schema.sql"


def normalize_identifier(name):
    """Converte nomes de tabelas/colunas para identificadores PostgreSQL seguros."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")

    if not name:
        name = "column"

    if name[0].isdigit():
        name = "col_" + name

    return name


def is_integer(value):
    try:
        int(value)
        return True
    except (ValueError, TypeError):
        return False


def is_numeric(value):
    try:
        float(value.replace(",", "."))
        return True
    except (ValueError, TypeError, AttributeError):
        return False


def is_date_or_datetime(value):
    formats = (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
    )

    for fmt in formats:
        try:
            datetime.strptime(value, fmt)
            return True
        except ValueError:
            continue

    return False


def detect_postgresql_type(values):
    """Detecta um tipo PostgreSQL com base nos valores encontrados."""
    non_empty = [
        str(value).strip()
        for value in values
        if value is not None and str(value).strip() != ""
    ]

    if not non_empty:
        return "TEXT"

    if all(is_integer(value) for value in non_empty):
        return "INTEGER"

    if all(is_numeric(value) for value in non_empty):
        return "NUMERIC"

    if all(is_date_or_datetime(value) for value in non_empty):
        if any(" " in value or "T" in value for value in non_empty):
            return "TIMESTAMP"
        return "DATE"

    return "TEXT"


def detect_csv_dialect(file):
    """Tenta identificar automaticamente o separador do CSV."""
    sample = file.read(4096)
    file.seek(0)

    try:
        return csv.Sniffer().sniff(sample, delimiters=",;|\t")
    except csv.Error:
        return csv.excel


def read_csv_structure(filepath):
    """Lê cabeçalho e valores do CSV e retorna nome/tipo das colunas."""
    with open(filepath, "r", encoding="utf-8-sig", newline="") as file:
        dialect = detect_csv_dialect(file)
        reader = csv.reader(file, dialect)

        try:
            header = next(reader)
        except StopIteration:
            return []

        header = [normalize_identifier(column) for column in header]

        values_by_column = [[] for _ in header]

        for row in reader:
            for index in range(len(header)):
                value = row[index] if index < len(row) else ""
                values_by_column[index].append(value)

    columns = []

    for index, column_name in enumerate(header):
        data_type = detect_postgresql_type(values_by_column[index])
        columns.append((column_name, data_type))

    return columns


def generate_schema(input_dir, output_file):
    """Gera um único arquivo schema.sql com uma tabela por CSV."""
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

    with open(output_file, "w", encoding="utf-8") as sql:
        sql.write("-- LH Nautical - Schema PostgreSQL\n")
        sql.write("-- Gerado automaticamente com Python 3\n")
        sql.write("-- Utilizadas somente bibliotecas padrão do Python\n\n")

        for filename in csv_files:
            filepath = os.path.join(input_dir, filename)
            table_name = normalize_identifier(
                os.path.splitext(filename)[0]
            )

            columns = read_csv_structure(filepath)

            if not columns:
                print(f"Aviso: arquivo vazio ignorado: {filename}")
                continue

            sql.write(f"CREATE TABLE {table_name} (\n")

            definitions = []

            for column_name, data_type in columns:
                definitions.append(
                    f"    {column_name} {data_type}"
                )

            sql.write(",\n".join(definitions))
            sql.write("\n);\n\n")

            print(
                f"Tabela criada: {table_name} "
                f"({len(columns)} colunas)"
            )

    print("\nSchema gerado com sucesso!")
    print(f"Arquivo: {output_file}")
    print(f"Total de CSVs processados: {len(csv_files)}")


if __name__ == "__main__":
    generate_schema(INPUT_DIR, OUTPUT_FILE)

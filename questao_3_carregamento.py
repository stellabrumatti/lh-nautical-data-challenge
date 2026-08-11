import os
import csv
import psycopg2
from psycopg2 import sql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_DIR = BASE_DIR

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "lh_nautical",
    "user": "postgres",
    "password": "digitesuasenha"
}

TRUNCATE_BEFORE_LOAD = False


def get_csv_files(directory):
    return sorted(
        filename
        for filename in os.listdir(directory)
        if filename.lower().endswith(".csv")
    )


def table_name_from_file(filename):
    return os.path.splitext(filename)[0]


def get_csv_header(filepath):
    with open(filepath, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file)
        try:
            return next(reader)
        except StopIteration:
            return []


def table_exists(cursor, table_name):
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = 'public'
              AND table_name = %s
        );
        """,
        (table_name,)
    )
    return cursor.fetchone()[0]


def count_rows(cursor, table_name):
    query = sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
        sql.Identifier("public"),
        sql.Identifier(table_name)
    )
    cursor.execute(query)
    return cursor.fetchone()[0]


def load_csv(cursor, filepath, table_name):
    header = get_csv_header(filepath)

    if not header:
        print(f"[AVISO] Arquivo vazio ignorado: {os.path.basename(filepath)}")
        return

    columns_sql = sql.SQL(", ").join(
        sql.Identifier(column) for column in header
    )

    copy_query = sql.SQL(
        """
        COPY {}.{} ({})
        FROM STDIN
        WITH (
            FORMAT CSV,
            HEADER TRUE,
            ENCODING 'UTF8'
        )
        """
    ).format(
        sql.Identifier("public"),
        sql.Identifier(table_name),
        columns_sql
    )

    with open(filepath, "r", encoding="utf-8-sig", newline="") as file:
        cursor.copy_expert(copy_query.as_string(cursor), file)


def main():
    csv_files = get_csv_files(CSV_DIR)

    if not csv_files:
        raise FileNotFoundError(
            f"Nenhum arquivo CSV encontrado em: {CSV_DIR}"
        )

    print(f"Diretório dos CSVs: {CSV_DIR}")
    print(f"Arquivos encontrados: {len(csv_files)}")
    print("-" * 60)

    connection = None

    try:
        connection = psycopg2.connect(**DB_CONFIG)
        connection.autocommit = False

        with connection.cursor() as cursor:
            for filename in csv_files:
                filepath = os.path.join(CSV_DIR, filename)
                table_name = table_name_from_file(filename)

                if not table_exists(cursor, table_name):
                    raise RuntimeError(
                        f"A tabela '{table_name}' não existe no schema public. "
                        "Execute primeiro o schema.sql da Questão 2."
                    )

                print(f"Carregando: {filename} -> public.{table_name}")

                if TRUNCATE_BEFORE_LOAD:
                    truncate_query = sql.SQL(
                        "TRUNCATE TABLE {}.{}"
                    ).format(
                        sql.Identifier("public"),
                        sql.Identifier(table_name)
                    )
                    cursor.execute(truncate_query)

                load_csv(cursor, filepath, table_name)

                total = count_rows(cursor, table_name)
                print(f"  OK - registros atuais na tabela: {total}")

            connection.commit()

        print("-" * 60)
        print("Carga concluída com sucesso.")
        print(f"Total de arquivos processados: {len(csv_files)}")

    except Exception as error:
        if connection is not None:
            connection.rollback()

        print("-" * 60)
        print("ERRO DURANTE A CARGA")
        print(error)
        print("A transação foi revertida.")
        raise

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()

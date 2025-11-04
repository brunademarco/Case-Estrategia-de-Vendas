"""
Exporta tabelas finais (gold) para Parquet/CSV conforme necessidade do BI.

Uso:
    python src/exportaGold.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
TABELA_INTERMEDIARIA = RAIZ_PROJETO / "data" / "interim" / "vendas_limpa.parquet"
PASTA_GOLD = RAIZ_PROJETO / "data" / "gold"
RESUMO_GOLD = PASTA_GOLD / "vendas_mensal.parquet"
PASTA_EXPORTACAO = RAIZ_PROJETO / "output" / "gold"

DIMENSOES = (
    "tp_produtor_canal_aquisicao",
    "nm_localidade_estado",
    "nm_evento_classificacao_negocio",
)


def garantir_diretorios() -> None:
    PASTA_GOLD.mkdir(parents=True, exist_ok=True)
    PASTA_EXPORTACAO.mkdir(parents=True, exist_ok=True)


def carregar_fontes(conexao: duckdb.DuckDBPyConnection) -> None:
    if not RESUMO_GOLD.exists():
        raise FileNotFoundError(
            f"Resumo mensal não encontrado: {RESUMO_GOLD}. "
            "Execute 'python src/agregacoesMensais.py' primeiro."
        )

    caminho_gold = str(RESUMO_GOLD).replace("'", "''")
    conexao.execute(
        f"""
        CREATE OR REPLACE VIEW vendas_mensal AS
        SELECT *
        FROM read_parquet('{caminho_gold}')
        """
    )

    if TABELA_INTERMEDIARIA.exists():
        caminho_intermediario = str(TABELA_INTERMEDIARIA).replace("'", "''")
        conexao.execute(
            f"""
            CREATE OR REPLACE VIEW vendas_limpa AS
            SELECT *
            FROM read_parquet('{caminho_intermediario}')
            """
        )


def exportar_dimensao(conexao: duckdb.DuckDBPyConnection, dimensao: str) -> None:
    origem = PASTA_GOLD / f"delta_{dimensao}.parquet"
    if not origem.exists():
        raise FileNotFoundError(
            f"Delta '{origem}' não encontrado. Execute 'python src/agregacoesMensais.py'."
        )
    destino = PASTA_EXPORTACAO / f"delta_{dimensao}.parquet"
    caminho_origem = str(origem).replace("'", "''")
    caminho_destino = str(destino).replace("'", "''")
    conexao.execute(
        f"""
        COPY (
            SELECT * FROM read_parquet('{caminho_origem}')
        )
        TO '{caminho_destino}'
        (FORMAT 'parquet', OVERWRITE_OR_IGNORE TRUE)
        """
    )
    print(f"✓ Exportado {destino}")


def principal() -> None:
    garantir_diretorios()

    conexao = duckdb.connect()
    carregar_fontes(conexao)

    resumo_csv = PASTA_EXPORTACAO / "vendas_mensal.csv"
    caminho_csv = str(resumo_csv).replace("'", "''")
    conexao.execute(
        f"""
        COPY vendas_mensal
        TO '{caminho_csv}'
        (FORMAT 'csv', HEADER TRUE, OVERWRITE_OR_IGNORE TRUE)
        """
    )
    print(f"✓ Exportado {resumo_csv}")

    for dimensao in DIMENSOES:
        exportar_dimensao(conexao, dimensao)


if __name__ == "__main__":
    principal()

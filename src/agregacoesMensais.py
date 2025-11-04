"""
Agregações mensais com deltas MoM e YoY por recorte.

Uso:
    python src/agregacoesMensais.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
TABELA_INTERMEDIARIA = RAIZ_PROJETO / "data" / "interim" / "vendas_limpa.parquet"
PASTA_GOLD = RAIZ_PROJETO / "data" / "gold"
TABELA_GOLD = PASTA_GOLD / "vendas_mensal.parquet"

MESES_ALVO = ("2033-02", "2034-01", "2034-02")
DIMENSOES = (
    "tp_produtor_canal_aquisicao",
    "nm_localidade_estado",
    "nm_evento_classificacao_negocio",
)


def garantir_diretorios() -> None:
    PASTA_GOLD.mkdir(parents=True, exist_ok=True)


def carregar_intermediario(conexao: duckdb.DuckDBPyConnection) -> None:
    caminho_intermediario = str(TABELA_INTERMEDIARIA).replace("'", "''")
    conexao.execute(
        f"""
        CREATE OR REPLACE VIEW vendas_limpa AS
        SELECT *
        FROM read_parquet('{caminho_intermediario}')
        """
    )


def agregar_mensal(conexao: duckdb.DuckDBPyConnection) -> None:
    conexao.execute(
        """
        CREATE OR REPLACE TABLE resumo_mensal AS
        SELECT
            ano_mes,
            SUM(vr_venda) AS receita,
            SUM(qt_ingresso) AS ingressos,
            SUM(qt_evento) AS eventos,
            SUM(qt_produtor) AS produtores,
            SUM(vr_venda) / NULLIF(SUM(qt_ingresso), 0) AS ticket_medio
        FROM vendas_limpa
        GROUP BY 1
        """
    )


def agregar_dimensao(conexao: duckdb.DuckDBPyConnection, dimensao: str) -> None:
    meses = "', '".join(MESES_ALVO)
    conexao.execute(
        f"""
        CREATE OR REPLACE TABLE delta_{dimensao} AS
        WITH agregados AS (
            SELECT
                {dimensao} AS segmento,
                ano_mes,
                SUM(vr_venda) AS receita
            FROM vendas_limpa
            WHERE ano_mes IN ('{meses}')
            GROUP BY 1, 2
        ),
        somado AS (
            SELECT
                segmento,
                SUM(CASE WHEN ano_mes = '2034-02' THEN receita ELSE 0 END) AS receita_fev34,
                SUM(CASE WHEN ano_mes = '2034-01' THEN receita ELSE 0 END) AS receita_jan34,
                SUM(CASE WHEN ano_mes = '2033-02' THEN receita ELSE 0 END) AS receita_fev33
            FROM agregados
            GROUP BY 1
        )
        SELECT
            segmento,
            receita_fev34,
            receita_jan34,
            receita_fev33,
            receita_fev34 - receita_jan34 AS delta_mom,
            CASE WHEN receita_jan34 = 0 THEN NULL ELSE (receita_fev34 - receita_jan34) / receita_jan34 * 100 END AS perc_mom,
            receita_fev34 - receita_fev33 AS delta_yoy,
            CASE WHEN receita_fev33 = 0 THEN NULL ELSE (receita_fev34 - receita_fev33) / receita_fev33 * 100 END AS perc_yoy
        FROM somado
        """
    )
    destino = PASTA_GOLD / f"delta_{dimensao}.parquet"
    caminho_destino = str(destino).replace("'", "''")
    conexao.execute(
        f"""
        COPY delta_{dimensao}
        TO '{caminho_destino}'
        (FORMAT 'parquet', OVERWRITE_OR_IGNORE TRUE)
        """
    )


def exportar_gold(conexao: duckdb.DuckDBPyConnection) -> None:
    caminho_gold = str(TABELA_GOLD).replace("'", "''")
    conexao.execute(
        """
        CREATE OR REPLACE TABLE vendas_mensal AS
        SELECT
            resumo.ano_mes,
            resumo.receita,
            resumo.ingressos,
            resumo.eventos,
            resumo.produtores,
            resumo.ticket_medio
        FROM resumo_mensal resumo
        """
    )
    conexao.execute(
        f"""
        COPY vendas_mensal
        TO '{caminho_gold}'
        (FORMAT 'parquet', OVERWRITE_OR_IGNORE TRUE)
        """
    )


def visualizar_tabelas(conexao: duckdb.DuckDBPyConnection) -> None:
    print("\nResumo mensal (head):")
    print(conexao.execute("SELECT * FROM vendas_mensal ORDER BY ano_mes LIMIT 5").fetchdf())

    for dimensao in DIMENSOES:
        nome_tabela = f"delta_{dimensao}"
        print(f"\n{dimensao} – top quedas MoM:")
        print(
            conexao.execute(
                f"SELECT * FROM {nome_tabela} ORDER BY delta_mom LIMIT 5"
            ).fetchdf()
        )
        print(f"{dimensao} – top crescimentos YoY:")
        print(
            conexao.execute(
                f"SELECT * FROM {nome_tabela} ORDER BY delta_yoy DESC LIMIT 5"
            ).fetchdf()
        )


def principal() -> None:
    if not TABELA_INTERMEDIARIA.exists():
        raise FileNotFoundError(
            f"Dataset intermediário não encontrado: {TABELA_INTERMEDIARIA}. "
            "Execute primeiro 'python src/ingestaoQualidade.py'."
        )

    garantir_diretorios()

    con = duckdb.connect()
    carregar_intermediario(con)
    agregar_mensal(con)
    for dimensao in DIMENSOES:
        agregar_dimensao(con, dimensao)
    exportar_gold(con)
    visualizar_tabelas(con)


if __name__ == "__main__":
    principal()

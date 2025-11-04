"""
CLI auxiliar para sumarizar deltas das tabelas gold.

Uso:
    python duckRank.py
"""

from __future__ import annotations

from pathlib import Path

import duckdb


RAIZ_PROJETO = Path(__file__).resolve().parent
PASTA_GOLD = RAIZ_PROJETO / "data" / "gold"
TABELA_GOLD = PASTA_GOLD / "vendas_mensal.parquet"

DIMENSIONS = (
    "tp_produtor_canal_aquisicao",
    "nm_localidade_estado",
    "nm_evento_classificacao_negocio",
)


def verificar_ativos_gold() -> None:
    if not TABELA_GOLD.exists():
        raise FileNotFoundError(
            f"Tabela gold não encontrada: {TABELA_GOLD}. "
            "Execute 'python src/agregacoesMensais.py' antes."
        )


def carregar_dimensao(conexao: duckdb.DuckDBPyConnection, dimensao: str):
    caminho_arquivo = RAIZ_PROJETO / "output" / "gold" / f"delta_{dimensao}.parquet"
    if not caminho_arquivo.exists():
        raise FileNotFoundError(
            f"Arquivo de delta '{caminho_arquivo.name}' não encontrado. "
            "Rode 'python src/exportaGold.py'."
        )
    return conexao.execute(
        """
        SELECT *
        FROM read_parquet(?)
        """,
        [str(caminho_arquivo)],
    ).fetchdf()


def principal() -> None:
    verificar_ativos_gold()

    conexao = duckdb.connect()
    resumo = conexao.execute(
        """
        SELECT *
        FROM read_parquet(?)
        ORDER BY ano_mes
        """,
        [str(TABELA_GOLD)],
    ).fetchdf()

    print("Resumo mensal (gold):")
    print(resumo.to_string(index=False))

    for dimensao in DIMENSIONS:
        tabela = carregar_dimensao(conexao, dimensao)
        print(f"\n{dimensao} – maiores quedas MoM:")
        print(tabela.sort_values("delta_mom").head(5).to_string(index=False))
        print(f"{dimensao} – maiores crescimentos YoY:")
        print(
            tabela.sort_values("delta_yoy", ascending=False)
            .head(5)
            .to_string(index=False)
        )


if __name__ == "__main__":
    principal()

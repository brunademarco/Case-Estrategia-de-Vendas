from __future__ import annotations

from pathlib import Path

import duckdb


raizProjeto = Path(__file__).resolve().parents[1]
arquivoBruto = raizProjeto / "data" / "raw" / "Base de Vendas para Teste Técnico Dados__20250904.csv"
pastaInterim = raizProjeto / "data" / "interim"
tabelaInterim = pastaInterim / "vendas_limpa.parquet"


def garantirDiretorios() -> None:
    pastaInterim.mkdir(parents=True, exist_ok=True)


def construirTabela(conexao: duckdb.DuckDBPyConnection) -> None:
    caminhoBruto = str(arquivoBruto).replace("'", "''")
    consulta = f"""
        CREATE OR REPLACE VIEW vendas_csv AS
        SELECT *
        FROM read_csv(
            '{caminhoBruto}',
            delim=';',
            header=True,
            types={{
                'dt_venda':'TIMESTAMP',
                'nm_localidade_estado':'VARCHAR',
                'tp_produtor_canal_aquisicao':'VARCHAR',
                'tp_tamanho_produtor':'VARCHAR',
                'nm_evento_classificacao_negocio':'VARCHAR',
                'vr_venda':'VARCHAR',
                'qt_ingresso':'VARCHAR',
                'qt_evento':'VARCHAR',
                'qt_produtor':'VARCHAR',
                'qt_ingresso_por_evento':'VARCHAR',
                'qt_evento_por_produtor':'VARCHAR',
                'vr_medio_ingresso':'VARCHAR'
            }}
        )
        """
    conexao.execute(consulta)

    conexao.execute(
        """
        CREATE OR REPLACE TABLE vendas_limpa AS
        SELECT
            dt_venda::DATE AS dt_venda,
            strftime(dt_venda, '%Y-%m') AS ano_mes,
            nm_localidade_estado,
            tp_produtor_canal_aquisicao,
            tp_tamanho_produtor,
            nm_evento_classificacao_negocio,
            CAST(REPLACE(REPLACE(vr_venda, '.', ''), ',', '.') AS DOUBLE) AS vr_venda,
            CAST(REPLACE(qt_ingresso, '.', '') AS BIGINT) AS qt_ingresso,
            CAST(REPLACE(qt_evento, '.', '') AS BIGINT) AS qt_evento,
            CAST(REPLACE(qt_produtor, '.', '') AS BIGINT) AS qt_produtor,
            CAST(REPLACE(REPLACE(qt_ingresso_por_evento, '.', ''), ',', '.') AS DOUBLE) AS qt_ingresso_por_evento,
            CAST(REPLACE(REPLACE(qt_evento_por_produtor, '.', ''), ',', '.') AS DOUBLE) AS qt_evento_por_produtor,
            CAST(REPLACE(REPLACE(vr_medio_ingresso, '.', ''), ',', '.') AS DOUBLE) AS vr_medio_ingresso
        FROM vendas_csv
        """
    )


def checarQualidade(conexao: duckdb.DuckDBPyConnection) -> None:

    totalLinhas = conexao.execute(
        "SELECT COUNT(*) FROM vendas_limpa"
        ).fetchone()[0]

    janelaTemporal = conexao.execute(
        "SELECT MIN(ano_mes), MAX(ano_mes) FROM vendas_limpa"
    ).fetchone()

    receitaNegativa = conexao.execute(
        "SELECT COUNT(*) FROM vendas_limpa WHERE vr_venda < 0"
    ).fetchone()[0]

    ticketNegativo = conexao.execute(
        "SELECT COUNT(*) FROM vendas_limpa WHERE vr_medio_ingresso < 0"
    ).fetchone()[0]

    print(f"✓ Registros carregados: {totalLinhas:,}")

    print(f"✓ Janela temporal: {janelaTemporal[0]} → {janelaTemporal[1]}")
    
    if receitaNegativa:
        print(f"! Atenção: {receitaNegativa} linhas com vr_venda < 0 (possíveis estornos).")
    else:
        print("✓ Nenhuma linha com vr_venda negativa.")
    if ticketNegativo:
        print(f"! Atenção: {ticketNegativo} linhas com vr_medio_ingresso < 0.")
    else:
        print("✓ Nenhuma linha com ticket médio negativo.")


def exportarIntermediario(conexao: duckdb.DuckDBPyConnection) -> None:
    caminhoInterim = str(tabelaInterim).replace("'", "''")
    conexao.execute(
        f"""
        COPY vendas_limpa
        TO '{caminhoInterim}'
        (FORMAT 'parquet', OVERWRITE_OR_IGNORE TRUE)
        """
    )
    print(f"✓ Tabela limpa salva em {tabelaInterim}")


def principal() -> None:
    if not arquivoBruto.exists():
        raise FileNotFoundError(f"Arquivo bruto não encontrado: {arquivoBruto}")

    garantirDiretorios()

    conexao = duckdb.connect()
    construirTabela(conexao)
    checarQualidade(conexao)
    exportarIntermediario(conexao)


if __name__ == "__main__":
    principal()

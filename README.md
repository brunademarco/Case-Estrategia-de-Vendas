# Case Sympla – Pipeline Analítico

Este repositório consolida o pipeline utilizado no case da Sympla para explicar o desempenho de vendas de fevereiro/2034.

## Arquitetura

1. **`src/ingestaoQualidade.py`**  
   - Lê o CSV bruto (separador `;`), normaliza números brasileiros (ponto/virgula) e cria a coluna `ano_mes`.  
   - Executa checagens básicas (contagem de registros, janela temporal, receitas negativas).  
   - Exporta a camada `data/interim/vendas_limpa.parquet`.

2. **`src/agregacoesMensais.py`**  
   - Agrega métricas mensais (receita, ingressos, eventos, produtores e ticket médio).  
   - Calcula deltas **MoM** e **YoY** focados nos três recortes usados no relatório:
     - `tp_produtor_canal_aquisicao` (canal de aquisição)
     - `nm_localidade_estado` (estado)
     - `nm_evento_classificacao_negocio` (classificação do evento)
   - Salva a camada gold em `data/gold/` (Parquet).

3. **`duckRank.py`** *(opcional)*  
   - Lê as tabelas gold/export e mostra rapidamente top crescimentos e quedas no terminal (útil para QA).

## Como executar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Etapa 1 – ingestão e validações
python src/ingestaoQualidade.py

# Etapa 2 – agregações e deltas
python src/agregacoesMensais.py
```

Os Parquets gerados em `data/gold/` e `output/gold/` podem ser importados diretamente no Power BI (versão web ou desktop).

> **Nota:** por padrão, as pastas `data/` e `output/` estão listadas no `.gitignore` para evitar exposição do dataset original. Copie os arquivos CSV/Parquet manualmente para sua máquina antes de rodar o pipeline.

## Requisitos

- Python 3.9+  
- DuckDB, Pandas e PyArrow (listados em `requirements.txt`)

## Estrutura

```
.
├── data/               # camadas raw/interim/gold (ignoradas no Git)
├── output/             # réplicas para BI (ignoradas no Git)
├── src/
│   ├── ingestaoQualidade.py
│   ├── agregacoesMensais.py
│   └── exportaGold.py (opcional)
├── duckRank.py
├── Makefile            # alvos setup/qc/aggs/export
└── README.md
```


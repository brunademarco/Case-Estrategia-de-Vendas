# Makefile minimalista (GNU make)
# Alvos:
#   make setup   → instala dependências
#   make qc      → verificações de ambiente + ingestão/qualidade
#   make aggs    → agregações mensais + deltas
#   make export  → exporta tabelas gold
#   make run     → executa pipeline completo
#   make clean   → limpa arquivos gerados

PY := python

.PHONY: setup qc aggs export run clean

setup:
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt

qc:
	@test -d data/raw || (echo 'ERRO: pasta data/raw não encontrada.' && exit 1)
	@test -n "`ls -A data/raw/*.csv 2>/dev/null`" || (echo 'ERRO: coloque seu CSV em data/raw/' && exit 1)
	$(PY) src/verificaAmbiente.py
	$(PY) src/ingestaoQualidade.py

aggs:
	$(PY) src/agregacoesMensais.py

export:
	$(PY) src/exportaGold.py

run: setup qc aggs export

clean:
	rm -rf output/*

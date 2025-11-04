from __future__ import annotations

import importlib
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_PATTERN = "Base de Vendas para Teste Técnico Dados__20250904.csv"


def check_python_version() -> None:
    """Garantir Python 3.9+."""
    if sys.version_info < (3, 9):
        raise RuntimeError(
            f"Python 3.9+ requerido, encontrado {sys.version.split()[0]}"
        )


def check_dependencies() -> None:
    """Confirmar que dependências chave estão instaladas."""
    for package in ("duckdb", "pandas", "pyarrow"):
        if importlib.util.find_spec(package) is None:
            raise ModuleNotFoundError(
                f"Dependência '{package}' não encontrada. Execute 'make setup'."
            )


def check_raw_file() -> Path:
    """Validar existência do dataset bruto esperado."""
    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"Pasta de dados brutos não encontrada: {RAW_DIR}. "
            "Crie a estrutura data/raw e coloque o CSV fornecido."
        )

    candidates = list(RAW_DIR.glob("*.csv"))
    if not candidates:
        raise FileNotFoundError(
            f"Nenhum CSV encontrado em {RAW_DIR}. "
            "Copie o arquivo bruto para essa pasta."
        )

    for file in candidates:
        if file.name == RAW_PATTERN:
            return file

    raise FileNotFoundError(
        f"CSV esperado '{RAW_PATTERN}' não encontrado. "
        "Atualize RAW_PATTERN ou renomeie o arquivo."
    )


def main() -> None:
    check_python_version()
    check_dependencies()
    raw_file = check_raw_file()

    print("✓ Ambiente Python ok (>=3.9).")
    print("✓ Dependências principais instaladas.")
    print(f"✓ Dataset bruto localizado: {raw_file}")


if __name__ == "__main__":
    main()

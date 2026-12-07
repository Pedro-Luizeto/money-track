"""Repositório JSON com gravação atômica e mensagens de erro claras."""

import json
import os
import tempfile
from pathlib import Path

from src.models import Transaction, ValidationError


class StorageError(RuntimeError):
    """Falha ao ler ou gravar os dados persistentes."""


class JsonRepository:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)

    def load(self) -> list[Transaction]:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if not self.path.exists():
                self.save([])
                return []
            with self.path.open("r", encoding="utf-8") as file:
                raw = json.load(file)
            if not isinstance(raw, list):
                raise StorageError("O arquivo de dados precisa conter uma lista JSON.")
            transactions = [Transaction.from_dict(item) for item in raw]
            ids = [transaction.id for transaction in transactions]
            if len(ids) != len(set(ids)):
                raise StorageError("O arquivo contém movimentações com identificadores repetidos.")
            return transactions
        except StorageError:
            raise
        except (OSError, json.JSONDecodeError, TypeError, ValidationError, AttributeError) as exc:
            raise StorageError(
                f"Não foi possível ler {self.path.name}. Verifique se o arquivo contém dados válidos. "
                f"Detalhes: {exc}"
            ) from exc

    def save(self, transactions: list[Transaction]) -> None:
        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            content = [transaction.to_dict() for transaction in transactions]
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.stem}_",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(content, file, ensure_ascii=False, indent=2)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, self.path)
        except (OSError, TypeError, ValueError) as exc:
            raise StorageError(
                f"Não foi possível salvar os dados em {self.path}. "
                f"Verifique as permissões e o espaço em disco. Detalhes: {exc}"
            ) from exc
        finally:
            if temporary_path and temporary_path.exists():
                try:
                    temporary_path.unlink()
                except OSError:
                    pass

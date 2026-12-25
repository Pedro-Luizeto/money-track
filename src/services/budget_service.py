"""Persistência e cálculo dos orçamentos mensais por categoria."""

import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path

from src.models import CATEGORIES, EXPENSE, ValidationError, parse_amount


class BudgetService:
    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.budgets: dict[tuple[int, int, str], Decimal] = {}

    def load(self) -> None:
        if not self.path.exists():
            self.budgets = {}
            return
        try:
            records = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(records, list):
                raise ValueError("A raiz do arquivo precisa ser uma lista.")
            loaded = {}
            for record in records:
                year, month, category = int(record["year"]), int(record["month"]), str(record["category"])
                if not 1 <= month <= 12 or category not in CATEGORIES[EXPENSE]:
                    raise ValueError("Período ou categoria inválidos.")
                loaded[(year, month, category)] = parse_amount(record["amount"])
            self.budgets = loaded
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"Não foi possível ler os orçamentos: {exc}") from exc

    def set(self, year: int, month: int, category: str, amount: object) -> None:
        if not 1 <= month <= 12 or category not in CATEGORIES[EXPENSE]:
            raise ValidationError("Selecione um período e uma categoria válidos.")
        key = (year, month, category)
        before = dict(self.budgets)
        self.budgets[key] = parse_amount(amount)
        try:
            self._save()
        except OSError:
            self.budgets = before
            raise

    def delete(self, year: int, month: int, category: str) -> None:
        key = (year, month, category)
        before = dict(self.budgets)
        self.budgets.pop(key, None)
        try:
            self._save()
        except OSError:
            self.budgets = before
            raise

    def for_month(self, year: int, month: int) -> dict[str, Decimal]:
        return {category: amount for (y, m, category), amount in self.budgets.items() if y == year and m == month}

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"year": y, "month": m, "category": c, "amount": str(a)}
                for (y, m, c), a in sorted(self.budgets.items())]
        temporary = None
        try:
            with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=self.path.parent,
                                             prefix=".budgets_", suffix=".tmp", delete=False) as file:
                temporary = Path(file.name)
                json.dump(rows, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary and temporary.exists():
                temporary.unlink(missing_ok=True)

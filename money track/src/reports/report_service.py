"""Agregações mensais e séries temporais para os gráficos."""

from collections import defaultdict
from decimal import Decimal

from src.models import EXPENSE, INCOME, Transaction


class ReportService:
    def __init__(self, transactions: list[Transaction]) -> None:
        self.transactions = transactions

    def month_summary(self, year: int, month: int) -> dict:
        prefix = f"{year:04d}-{month:02d}"
        selected = [item for item in self.transactions if item.date.startswith(prefix)]
        income = sum((item.amount for item in selected if item.kind == INCOME), Decimal("0"))
        expense = sum((item.amount for item in selected if item.kind == EXPENSE), Decimal("0"))
        by_category: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        for item in selected:
            if item.kind == EXPENSE:
                by_category[item.category] += item.amount
        top_category = max(by_category, key=by_category.get) if by_category else None
        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
            "top_category": top_category,
            "top_category_amount": by_category.get(top_category, Decimal("0")),
            "transactions": len(selected),
            "categories": dict(by_category),
        }

    def monthly_series(self, year: int, month: int, count: int = 6) -> list[dict]:
        start = year * 12 + month - 1
        months = []
        for offset in reversed(range(count)):
            serial = start - offset
            current_year, zero_based_month = divmod(serial, 12)
            current_month = zero_based_month + 1
            summary = self.month_summary(current_year, current_month)
            months.append({
                "year": current_year,
                "month": current_month,
                "label": f"{current_month:02d}/{str(current_year)[-2:]}",
                "income": summary["income"],
                "expense": summary["expense"],
            })
        return months

    def daily_series(self, year: int, month: int) -> dict:
        prefix = f"{year:04d}-{month:02d}"
        grouped: dict[str, dict[str, Decimal]] = defaultdict(
            lambda: {"income": Decimal("0"), "expense": Decimal("0")}
        )
        for item in self.transactions:
            if item.date.startswith(prefix):
                day = str(int(item.date[8:10]))
                grouped[day][item.kind] += item.amount
        return dict(sorted(grouped.items(), key=lambda pair: int(pair[0])))

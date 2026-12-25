"""Testes das operações financeiras, filtros, persistência e relatórios."""

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from src.models import EXPENSE, INCOME, ValidationError, parse_amount
from src.reports.report_service import ReportService
from src.services.finance_service import FinanceService
from src.services.budget_service import BudgetService
from src.storage.json_repository import JsonRepository


class FinanceServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_path = Path(self.temp_dir.name) / "data" / "transactions.json"
        self.repository = JsonRepository(self.data_path)
        self.service = FinanceService(self.repository)
        self.service.load()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_edit_delete_and_persist(self):
        income = self.service.add("Salário", INCOME, "Salário", "3500.00", "2026-05-05")
        expense = self.service.add("Mercado", EXPENSE, "Alimentação", "245,90".replace(",", "."), "2026-05-08")
        self.assertEqual(self.service.balance, Decimal("3254.10"))

        edited = self.service.update(
            expense.id, "Mercado do mês", EXPENSE, "Alimentação", "300.00", "2026-05-09"
        )
        self.assertEqual(edited.description, "Mercado do mês")
        self.assertEqual(self.service.balance, Decimal("3200.00"))

        reloaded = FinanceService(JsonRepository(self.data_path))
        reloaded.load()
        self.assertEqual(len(reloaded.transactions), 2)
        self.assertEqual(reloaded.get(income.id).amount, Decimal("3500.00"))
        self.assertEqual(reloaded.get(expense.id).date, "2026-05-09")

        reloaded.delete(expense.id)
        after_delete = FinanceService(JsonRepository(self.data_path))
        after_delete.load()
        self.assertEqual(len(after_delete.transactions), 1)
        self.assertEqual(after_delete.balance, Decimal("3500.00"))

    def test_filters_by_kind_category_month_year_and_description(self):
        self.service.add("Salário abril", INCOME, "Salário", "4000", "2025-04-01")
        self.service.add("Mercado abril", EXPENSE, "Alimentação", "250", "2025-04-12")
        self.service.add("Ônibus maio", EXPENSE, "Transporte", "80", "2025-05-03")
        self.service.add("Salário abril", INCOME, "Salário", "4200", "2026-04-01")

        matches = self.service.list_transactions(
            kind=EXPENSE, category="Alimentação", month=4, year=2025, search="MERCADO"
        )
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].description, "Mercado abril")
        self.assertEqual(self.service.list_transactions(year=2026)[0].amount, Decimal("4200.00"))

    def test_rejects_invalid_values_categories_and_dates(self):
        with self.assertRaises(ValidationError):
            self.service.add("Conta", EXPENSE, "Moradia", "0", "2026-05-01")
        with self.assertRaises(ValidationError):
            self.service.add("Conta", EXPENSE, "Categoria errada", "30", "2026-05-01")
        with self.assertRaises(ValidationError):
            self.service.add("Conta", EXPENSE, "Moradia", "30", "2026-02-30")
        with self.assertRaises(ValidationError):
            self.service.add("Conta", EXPENSE, "Moradia", "9" * 40, "2026-05-01")
        with self.assertRaises(ValidationError):
            self.service.add("   ", EXPENSE, "Moradia", "30", "2026-05-01")
        self.assertEqual(self.service.transactions, [])

    def test_accepts_brazilian_currency_formats(self):
        self.assertEqual(parse_amount("1234,56"), Decimal("1234.56"))
        self.assertEqual(parse_amount("1.234,56"), Decimal("1234.56"))
        self.assertEqual(parse_amount("R$ 1.234,56"), Decimal("1234.56"))

    def test_budget_persists_by_month_and_category(self):
        service = BudgetService(Path(self.temp_dir.name) / "data" / "budgets.json")
        service.load()
        service.set(2026, 5, "Alimentação", "1.200,00")
        reloaded = BudgetService(service.path)
        reloaded.load()
        self.assertEqual(reloaded.for_month(2026, 5)["Alimentação"], Decimal("1200.00"))
        reloaded.delete(2026, 5, "Alimentação")
        self.assertEqual(reloaded.for_month(2026, 5), {})

    def test_report_totals_top_category_daily_and_month_comparison(self):
        self.service.add("Pagamento", INCOME, "Salário", "5000", "2026-04-02")
        self.service.add("Aluguel", EXPENSE, "Moradia", "1500", "2026-04-03")
        self.service.add("Feira", EXPENSE, "Alimentação", "400", "2026-04-03")
        self.service.add("Mercado", EXPENSE, "Alimentação", "300", "2026-04-15")
        self.service.add("Conta", EXPENSE, "Moradia", "200", "2026-03-10")

        reports = ReportService(self.service.transactions)
        april = reports.month_summary(2026, 4)
        self.assertEqual(april["income"], Decimal("5000.00"))
        self.assertEqual(april["expense"], Decimal("2200.00"))
        self.assertEqual(april["balance"], Decimal("2800.00"))
        self.assertEqual(april["top_category"], "Moradia")
        self.assertEqual(april["transactions"], 4)
        self.assertEqual(reports.daily_series(2026, 4)["3"]["expense"], Decimal("1900.00"))

        series = reports.monthly_series(2026, 4, count=3)
        self.assertEqual([item["label"] for item in series], ["02/26", "03/26", "04/26"])
        self.assertEqual(series[-1]["income"], Decimal("5000.00"))


if __name__ == "__main__":
    unittest.main()

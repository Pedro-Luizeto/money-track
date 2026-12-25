"""Operações de cadastro, edição, exclusão e consulta de movimentações."""

from datetime import date

from src.models import EXPENSE, INCOME, Transaction, ValidationError
from src.storage.json_repository import JsonRepository


class FinanceService:
    def __init__(self, repository: JsonRepository) -> None:
        self.repository = repository
        self.transactions: list[Transaction] = []

    def load(self) -> list[Transaction]:
        self.transactions = self.repository.load()
        return list(self.transactions)

    def add(
        self,
        description: str,
        kind: str,
        category: str,
        amount: object,
        transaction_date: str | None = None,
    ) -> Transaction:
        transaction = Transaction.create(
            description,
            kind,
            category,
            amount,
            transaction_date or date.today().isoformat(),
        )
        updated = [*self.transactions, transaction]
        self.repository.save(updated)
        self.transactions = updated
        return transaction

    def update(
        self,
        transaction_id: str,
        description: str,
        kind: str,
        category: str,
        amount: object,
        transaction_date: str,
    ) -> Transaction:
        if not any(item.id == transaction_id for item in self.transactions):
            raise ValidationError("Esta movimentação não foi encontrada.")
        updated_transaction = Transaction.create(
            description,
            kind,
            category,
            amount,
            transaction_date,
            transaction_id=transaction_id,
        )
        updated = [
            updated_transaction if item.id == transaction_id else item
            for item in self.transactions
        ]
        self.repository.save(updated)
        self.transactions = updated
        return updated_transaction

    def delete(self, transaction_id: str) -> None:
        updated = [item for item in self.transactions if item.id != transaction_id]
        if len(updated) == len(self.transactions):
            raise ValidationError("Esta movimentação não foi encontrada.")
        self.repository.save(updated)
        self.transactions = updated

    def get(self, transaction_id: str) -> Transaction:
        for item in self.transactions:
            if item.id == transaction_id:
                return item
        raise ValidationError("Esta movimentação não foi encontrada.")

    def list_transactions(
        self,
        kind: str | None = None,
        category: str | None = None,
        month: int | None = None,
        year: int | None = None,
        search: str = "",
    ) -> list[Transaction]:
        query = search.strip().casefold()
        result = []
        for item in self.transactions:
            if kind and item.kind != kind:
                continue
            if category and item.category != category:
                continue
            if month and int(item.date[5:7]) != month:
                continue
            if year and int(item.date[:4]) != year:
                continue
            if query and query not in item.description.casefold():
                continue
            result.append(item)
        return sorted(result, key=lambda item: (item.date, item.id), reverse=True)

    @property
    def income_total(self):
        return sum((item.amount for item in self.transactions if item.kind == INCOME), start=0)

    @property
    def expense_total(self):
        return sum((item.amount for item in self.transactions if item.kind == EXPENSE), start=0)

    @property
    def balance(self):
        return self.income_total - self.expense_total

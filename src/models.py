"""Modelos e validações do domínio financeiro."""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from uuid import uuid4

INCOME = "income"
EXPENSE = "expense"
KINDS = (INCOME, EXPENSE)

CATEGORIES = {
    INCOME: ("Salário", "Freelance", "Investimentos", "Outros"),
    EXPENSE: (
        "Alimentação",
        "Transporte",
        "Moradia",
        "Educação",
        "Lazer",
        "Saúde",
        "Compras",
        "Outros",
    ),
}


class ValidationError(ValueError):
    """Erro de validação que pode ser apresentado diretamente ao usuário."""


def parse_amount(value: object) -> Decimal:
    """Converte um valor para Decimal e exige um número positivo."""
    try:
        if isinstance(value, Decimal):
            amount = value
        else:
            raw = str(value).strip().replace("R$", "").replace(" ", "")
            if "," in raw:
                raw = raw.replace(".", "").replace(",", ".")
            amount = Decimal(raw)
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("Informe um valor numérico válido.") from None
    if not amount.is_finite() or amount <= 0:
        raise ValidationError("O valor precisa ser maior que zero.")
    try:
        return amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValidationError("O valor informado excede o limite suportado.") from None


def validate_date(value: str) -> str:
    """Aceita somente datas reais no formato AAAA-MM-DD."""
    try:
        parsed = datetime.strptime(value.strip(), "%Y-%m-%d")
    except (ValueError, AttributeError):
        raise ValidationError("Informe uma data válida no formato AAAA-MM-DD.") from None
    if parsed.strftime("%Y-%m-%d") != value.strip():
        raise ValidationError("Informe uma data válida no formato AAAA-MM-DD.")
    return value.strip()


@dataclass(frozen=True)
class Transaction:
    id: str
    description: str
    kind: str
    category: str
    amount: Decimal
    date: str

    @classmethod
    def create(
        cls,
        description: str,
        kind: str,
        category: str,
        amount: object,
        date: str,
        transaction_id: str | None = None,
    ) -> "Transaction":
        description = str(description).strip()
        if not description:
            raise ValidationError("A descrição é obrigatória.")
        if kind not in KINDS:
            raise ValidationError("Selecione receita ou despesa.")
        if category not in CATEGORIES[kind]:
            raise ValidationError("Selecione uma categoria válida para o tipo escolhido.")
        return cls(
            id=transaction_id or str(uuid4()),
            description=description,
            kind=kind,
            category=category,
            amount=parse_amount(amount),
            date=validate_date(date),
        )

    @classmethod
    def from_dict(cls, item: dict) -> "Transaction":
        return cls.create(
            description=item.get("description", ""),
            kind=item.get("kind", ""),
            category=item.get("category", ""),
            amount=item.get("amount"),
            date=item.get("date", ""),
            transaction_id=str(item.get("id", "")) or None,
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "description": self.description,
            "kind": self.kind,
            "category": self.category,
            "amount": str(self.amount),
            "date": self.date,
        }

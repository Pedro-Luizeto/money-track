"""Paleta visual, formatação de valores e datas."""

from decimal import Decimal

COLORS = {
    "background": "#07111F",
    "sidebar": "#0A1626",
    "surface": "#101E31",
    "surface_alt": "#14243A",
    "border": "#20344D",
    "text": "#F1F5FB",
    "muted": "#91A4BC",
    "blue": "#4F8CFF",
    "purple": "#9B7BFF",
    "green": "#35C98A",
    "red": "#F16D78",
    "cyan": "#48C6D9",
}


def money(value: Decimal | int | float) -> str:
    amount = Decimal(str(value))
    rendered = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {rendered}"


def date_br(value: str) -> str:
    year, month, day = value.split("-")
    return f"{day}/{month}/{year}"


def kind_label(kind: str) -> str:
    return "Receita" if kind == "income" else "Despesa"

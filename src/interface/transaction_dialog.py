"""Formulário modal para criar ou editar movimentações."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import customtkinter as ctk

from src.models import CATEGORIES, EXPENSE, INCOME
from src.interface.styles import COLORS, kind_label


class TransactionDialog(ctk.CTkToplevel):
    def __init__(self, parent, on_save, transaction=None) -> None:
        super().__init__(parent)
        self.on_save = on_save
        self.transaction = transaction
        self.title("Editar movimentação" if transaction else "Nova movimentação")
        self.geometry("460x570")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["background"])
        self.transient(parent)
        self.grab_set()
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text="Editar movimentação" if transaction else "Nova movimentação",
            font=ctk.CTkFont(size=23, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", padx=28, pady=(26, 5))
        ctk.CTkLabel(
            self,
            text="Preencha os dados para manter seu controle atualizado.",
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", padx=28, pady=(0, 20))

        initial_kind = transaction.kind if transaction else EXPENSE
        self.kind = ctk.StringVar(value=kind_label(initial_kind))
        self.category = ctk.StringVar(value=transaction.category if transaction else CATEGORIES[initial_kind][0])
        self.description = ctk.CTkEntry(self, placeholder_text="Ex.: Conta de luz", height=42)
        self._field_label("Descrição", 2)
        self.description.grid(row=3, column=0, sticky="ew", padx=28, pady=(5, 14))
        if transaction:
            self.description.insert(0, transaction.description)

        self._field_label("Tipo", 4)
        self.kind_menu = ctk.CTkOptionMenu(
            self,
            variable=self.kind,
            values=["Receita", "Despesa"],
            command=self._kind_changed,
            height=42,
            fg_color=COLORS["surface_alt"],
            button_color=COLORS["blue"],
            button_hover_color="#3D77E8",
            text_color=COLORS["text"],
        )
        self.kind_menu.grid(row=5, column=0, sticky="ew", padx=28, pady=(5, 14))

        self._field_label("Categoria", 6)
        self.category_menu = ctk.CTkOptionMenu(
            self,
            variable=self.category,
            values=list(CATEGORIES[initial_kind]),
            height=42,
            fg_color=COLORS["surface_alt"],
            button_color=COLORS["blue"],
            button_hover_color="#3D77E8",
            text_color=COLORS["text"],
        )
        self.category_menu.grid(row=7, column=0, sticky="ew", padx=28, pady=(5, 14))

        self._field_label("Valor em reais", 8)
        self.amount = ctk.CTkEntry(self, placeholder_text="0,00", height=42)
        self.amount.grid(row=9, column=0, sticky="ew", padx=28, pady=(5, 14))
        if transaction:
            self.amount.insert(0, f"{transaction.amount:.2f}".replace(".", ","))

        self._field_label("Data (DD/MM/AAAA)", 10)
        self.transaction_date = ctk.CTkEntry(self, placeholder_text="31/01/2026", height=42)
        self.transaction_date.grid(row=11, column=0, sticky="ew", padx=28, pady=(5, 20))
        self.transaction_date.insert(0, ("/".join(reversed(transaction.date.split("-"))) if transaction else date.today().strftime("%d/%m/%Y")))

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=12, column=0, sticky="ew", padx=28, pady=(0, 24))
        buttons.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            buttons,
            text="Cancelar",
            command=self.destroy,
            height=42,
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["border"],
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            buttons,
            text="Salvar movimentação",
            command=self._submit,
            height=42,
            fg_color=COLORS["blue"],
            hover_color="#3D77E8",
            font=ctk.CTkFont(weight="bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.bind("<Return>", lambda _event: self._submit())
        self.after(80, self.description.focus_set)

    def _field_label(self, text: str, row: int) -> None:
        ctk.CTkLabel(
            self,
            text=text,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["muted"],
        ).grid(row=row, column=0, sticky="w", padx=28)

    def _kind_changed(self, selected: str) -> None:
        kind = INCOME if selected == "Receita" else EXPENSE
        values = list(CATEGORIES[kind])
        self.category_menu.configure(values=values)
        if self.category.get() not in values:
            self.category.set(values[0])

    def _submit(self) -> None:
        value = self.amount.get().strip()
        try:
            from src.models import parse_amount
            amount = parse_amount(value)
        except (InvalidOperation, ValueError) as exc:
            self.amount.focus_set()
            self.on_save({"error": str(exc) or "Informe um valor numérico válido."})
            return
        raw_date = self.transaction_date.get().strip()
        try:
            parsed_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
        except ValueError:
            self.transaction_date.focus_set()
            self.on_save({"error": "Informe uma data válida no formato DD/MM/AAAA."})
            return
        payload = {
            "description": self.description.get(),
            "kind": INCOME if self.kind.get() == "Receita" else EXPENSE,
            "category": self.category.get(),
            "amount": amount,
            "date": parsed_date.isoformat(),
        }
        if self.on_save(payload):
            self.destroy()

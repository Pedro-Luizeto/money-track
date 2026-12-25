"""Janela principal e telas do MoneyTrack."""

from datetime import date
from decimal import Decimal
import csv
import json
from pathlib import Path
from tkinter import filedialog
import tkinter.messagebox as messagebox

import customtkinter as ctk

from src.interface.charts import ChartPanel
from src.interface.styles import COLORS, date_br, kind_label, money
from src.interface.transaction_dialog import TransactionDialog
from src.models import CATEGORIES, EXPENSE, INCOME, ValidationError
from src.reports.report_service import ReportService
from src.services.budget_service import BudgetService
from src.storage.json_repository import StorageError


class MoneyTrackApp(ctk.CTk):
    def __init__(self, finance) -> None:
        super().__init__()
        self.finance = finance
        self.budgets = BudgetService(Path(__file__).resolve().parents[2] / "data" / "budgets.json")
        try:
            self.budgets.load()
        except ValueError as exc:
            messagebox.showerror("Orçamentos indisponíveis", str(exc), parent=self)
        self.current_page = "Dashboard"
        today = date.today()
        self.dashboard_year, self.dashboard_month = today.year, today.month
        self.title("MoneyTrack | Controle financeiro pessoal")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = min(1420, screen_width - 40)
        window_height = min(900, screen_height - 80)
        self.geometry(f"{window_width}x{window_height}")
        self.minsize(min(1080, window_width), min(600, window_height))
        self.configure(fg_color=COLORS["background"])
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self.main_area = ctk.CTkFrame(self, fg_color=COLORS["background"], corner_radius=0)
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)
        self.nav_to("Dashboard")

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=235, fg_color=COLORS["sidebar"], corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            sidebar,
            text="◈  MoneyTrack",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(28, 2))
        ctk.CTkLabel(
            sidebar,
            text="FINANÇAS PESSOAIS",
            font=ctk.CTkFont(size=9, weight="bold"),
            text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", padx=27, pady=(0, 35))
        ctk.CTkLabel(
            sidebar,
            text="MENU",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=COLORS["muted"],
        ).grid(row=2, column=0, sticky="w", padx=25, pady=(0, 8))

        self.nav_buttons = {}
        for row, (page, icon, label) in enumerate(
            [
                ("Dashboard", "⌂", "Visão geral"),
                ("Movimentações", "▤", "Movimentações"),
                ("Relatórios", "▥", "Relatórios"),
            ],
            start=3,
        ):
            button = ctk.CTkButton(
                sidebar,
                text=f"{icon}   {label}",
                anchor="w",
                height=44,
                corner_radius=10,
                fg_color="transparent",
                hover_color=COLORS["surface_alt"],
                text_color=COLORS["muted"],
                font=ctk.CTkFont(size=13),
                command=lambda selected=page: self.nav_to(selected),
            )
            button.grid(row=row, column=0, sticky="ew", padx=14, pady=3)
            self.nav_buttons[page] = button

        ctk.CTkFrame(sidebar, fg_color=COLORS["border"], height=1).grid(
            row=6, column=0, sticky="ew", padx=22, pady=(26, 20)
        )
        ctk.CTkLabel(
            sidebar,
            text="Seu dinheiro, com clareza.",
            font=ctk.CTkFont(size=11),
            text_color=COLORS["muted"],
        ).grid(row=7, column=0, sticky="w", padx=24)
        ctk.CTkLabel(
            sidebar,
            text="Dados salvos neste dispositivo",
            font=ctk.CTkFont(size=10),
            text_color=COLORS["muted"],
        ).grid(row=8, column=0, sticky="w", padx=24, pady=(3, 20))

    def nav_to(self, page: str) -> None:
        self.current_page = page
        for name, button in self.nav_buttons.items():
            button.configure(
                fg_color=COLORS["surface_alt"] if name == page else "transparent",
                text_color=COLORS["text"] if name == page else COLORS["muted"],
            )
        self._render_page()

    def _render_page(self) -> None:
        for child in self.main_area.winfo_children():
            child.destroy()

        header = ctk.CTkFrame(self.main_area, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=32, pady=(24, 10))
        header.grid_columnconfigure(0, weight=1)
        titles = {
            "Dashboard": ("Visão geral", "Acompanhe suas finanças em um só lugar."),
            "Movimentações": ("Movimentações", "Consulte, filtre e organize seus lançamentos."),
            "Relatórios": ("Relatórios mensais", "Entenda como suas finanças evoluem ao longo do tempo."),
        }
        title, subtitle = titles[self.current_page]
        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=27, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=subtitle,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))
        ctk.CTkButton(
            header,
            text="+  Nova movimentação",
            command=self.open_transaction_dialog,
            width=190,
            height=42,
            corner_radius=10,
            fg_color=COLORS["blue"],
            hover_color="#3D77E8",
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=1, rowspan=2, sticky="e")
        ctk.CTkButton(header, text="Backup", width=76, height=36, command=self.backup_data,
                      fg_color=COLORS["surface_alt"], hover_color=COLORS["border"]).grid(row=0, column=2, rowspan=2, padx=(8, 0))
        ctk.CTkButton(header, text="Restaurar", width=86, height=36, command=self.restore_data,
                      fg_color=COLORS["surface_alt"], hover_color=COLORS["border"]).grid(row=0, column=3, rowspan=2, padx=(8, 0))

        self.page = ctk.CTkScrollableFrame(
            self.main_area,
            fg_color="transparent",
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["muted"],
        )
        self.page.grid(row=1, column=0, sticky="nsew", padx=26, pady=(4, 18))
        self.page.grid_columnconfigure(0, weight=1)
        if self.current_page == "Dashboard":
            self._render_dashboard()
        elif self.current_page == "Movimentações":
            self._render_history()
        else:
            self._render_reports()

    def _metric_card(self, parent, title: str, value: str, caption: str, color: str, column: int):
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["surface"],
            corner_radius=15,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.grid(row=0, column=column, sticky="nsew", padx=6)
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["muted"],
        ).grid(row=0, column=0, sticky="w", padx=17, pady=(15, 7))
        ctk.CTkLabel(
            card,
            text=value,
            font=ctk.CTkFont(size=21, weight="bold"),
            text_color=color,
        ).grid(row=1, column=0, sticky="w", padx=17)
        ctk.CTkLabel(
            card,
            text=caption,
            font=ctk.CTkFont(size=10),
            text_color=COLORS["muted"],
        ).grid(row=2, column=0, sticky="w", padx=17, pady=(4, 15))
        return card

    def _render_dashboard(self) -> None:
        reports = ReportService(self.finance.transactions)
        period = ctk.CTkFrame(self.page, fg_color=COLORS["surface"], corner_radius=12, border_width=1, border_color=COLORS["border"])
        period.grid(row=0, column=0, sticky="ew", padx=6, pady=(2, 12))
        ctk.CTkLabel(period, text="Período", text_color=COLORS["muted"]).pack(side="left", padx=(14, 8), pady=10)
        ctk.CTkButton(period, text="‹", width=34, command=lambda: self._shift_dashboard_month(-1)).pack(side="left", padx=3, pady=8)
        self.dashboard_period_label = ctk.CTkLabel(period, text="", width=120, text_color=COLORS["text"], font=ctk.CTkFont(weight="bold"))
        self.dashboard_period_label.pack(side="left", padx=4)
        ctk.CTkButton(period, text="›", width=34, command=lambda: self._shift_dashboard_month(1)).pack(side="left", padx=3, pady=8)
        self.dashboard_period_label.configure(text=f"{self.dashboard_month:02d}/{self.dashboard_year}")
        cards = ctk.CTkFrame(self.page, fg_color="transparent")
        cards.grid(row=1, column=0, sticky="ew", pady=(2, 16))
        for column in range(4):
            cards.grid_columnconfigure(column, weight=1, uniform="metric")
        summary = reports.month_summary(self.dashboard_year, self.dashboard_month)
        previous_year, previous_month = self._previous_month(self.dashboard_year, self.dashboard_month)
        previous = reports.month_summary(previous_year, previous_month)
        self._metric_card(cards, "SALDO DO MÊS", money(summary["balance"]), self._change_caption(summary["balance"], previous["balance"]), COLORS["text"], 0)
        self._metric_card(
            cards, "RECEITAS DO MÊS", money(summary["income"]), self._change_caption(summary["income"], previous["income"]), COLORS["green"], 1
        )
        self._metric_card(
            cards, "DESPESAS DO MÊS", money(summary["expense"]), self._change_caption(summary["expense"], previous["expense"]), COLORS["red"], 2
        )
        self._metric_card(
            cards, "MOVIMENTAÇÕES", str(summary["transactions"]), "No período selecionado", COLORS["blue"], 3
        )

        today = date(self.dashboard_year, self.dashboard_month, 1)
        charts = ctk.CTkFrame(self.page, fg_color="transparent")
        charts.grid(row=2, column=0, sticky="ew")
        charts.grid_columnconfigure((0, 1), weight=1, uniform="charts")
        comparison = ChartPanel(charts, "Receitas x despesas", "Comparativo dos últimos seis meses")
        comparison.frame.grid(row=0, column=0, sticky="nsew", padx=6, pady=4)
        comparison.show_monthly_comparison(reports.monthly_series(today.year, today.month))
        categories = ChartPanel(charts, "Despesas por categoria", "Distribuição do mês atual")
        categories.frame.grid(row=0, column=1, sticky="nsew", padx=6, pady=4)
        categories.show_expense_categories(summary["categories"])

        self._section_heading(self.page, "Movimentações do mês", row=3, subtitle="Atividade mais recente no período selecionado")
        panel = ctk.CTkFrame(
            self.page,
            fg_color=COLORS["surface"],
            corner_radius=15,
            border_width=1,
            border_color=COLORS["border"],
        )
        panel.grid(row=4, column=0, sticky="ew", padx=6, pady=(0, 8))
        latest = self.finance.list_transactions(month=today.month, year=today.year)[:6]
        if not latest:
            ctk.CTkLabel(
                panel,
                text="Ainda não há movimentações. Use “Nova movimentação” para começar.",
                text_color=COLORS["muted"],
                font=ctk.CTkFont(size=12),
            ).pack(anchor="w", padx=20, pady=24)
        else:
            for index, item in enumerate(latest):
                self._transaction_summary_row(panel, item, index)

    def _shift_dashboard_month(self, offset: int) -> None:
        serial = self.dashboard_year * 12 + self.dashboard_month - 1 + offset
        self.dashboard_year, month0 = divmod(serial, 12)
        self.dashboard_month = month0 + 1
        self._render_page()

    @staticmethod
    def _previous_month(year: int, month: int) -> tuple[int, int]:
        return (year - 1, 12) if month == 1 else (year, month - 1)

    @staticmethod
    def _change_caption(current: Decimal, previous: Decimal) -> str:
        if previous == 0:
            return "Novo neste mês" if current else "Sem variação vs mês anterior"
        change = (current - previous) / abs(previous) * Decimal("100")
        arrow = "↑" if change > 0 else "↓" if change < 0 else "→"
        return f"{arrow} {abs(change):.1f}% vs mês anterior"

    def _section_heading(self, parent, text: str, row: int, subtitle: str = "") -> None:
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.grid(row=row, column=0, sticky="ew", padx=6, pady=(12, 8))
        ctk.CTkLabel(
            wrapper,
            text=text,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"],
        ).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(
                wrapper,
                text=subtitle,
                font=ctk.CTkFont(size=11),
                text_color=COLORS["muted"],
            ).pack(anchor="w", pady=(2, 0))

    def _transaction_summary_row(self, parent, item, index: int) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(9, 8))
        row.grid_columnconfigure(1, weight=1)
        dot_color = COLORS["green"] if item.kind == INCOME else COLORS["red"]
        ctk.CTkLabel(row, text="●", text_color=dot_color, font=ctk.CTkFont(size=12)).grid(
            row=0, column=0, padx=(1, 12)
        )
        name_area = ctk.CTkFrame(row, fg_color="transparent")
        name_area.grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(
            name_area, text=item.description, font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text"]
        ).pack(anchor="w")
        ctk.CTkLabel(
            name_area, text=f"{item.category}  ·  {date_br(item.date)}",
            font=ctk.CTkFont(size=10), text_color=COLORS["muted"]
        ).pack(anchor="w", pady=(2, 0))
        prefix = "+" if item.kind == INCOME else "−"
        ctk.CTkLabel(
            row, text=f"{prefix} {money(item.amount)}",
            font=ctk.CTkFont(size=12, weight="bold"), text_color=dot_color
        ).grid(row=0, column=2, sticky="e", padx=4)
        if index < 5:
            ctk.CTkFrame(parent, fg_color=COLORS["border"], height=1).pack(fill="x", padx=18)

    def _render_history(self) -> None:
        filter_panel = ctk.CTkFrame(
            self.page,
            fg_color=COLORS["surface"],
            corner_radius=15,
            border_width=1,
            border_color=COLORS["border"],
        )
        filter_panel.grid(row=0, column=0, sticky="ew", padx=6, pady=(2, 12))
        options = ctk.CTkFrame(filter_panel, fg_color="transparent")
        options.pack(fill="x", padx=16, pady=15)
        options.grid_columnconfigure(4, weight=1)
        self.filter_kind = ctk.StringVar(value="Todos")
        self.filter_category = ctk.StringVar(value="Todas")
        self.filter_month = ctk.StringVar(value="Todos")
        self.filter_year = ctk.StringVar(value="Todos")
        self.filter_search = ctk.StringVar(value="")
        self._filter_combo(options, "Tipo", self.filter_kind, ["Todos", "Receitas", "Despesas"], 0, 110)
        all_categories = ["Todas", *CATEGORIES[INCOME], *[name for name in CATEGORIES[EXPENSE] if name not in CATEGORIES[INCOME]]]
        self._filter_combo(options, "Categoria", self.filter_category, all_categories, 1, 150)
        self._filter_combo(options, "Mês", self.filter_month, ["Todos", *[f"{i:02d}" for i in range(1, 13)]], 2, 95)
        self._filter_combo(options, "Ano", self.filter_year, self._year_options(), 3, 105)
        search_area = ctk.CTkFrame(options, fg_color="transparent")
        search_area.grid(row=0, column=4, sticky="ew", padx=5)
        search_area.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(search_area, text="Descrição", font=ctk.CTkFont(size=10), text_color=COLORS["muted"]).pack(anchor="w", pady=(0, 4))
        search = ctk.CTkEntry(
            search_area, textvariable=self.filter_search, placeholder_text="Buscar movimentação...",
            height=36, fg_color=COLORS["surface_alt"], border_color=COLORS["border"]
        )
        search.pack(fill="x")
        search.bind("<Return>", lambda _event: self._apply_history_filters())
        ctk.CTkButton(
            options, text="Filtrar", width=92, height=38, command=self._apply_history_filters,
            fg_color=COLORS["blue"], hover_color="#3D77E8"
        ).grid(row=0, column=5, sticky="e", padx=(10, 0), pady=(17, 0))
        ctk.CTkButton(options, text="Limpar", width=76, height=38, command=self._clear_history_filters,
                      fg_color=COLORS["surface_alt"], hover_color=COLORS["border"]).grid(row=0, column=6, padx=(6, 0), pady=(17, 0))
        ctk.CTkButton(options, text="Exportar CSV", width=105, height=38, command=self.export_csv,
                      fg_color=COLORS["surface_alt"], hover_color=COLORS["border"]).grid(row=0, column=7, padx=(6, 0), pady=(17, 0))

        self.history_results = ctk.CTkFrame(self.page, fg_color="transparent")
        self.history_results.grid(row=1, column=0, sticky="ew", padx=6)
        self._apply_history_filters()

    def _clear_history_filters(self) -> None:
        self.filter_kind.set("Todos")
        self.filter_category.set("Todas")
        self.filter_month.set("Todos")
        self.filter_year.set("Todos")
        self.filter_search.set("")
        self._apply_history_filters()

    def export_csv(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, title="Exportar movimentações", defaultextension=".csv",
                                            filetypes=[("Arquivo CSV", "*.csv")], initialfile="moneytrack_movimentacoes.csv")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file, delimiter=";")
                writer.writerow(["Descrição", "Tipo", "Categoria", "Valor (R$)", "Data"])
                for item in self.finance.list_transactions():
                    writer.writerow([item.description, kind_label(item.kind), item.category, str(item.amount).replace(".", ","), date_br(item.date)])
        except OSError as exc:
            messagebox.showerror("Falha na exportação", f"Não foi possível gravar o CSV.\n{exc}", parent=self)
            return
        self._show_toast("CSV exportado com sucesso.")

    def backup_data(self) -> None:
        path = filedialog.asksaveasfilename(parent=self, title="Criar cópia de segurança", defaultextension=".json",
                                            filetypes=[("Arquivo JSON", "*.json")], initialfile="moneytrack_backup.json")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                json.dump([item.to_dict() for item in self.finance.transactions], file, ensure_ascii=False, indent=2)
        except OSError as exc:
            messagebox.showerror("Falha no backup", str(exc), parent=self)
            return
        self._show_toast("Cópia de segurança criada.")

    def restore_data(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="Restaurar cópia de segurança",
                                          filetypes=[("Arquivo JSON", "*.json")])
        if not path:
            return
        if not messagebox.askyesno("Confirmar restauração", "A restauração substituirá as movimentações atuais. Deseja continuar?", parent=self):
            return
        try:
            from src.storage.json_repository import JsonRepository
            restored = JsonRepository(Path(path)).load()
            self.finance.repository.save(restored)
            self.finance.transactions = restored
        except Exception as exc:
            messagebox.showerror("Falha na restauração", f"A cópia não foi aplicada.\n{exc}", parent=self)
            return
        self._render_page()
        self._show_toast("Dados restaurados com sucesso.")

    def _filter_combo(self, parent, label, variable, values, column, width) -> None:
        area = ctk.CTkFrame(parent, fg_color="transparent")
        area.grid(row=0, column=column, sticky="w", padx=5)
        ctk.CTkLabel(area, text=label, font=ctk.CTkFont(size=10), text_color=COLORS["muted"]).pack(anchor="w", pady=(0, 4))
        ctk.CTkOptionMenu(
            area, variable=variable, values=values, width=width, height=36,
            fg_color=COLORS["surface_alt"], button_color=COLORS["blue"],
            button_hover_color="#3D77E8", text_color=COLORS["text"], font=ctk.CTkFont(size=11)
        ).pack()

    def _year_options(self) -> list[str]:
        current_year = date.today().year
        years = {int(item.date[:4]) for item in self.finance.transactions}
        years.update(range(current_year - 4, current_year + 1))
        return ["Todos", *[str(year) for year in sorted(years, reverse=True)]]

    def _apply_history_filters(self) -> None:
        if not hasattr(self, "history_results") or not self.history_results.winfo_exists():
            return
        for child in self.history_results.winfo_children():
            child.destroy()
        kind = {"Receitas": INCOME, "Despesas": EXPENSE}.get(self.filter_kind.get())
        category = self.filter_category.get()
        month = int(self.filter_month.get()) if self.filter_month.get() != "Todos" else None
        year = int(self.filter_year.get()) if self.filter_year.get() != "Todos" else None
        found = self.finance.list_transactions(
            kind=kind,
            category=None if category == "Todas" else category,
            month=month,
            year=year,
            search=self.filter_search.get(),
        )
        title = ctk.CTkFrame(self.history_results, fg_color="transparent")
        title.pack(fill="x", pady=(3, 9))
        ctk.CTkLabel(
            title, text=f"Movimentações ({len(found)})",
            font=ctk.CTkFont(size=16, weight="bold"), text_color=COLORS["text"]
        ).pack(side="left")
        if not found:
            panel = ctk.CTkFrame(
                self.history_results, fg_color=COLORS["surface"], corner_radius=14,
                border_width=1, border_color=COLORS["border"]
            )
            panel.pack(fill="x", pady=4)
            ctk.CTkLabel(panel, text="Nenhum resultado para os filtros selecionados.", text_color=COLORS["muted"]).pack(padx=20, pady=25)
            return

        table = ctk.CTkFrame(
            self.history_results, fg_color=COLORS["surface"], corner_radius=14,
            border_width=1, border_color=COLORS["border"]
        )
        table.pack(fill="x", pady=3)
        columns = [("Descrição", 0, 3), ("Tipo", 1, 1), ("Categoria", 2, 2), ("Valor", 3, 2), ("Data", 4, 1), ("Ações", 5, 2)]
        for text, column, weight in columns:
            table.grid_columnconfigure(column, weight=weight, uniform=f"history_{column}")
            ctk.CTkLabel(
                table, text=text.upper(), font=ctk.CTkFont(size=9, weight="bold"),
                text_color=COLORS["muted"], anchor="w"
            ).grid(row=0, column=column, sticky="ew", padx=12, pady=(15, 10))
        for row_index, item in enumerate(found, start=1):
            kind_color = COLORS["green"] if item.kind == INCOME else COLORS["red"]
            ctk.CTkLabel(
                table, text=item.description, text_color=COLORS["text"],
                font=ctk.CTkFont(size=11), anchor="w"
            ).grid(row=row_index, column=0, sticky="ew", padx=12, pady=12)
            ctk.CTkLabel(
                table, text=kind_label(item.kind), text_color=kind_color,
                font=ctk.CTkFont(size=10, weight="bold"), anchor="w"
            ).grid(row=row_index, column=1, sticky="ew", padx=12, pady=12)
            ctk.CTkLabel(
                table, text=item.category, text_color=COLORS["muted"],
                font=ctk.CTkFont(size=10), anchor="w"
            ).grid(row=row_index, column=2, sticky="ew", padx=12, pady=12)
            prefix = "+" if item.kind == INCOME else "−"
            ctk.CTkLabel(
                table, text=f"{prefix} {money(item.amount)}", text_color=kind_color,
                font=ctk.CTkFont(size=10, weight="bold"), anchor="w"
            ).grid(row=row_index, column=3, sticky="ew", padx=12, pady=12)
            ctk.CTkLabel(
                table, text=date_br(item.date), text_color=COLORS["muted"],
                font=ctk.CTkFont(size=10), anchor="w"
            ).grid(row=row_index, column=4, sticky="ew", padx=12, pady=12)
            actions = ctk.CTkFrame(table, fg_color="transparent")
            actions.grid(row=row_index, column=5, sticky="w", padx=8, pady=7)
            ctk.CTkButton(
                actions, text="Editar", width=58, height=29, corner_radius=7,
                fg_color=COLORS["surface_alt"], hover_color=COLORS["border"],
                font=ctk.CTkFont(size=10), command=lambda item_id=item.id: self.open_transaction_dialog(item_id)
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                actions, text="Excluir", width=60, height=29, corner_radius=7,
                fg_color="#3B202B", hover_color="#5A2937", text_color="#FFB1BA",
                font=ctk.CTkFont(size=10), command=lambda item_id=item.id: self.delete_transaction(item_id)
            ).pack(side="left", padx=2)
    def _render_reports(self) -> None:
        today = date.today()
        controls = ctk.CTkFrame(
            self.page, fg_color=COLORS["surface"], corner_radius=14,
            border_width=1, border_color=COLORS["border"]
        )
        controls.grid(row=0, column=0, sticky="ew", padx=6, pady=(2, 14))
        ctk.CTkLabel(
            controls, text="Período do relatório", font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text"]
        ).pack(side="left", padx=(17, 12), pady=14)
        month_var = ctk.StringVar(value=f"{today.month:02d}")
        year_var = ctk.StringVar(value=str(today.year))
        ctk.CTkOptionMenu(
            controls, variable=month_var, values=[f"{i:02d}" for i in range(1, 13)],
            width=115, height=36, fg_color=COLORS["surface_alt"], button_color=COLORS["blue"]
        ).pack(side="left", padx=5)
        ctk.CTkOptionMenu(
            controls, variable=year_var, values=self._year_options()[1:],
            width=110, height=36, fg_color=COLORS["surface_alt"], button_color=COLORS["blue"]
        ).pack(side="left", padx=5)
        ctk.CTkButton(
            controls, text="Atualizar relatório", height=36, width=150,
            command=lambda: self._refresh_report(int(year_var.get()), int(month_var.get())),
            fg_color=COLORS["blue"], hover_color="#3D77E8"
        ).pack(side="left", padx=(10, 12))
        self.report_area = ctk.CTkFrame(self.page, fg_color="transparent")
        self.report_area.grid(row=1, column=0, sticky="ew")
        self._refresh_report(today.year, today.month)

    def _refresh_report(self, year: int, month: int) -> None:
        if not hasattr(self, "report_area") or not self.report_area.winfo_exists():
            return
        for child in self.report_area.winfo_children():
            child.destroy()
        service = ReportService(self.finance.transactions)
        summary = service.month_summary(year, month)
        cards = ctk.CTkFrame(self.report_area, fg_color="transparent")
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for column in range(4):
            cards.grid_columnconfigure(column, weight=1, uniform="report_metric")
        month_name = [
            "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
            "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
        ][month - 1]
        self._metric_card(cards, "RECEITAS DO MÊS", money(summary["income"]), month_name, COLORS["green"], 0)
        self._metric_card(cards, "DESPESAS DO MÊS", money(summary["expense"]), month_name, COLORS["red"], 1)
        self._metric_card(cards, "SALDO MENSAL", money(summary["balance"]), f"{summary['transactions']} movimentações", COLORS["text"], 2)
        top = summary["top_category"]
        top_text = f"{top} · {money(summary['top_category_amount'])}" if top else "Sem despesas"
        self._metric_card(cards, "MAIOR CATEGORIA DE GASTO", top_text, "No período selecionado", COLORS["purple"], 3)

        charts = ctk.CTkFrame(self.report_area, fg_color="transparent")
        charts.grid(row=1, column=0, sticky="ew")
        charts.grid_columnconfigure((0, 1), weight=1, uniform="report_charts")
        activity = ChartPanel(charts, f"Movimentações em {month_name}", "Valores registrados por dia")
        activity.frame.grid(row=0, column=0, sticky="nsew", padx=6, pady=4)
        activity.show_daily_activity(service.daily_series(year, month))
        comparison = ChartPanel(charts, "Comparação entre meses", "Receitas e despesas dos últimos seis meses")
        comparison.frame.grid(row=0, column=1, sticky="nsew", padx=6, pady=4)
        comparison.show_monthly_comparison(service.monthly_series(year, month))

        budget_panel = ctk.CTkFrame(self.report_area, fg_color=COLORS["surface"], corner_radius=15,
                                    border_width=1, border_color=COLORS["border"])
        budget_panel.grid(row=2, column=0, sticky="ew", padx=6, pady=(12, 6))
        budget_panel.grid_columnconfigure(0, weight=1)
        topbar = ctk.CTkFrame(budget_panel, fg_color="transparent")
        topbar.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(topbar, text="Orçamentos por categoria", text_color=COLORS["text"],
                     font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        ctk.CTkButton(topbar, text="+ Adicionar orçamento", width=155, height=32,
                      command=lambda: self._budget_editor(year, month), fg_color=COLORS["blue"]).pack(side="right")
        budgets = self.budgets.for_month(year, month)
        if not budgets:
            ctk.CTkLabel(budget_panel, text="Defina um limite para acompanhar seus gastos por categoria.",
                         text_color=COLORS["muted"]).pack(anchor="w", padx=16, pady=(4, 16))
        for category, limit in sorted(budgets.items()):
            spent = summary["categories"].get(category, Decimal("0"))
            ratio = spent / limit if limit else Decimal("0")
            exceeded = spent > limit
            row = ctk.CTkFrame(budget_panel, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=6)
            row.grid_columnconfigure(0, weight=1)
            status = f"Limite excedido por {money(spent-limit)}" if exceeded else f"Restante: {money(limit-spent)}"
            ctk.CTkLabel(row, text=f"{category}  ·  {money(spent)} de {money(limit)}", text_color=COLORS["text"],
                         font=ctk.CTkFont(size=11, weight="bold")).grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(row, text=status, text_color=COLORS["red"] if exceeded else COLORS["muted"],
                         font=ctk.CTkFont(size=10)).grid(row=1, column=0, sticky="w", pady=(2, 4))
            bar = ctk.CTkProgressBar(row, height=8, progress_color=COLORS["red"] if exceeded else COLORS["green"])
            bar.grid(row=2, column=0, sticky="ew", padx=(0, 10), pady=(2, 8))
            bar.set(min(1, float(ratio)))
            ctk.CTkButton(row, text="Editar", width=58, height=28,
                          command=lambda cat=category, val=limit: self._budget_editor(year, month, cat, val)).grid(row=0, column=1, rowspan=2, padx=4)
            ctk.CTkButton(row, text="Excluir", width=58, height=28, fg_color="#3B202B", text_color="#FFB1BA",
                          command=lambda cat=category: self._delete_budget(year, month, cat)).grid(row=0, column=2, rowspan=2)

    def _budget_editor(self, year: int, month: int, category: str | None = None, amount: Decimal | None = None) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title("Orçamento mensal")
        dialog.geometry("390x250")
        dialog.resizable(False, False)
        dialog.configure(fg_color=COLORS["background"])
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=f"Orçamento · {month:02d}/{year}", font=ctk.CTkFont(size=19, weight="bold"),
                     text_color=COLORS["text"]).pack(anchor="w", padx=22, pady=(20, 12))
        category_var = ctk.StringVar(value=category or CATEGORIES[EXPENSE][0])
        menu = ctk.CTkOptionMenu(dialog, variable=category_var, values=list(CATEGORIES[EXPENSE]), width=340,
                                 fg_color=COLORS["surface_alt"], button_color=COLORS["blue"])
        menu.pack(padx=22, pady=6)
        if category:
            menu.configure(state="disabled")
        amount_entry = ctk.CTkEntry(dialog, placeholder_text="Limite mensal, ex.: 1.200,00", width=340)
        amount_entry.pack(padx=22, pady=6)
        if amount is not None:
            amount_entry.insert(0, str(amount).replace(".", ","))
        def save_budget() -> None:
            try:
                self.budgets.set(year, month, category_var.get(), amount_entry.get())
            except (ValidationError, OSError) as exc:
                messagebox.showerror("Orçamento inválido", str(exc), parent=dialog)
                return
            dialog.destroy()
            self._refresh_report(year, month)
        ctk.CTkButton(dialog, text="Salvar orçamento", command=save_budget, width=340,
                      fg_color=COLORS["blue"]).pack(padx=22, pady=(10, 16))

    def _delete_budget(self, year: int, month: int, category: str) -> None:
        if not messagebox.askyesno("Excluir orçamento", f"Remover o orçamento de {category}?", parent=self):
            return
        try:
            self.budgets.delete(year, month, category)
        except OSError as exc:
            messagebox.showerror("Falha ao excluir orçamento", str(exc), parent=self)
            return
        self._refresh_report(year, month)

    def open_transaction_dialog(self, transaction_id: str | None = None) -> None:
        try:
            transaction = self.finance.get(transaction_id) if transaction_id else None
        except ValidationError as exc:
            messagebox.showerror("Movimentação indisponível", str(exc), parent=self)
            return

        def save(payload: dict) -> bool:
            if "error" in payload:
                messagebox.showerror("Verifique os dados", payload["error"], parent=dialog)
                return False
            try:
                if transaction:
                    self.finance.update(transaction.id, **{
                        "description": payload["description"],
                        "kind": payload["kind"],
                        "category": payload["category"],
                        "amount": payload["amount"],
                        "transaction_date": payload["date"],
                    })
                    success = "Movimentação atualizada com sucesso."
                else:
                    self.finance.add(
                        payload["description"], payload["kind"], payload["category"],
                        payload["amount"], payload["date"]
                    )
                    success = "Movimentação adicionada com sucesso."
            except (ValidationError, StorageError) as exc:
                messagebox.showerror("Não foi possível salvar", str(exc), parent=dialog)
                return False
            self._render_page()
            self._show_toast(success)
            return True

        dialog = TransactionDialog(self, save, transaction)

    def delete_transaction(self, transaction_id: str) -> None:
        if not messagebox.askyesno(
            "Excluir movimentação",
            "Tem certeza de que deseja excluir esta movimentação? Esta ação não pode ser desfeita.",
            parent=self,
        ):
            return
        try:
            self.finance.delete(transaction_id)
        except (ValidationError, StorageError) as exc:
            messagebox.showerror("Não foi possível excluir", str(exc), parent=self)
            return
        self._render_page()
        self._show_toast("Movimentação excluída.")

    def _show_toast(self, text: str) -> None:
        if hasattr(self, "_toast") and self._toast.winfo_exists():
            self._toast.destroy()
        self._toast = ctk.CTkLabel(
            self, text=text, fg_color=COLORS["surface_alt"], text_color=COLORS["text"],
            corner_radius=9, padx=17, pady=10, font=ctk.CTkFont(size=11, weight="bold")
        )
        self._toast.place(relx=0.985, rely=0.975, anchor="se")
        self.after(2800, lambda: self._toast.destroy() if self._toast.winfo_exists() else None)

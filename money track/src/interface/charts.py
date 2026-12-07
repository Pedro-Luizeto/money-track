"""Gráficos Matplotlib integrados ao CustomTkinter."""

from decimal import Decimal
import os
from pathlib import Path

_cache_dir = Path(__file__).resolve().parents[2] / "data" / ".matplotlib"
try:
    _cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(_cache_dir))
except OSError:
    pass

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from src.interface.styles import COLORS, money


class ChartPanel:
    def __init__(self, parent, title: str, subtitle: str = "") -> None:
        import customtkinter as ctk

        self.frame = ctk.CTkFrame(
            parent,
            fg_color=COLORS["surface"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self.frame,
            text=title,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 2))
        if subtitle:
            ctk.CTkLabel(
                self.frame,
                text=subtitle,
                font=ctk.CTkFont(size=11),
                text_color=COLORS["muted"],
            ).grid(row=1, column=0, sticky="w", padx=18)
        self.chart_host = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.chart_host.grid(row=2, column=0, sticky="nsew", padx=8, pady=(6, 12))
        self.frame.grid_rowconfigure(2, weight=1)
        self.canvas = None

    def _axes(self, height: float = 2.7):
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
            self.canvas = None
        figure = Figure(figsize=(5.8, height), dpi=100, facecolor=COLORS["surface"])
        axes = figure.add_subplot(111)
        axes.set_facecolor(COLORS["surface"])
        axes.tick_params(colors=COLORS["muted"], labelsize=8)
        for spine in axes.spines.values():
            spine.set_visible(False)
        axes.grid(axis="y", color=COLORS["border"], linewidth=0.7, alpha=0.7)
        axes.set_axisbelow(True)
        figure.tight_layout(pad=1.8)
        self.canvas = FigureCanvasTkAgg(figure, master=self.chart_host)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        return axes

    def show_monthly_comparison(self, series: list[dict]) -> None:
        axes = self._axes()
        if not any(item["income"] or item["expense"] for item in series):
            axes.text(
                0.5,
                0.5,
                "Sem movimentações para comparar",
                color=COLORS["muted"],
                ha="center",
                va="center",
                transform=axes.transAxes,
                fontsize=10,
            )
            axes.set_axis_off()
            self.canvas.draw_idle()
            return
        labels = [item["label"] for item in series]
        incomes = [float(item["income"]) for item in series]
        expenses = [float(item["expense"]) for item in series]
        positions = list(range(len(labels)))
        width = 0.34
        axes.bar(
            [position - width / 2 for position in positions],
            incomes,
            width,
            color=COLORS["green"],
            label="Receitas",
            zorder=3,
            linewidth=0,
        )
        axes.bar(
            [position + width / 2 for position in positions],
            expenses,
            width,
            color=COLORS["red"],
            label="Despesas",
            zorder=3,
            linewidth=0,
        )
        axes.set_xticks(positions, labels)
        axes.set_ylabel("Valor em R$", color=COLORS["muted"], fontsize=8)
        axes.legend(
            frameon=False,
            labelcolor=COLORS["muted"],
            fontsize=8,
            loc="upper left",
        )
        axes.margins(x=0.08)
        self.canvas.draw_idle()

    def show_expense_categories(self, categories: dict[str, Decimal]) -> None:
        axes = self._axes(height=2.8)
        if not categories or sum(categories.values(), Decimal("0")) <= 0:
            axes.clear()
            axes.set_facecolor(COLORS["surface"])
            axes.text(
                0.5,
                0.5,
                "Sem despesas para exibir",
                color=COLORS["muted"],
                ha="center",
                va="center",
                transform=axes.transAxes,
                fontsize=10,
            )
            axes.set_axis_off()
            self.canvas.draw_idle()
            return
        labels = list(categories)
        values = [float(categories[label]) for label in labels]
        palette = [
            COLORS["blue"],
            COLORS["purple"],
            COLORS["cyan"],
            COLORS["green"],
            "#E4AC63",
            "#E583B2",
            "#7588F4",
            "#7F99AC",
        ]
        wedges, _ = axes.pie(
            values,
            colors=palette[: len(values)],
            startangle=90,
            counterclock=False,
            wedgeprops={"width": 0.34, "edgecolor": COLORS["surface"], "linewidth": 2},
        )
        axes.legend(
            wedges,
            [f"{name} · {money(categories[name])}" for name in labels],
            loc="center left",
            bbox_to_anchor=(0.93, 0.5),
            frameon=False,
            labelcolor=COLORS["muted"],
            fontsize=8,
        )
        self.canvas.draw_idle()

    def show_daily_activity(self, series: dict) -> None:
        axes = self._axes(height=3.0)
        if not series:
            axes.clear()
            axes.set_facecolor(COLORS["surface"])
            axes.text(
                0.5,
                0.5,
                "Sem movimentações neste mês",
                color=COLORS["muted"],
                ha="center",
                va="center",
                transform=axes.transAxes,
                fontsize=10,
            )
            axes.set_axis_off()
            self.canvas.draw_idle()
            return
        days = [int(day) for day in series]
        incomes = [float(series[str(day)]["income"]) for day in days]
        expenses = [float(series[str(day)]["expense"]) for day in days]
        axes.plot(days, incomes, color=COLORS["green"], linewidth=2.2, marker="o", markersize=3, label="Receitas")
        axes.plot(days, expenses, color=COLORS["red"], linewidth=2.2, marker="o", markersize=3, label="Despesas")
        axes.fill_between(days, incomes, color=COLORS["green"], alpha=0.08)
        axes.fill_between(days, expenses, color=COLORS["red"], alpha=0.08)
        axes.set_xlabel("Dia do mês", color=COLORS["muted"], fontsize=8)
        axes.legend(frameon=False, labelcolor=COLORS["muted"], fontsize=8, loc="upper left")
        self.canvas.draw_idle()

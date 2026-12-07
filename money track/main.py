"""Ponto de entrada do MoneyTrack."""

from pathlib import Path
import tkinter.messagebox as messagebox

import customtkinter as ctk

from src.interface.app import MoneyTrackApp
from src.storage.json_repository import JsonRepository, StorageError
from src.services.finance_service import FinanceService


def main() -> None:
    project_dir = Path(__file__).resolve().parent
    try:
        repository = JsonRepository(project_dir / "data" / "transactions.json")
        finance = FinanceService(repository)
        finance.load()
    except StorageError as exc:
        root = ctk.CTk()
        root.withdraw()
        messagebox.showerror("Não foi possível abrir o MoneyTrack", str(exc), parent=root)
        root.destroy()
        return

    app = MoneyTrackApp(finance)
    app.mainloop()


if __name__ == "__main__":
    main()

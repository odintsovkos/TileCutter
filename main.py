"""
main.py — точка входа приложения.
"""

import tkinter as tk

from ui import TileCutterApp


def main() -> None:
    """Создаёт окно и запускает главный цикл."""
    root = tk.Tk()
    TileCutterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

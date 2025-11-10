"""
ui.py — графический интерфейс для нарезки тайлов.
Содержит класс TileCutterApp.
"""

import os
import tkinter as tk
import tkinter.colorchooser as colorchooser
from tkinter import filedialog, messagebox
from typing import Optional, Tuple

from PIL import Image, ImageTk, ImageDraw

from cutting import slice_tiles


class TileCutterApp:
    """
    Главное окно приложения для нарезки тайлов.
    Управляет:
    - загрузкой изображения
    - отображением превью с сеткой
    - зумом (колесо мыши)
    - панорамированием (перемещение ЛКМ)
    - чтением параметров
    - вызовом бизнес-логики из cutting.py
    """

    def __init__(self, root: tk.Tk) -> None:
        """
        Создаёт интерфейс и инициализирует состояние.
        """
        self.root = root
        self.root.title("Tile Map Cutter")

        # состояние
        self.image_path: Optional[str] = None
        self.image: Optional[Image.Image] = None
        self.tk_image: Optional[ImageTk.PhotoImage] = None

        # масштабирование
        self.zoom: float = 1.0
        self.min_zoom: float = 0.25
        self.max_zoom: float = 4.0

        # цвет сетки по умолчанию
        self.grid_color: str = "#ff0000"

        # построение интерфейса
        self._build_ui()

    # ------------------------------------------------------------------ построение UI

    def _build_ui(self) -> None:
        """Создаёт и размещает виджеты."""
        # --- верхняя панель выбора файла ---
        frm_file = tk.Frame(self.root, padx=5, pady=5)
        frm_file.pack(fill="x")
        tk.Label(frm_file, text="Изображение:").pack(side="left")
        self.lbl_image = tk.Label(frm_file, text="не выбрано", fg="gray")
        self.lbl_image.pack(side="left", padx=5)
        tk.Button(frm_file, text="Выбрать...", command=self.choose_image).pack(side="right")

        # --- параметры тайлов ---
        frm_params = tk.Frame(self.root, padx=5, pady=5)
        frm_params.pack(fill="x")

        self.entry_tile_w = self._labeled_entry(frm_params, "Ширина тайла:", "32")
        self.entry_tile_h = self._labeled_entry(frm_params, "Высота тайла:", "32")
        self.entry_margin = self._labeled_entry(frm_params, "Отступ (margin):", "0")
        self.entry_spacing = self._labeled_entry(frm_params, "Промежуток (spacing):", "0")

        # обновлять превью при изменении
        for e in (self.entry_tile_w, self.entry_tile_h, self.entry_margin, self.entry_spacing):
            e.bind("<KeyRelease>", self.on_params_change)
            e.bind("<FocusOut>", self.on_params_change)

        # --- имя файлов (префикс) ---
        frm_name = tk.Frame(self.root, padx=5, pady=5)
        frm_name.pack(fill="x")
        tk.Label(frm_name, text="Имя файлов (префикс):").pack(side="left")
        self.entry_base_name = tk.Entry(frm_name, width=20)
        self.entry_base_name.insert(0, "tile")
        self.entry_base_name.pack(side="left", padx=5)

        # --- выбор цвета сетки ---
        frm_color = tk.Frame(self.root, padx=5, pady=5)
        frm_color.pack(fill="x")
        tk.Label(frm_color, text="Цвет сетки:").pack(side="left")
        self.color_button = tk.Button(
            frm_color,
            bg=self.grid_color,
            width=6,
            command=self.choose_color
        )
        self.color_button.pack(side="left", padx=5)

        # --- выбор папки вывода ---
        frm_out = tk.Frame(self.root, padx=5, pady=5)
        frm_out.pack(fill="x")
        tk.Label(frm_out, text="Папка вывода:").pack(side="left")
        self.output_dir_var = tk.StringVar(value=os.path.abspath("tiles"))
        tk.Label(frm_out, textvariable=self.output_dir_var, fg="gray").pack(side="left", padx=5)
        tk.Button(frm_out, text="Изменить...", command=self.choose_output_dir).pack(side="right")

        # --- превью (canvas со скроллами) ---
        frm_preview = tk.Frame(self.root, padx=5, pady=5)
        frm_preview.pack(fill="both", expand=True)
        tk.Label(frm_preview, text="Превью (зум колесом, перетаскивание ЛКМ):").pack(anchor="w")

        canvas_frame = tk.Frame(frm_preview)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, bg="white")
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.scroll_y = tk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.scroll_y.grid(row=0, column=1, sticky="ns")
        self.scroll_x = tk.Scrollbar(canvas_frame, orient="horizontal", command=self.canvas.xview)
        self.scroll_x.grid(row=1, column=0, sticky="we")

        self.canvas.configure(yscrollcommand=self.scroll_y.set, xscrollcommand=self.scroll_x.set)
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)

        # события мыши
        self.canvas.bind("<MouseWheel>", self.on_mousewheel)        # Windows / macOS
        self.canvas.bind("<Button-4>", self.on_mousewheel_linux)    # Linux up
        self.canvas.bind("<Button-5>", self.on_mousewheel_linux)    # Linux down

        self.canvas.bind("<ButtonPress-1>", self.on_pan_start)
        self.canvas.bind("<B1-Motion>", self.on_pan_move)

        # --- кнопка нарезки ---
        frm_actions = tk.Frame(self.root, padx=5, pady=5)
        frm_actions.pack(fill="x")
        tk.Button(frm_actions, text="Нарезать!", command=self.slice_current, bg="#4caf50", fg="white").pack(fill="x")

    def _labeled_entry(self, parent: tk.Widget, label: str, default: str = "") -> tk.Entry:
        """
        Создаёт подпись и поле ввода в одну строку.

        :param parent: родительский виджет
        :param label: текст подписи
        :param default: значение по умолчанию
        :return: созданный Entry
        """
        frm = tk.Frame(parent)
        frm.pack(fill="x", pady=2)
        tk.Label(frm, text=label, width=17, anchor="w").pack(side="left")
        entry = tk.Entry(frm, width=10)
        entry.insert(0, default)
        entry.pack(side="left")
        return entry

    # ------------------------------------------------------------------ загрузка/выбор

    def choose_image(self) -> None:
        """Выбирает изображение через диалог и загружает его."""
        path = filedialog.askopenfilename(
            title="Выберите изображение",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp;*.gif"), ("All files", "*.*")]
        )
        if not path:
            return
        self.image_path = path
        self.lbl_image.config(text=os.path.basename(path), fg="black")
        self._load_image()

    def _load_image(self) -> None:
        """Открывает изображение и сбрасывает зум."""
        try:
            self.image = Image.open(self.image_path)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось открыть изображение:\n{e}")
            return
        self.zoom = 1.0
        self._render_preview()

    def choose_output_dir(self) -> None:
        """Выбирает папку, куда будут сохраняться тайлы."""
        d = filedialog.askdirectory(title="Выберите папку для тайлов")
        if d:
            self.output_dir_var.set(d)

    def choose_color(self) -> None:
        """Открывает диалог выбора цвета сетки и обновляет превью."""
        color = colorchooser.askcolor(title="Выберите цвет сетки", initialcolor=self.grid_color)
        if color and color[1]:
            self.grid_color = color[1]
            self.color_button.config(bg=self.grid_color)
            if self.image:
                self._render_preview()

    # ------------------------------------------------------------------ параметры

    def get_params(self) -> Optional[Tuple[int, int, int, int]]:
        """
        Считывает параметры тайла и отступов из полей.

        :return: (tile_w, tile_h, margin, spacing) либо None, если что-то не так
        """
        try:
            tile_w = int(self.entry_tile_w.get())
            tile_h = int(self.entry_tile_h.get())
            margin = int(self.entry_margin.get())
            spacing = int(self.entry_spacing.get())
            if tile_w <= 0 or tile_h <= 0:
                return None
            return tile_w, tile_h, margin, spacing
        except ValueError:
            return None

    def on_params_change(self, event=None) -> None:
        """Обновляет превью, когда пользователь меняет параметры."""
        if self.image:
            self._render_preview()

    # ------------------------------------------------------------------ мышь: зум и панорамирование

    def on_mousewheel(self, event: tk.Event) -> None:
        """Масштабирование колесом мыши (Windows/macOS)."""
        if not self.image:
            return
        if event.delta > 0:
            self.zoom *= 1.1
        else:
            self.zoom /= 1.1
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._render_preview()

    def on_mousewheel_linux(self, event: tk.Event) -> None:
        """Масштабирование колесом мыши (Linux, Button-4/5)."""
        if not self.image:
            return
        if event.num == 4:
            self.zoom *= 1.1
        elif event.num == 5:
            self.zoom /= 1.1
        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))
        self._render_preview()

    def on_pan_start(self, event: tk.Event) -> None:
        """Запоминает начальную точку для перетаскивания."""
        self.canvas.scan_mark(event.x, event.y)

    def on_pan_move(self, event: tk.Event) -> None:
        """Перемещает содержимое canvas при перемещении мыши с зажатой ЛКМ."""
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    # ------------------------------------------------------------------ отрисовка

    def _render_preview(self) -> None:
        """
        Масштабирует изображение и рисует поверх сетку.
        """
        if not self.image:
            return

        orig_w, orig_h = self.image.size
        new_w = int(orig_w * self.zoom)
        new_h = int(orig_h * self.zoom)

        # NEAREST — чтобы пиксельная графика не мылась
        img = self.image.resize((new_w, new_h), Image.NEAREST)

        params = self.get_params()
        if params:
            tile_w, tile_h, margin, spacing = params
            draw = ImageDraw.Draw(img)

            y = margin
            while y + tile_h <= orig_h:
                y_scaled = int(y * self.zoom)
                draw.line((0, y_scaled, new_w, y_scaled), fill=self.grid_color, width=1)

                x = margin
                while x + tile_w <= orig_w:
                    x_scaled = int(x * self.zoom)
                    draw.line((x_scaled, 0, x_scaled, new_h), fill=self.grid_color, width=1)
                    x += tile_w + spacing

                y += tile_h + spacing

        # отрисовали — запихаиваем в canvas
        self.tk_image = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_image)
        self.canvas.config(scrollregion=(0, 0, new_w, new_h))

    # ------------------------------------------------------------------ нарезка

    def slice_current(self) -> None:
        """
        Собирает параметры и запускает нарезку.
        Показывает результат пользователю.
        """
        if not self.image_path:
            messagebox.showwarning("Нет файла", "Сначала выберите изображение.")
            return

        params = self.get_params()
        if not params:
            messagebox.showerror("Ошибка", "Проверьте параметры тайла/отступов.")
            return

        tile_w, tile_h, margin, spacing = params
        out_dir = self.output_dir_var.get()
        base_name = self.entry_base_name.get().strip() or "tile"

        try:
            count = slice_tiles(
                image_path=self.image_path,
                output_dir=out_dir,
                tile_width=tile_w,
                tile_height=tile_h,
                margin=margin,
                spacing=spacing,
                base_name=base_name,
            )
        except Exception as e:
            messagebox.showerror("Ошибка нарезки", str(e))
            return

        messagebox.showinfo("Готово", f"Вырезано {count} тайлов в:\n{out_dir}")

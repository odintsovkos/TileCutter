"""
cutting.py — модуль с бизнес-логикой нарезки тайлов.
Не зависит от tkinter и UI.
"""

from pathlib import Path
from PIL import Image


def slice_tiles(
    image_path: str | Path,
    output_dir: str | Path,
    tile_width: int,
    tile_height: int,
    margin: int = 0,
    spacing: int = 0,
    base_name: str = "tile",
) -> int:
    """
    Разрезает изображение-тайлсет на отдельные тайлы и сохраняет их в указанную папку.

    Имя файлов строится по шаблону: <base_name>_<index>.png

    :param image_path: путь к исходному изображению (png/jpg и т.п.)
    :param output_dir: папка, куда будут сохранены тайлы
    :param tile_width: ширина одного тайла в пикселях
    :param tile_height: высота одного тайла в пикселях
    :param margin: отступ от краёв тайлсета в пикселях
    :param spacing: промежуток между тайлами в пикселях
    :param base_name: базовое имя для выходных файлов (например, "grounds")
    :return: количество вырезанных тайлов
    """
    image_path = Path(image_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    img = Image.open(image_path)
    img_w, img_h = img.size

    count = 0
    y = margin
    while y + tile_height <= img_h:
        x = margin
        while x + tile_width <= img_w:
            box = (x, y, x + tile_width, y + tile_height)
            tile = img.crop(box)
            tile_path = output_dir / f"{base_name}_{count + 1}.png"
            tile.save(tile_path)
            count += 1
            x += tile_width + spacing
        y += tile_height + spacing

    return count

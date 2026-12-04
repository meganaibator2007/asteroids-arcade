"""Загрузка картинок и нарезка тайловых листов на кадры."""

from __future__ import annotations

import os
import tkinter as tk

from src import config


def asset_path(name: str) -> str:
    """Полный путь к картинке в папке ``assets`` рядом с проектом."""
    root = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    return os.path.join(root, config.ASSETS_DIR, name)


def load_image(name: str) -> tk.PhotoImage:
    """Загрузить одну PNG-картинку (с прозрачностью)."""
    return tk.PhotoImage(file=asset_path(name))


class SpriteSheet:
    """Тайловый лист: много одинаковых кадров, уложенных в одну строку.

    Например, ``ship.png`` шириной 4608 и высотой 64 — это 72 кадра
    64×64: корабль, повёрнутый на 0°, 5°, 10°, … 355°. Вместо того
    чтобы поворачивать картинку во время игры (tkinter так не умеет),
    мы заранее режем лист на кадры и просто выбираем нужный.
    """

    def __init__(self, name: str, count: int) -> None:
        """Загрузить лист ``name`` и разрезать его на ``count`` кадров."""
        sheet = load_image(name)
        self.size = sheet.width() // count
        height = sheet.height()
        self.frames: list[tk.PhotoImage] = []
        for i in range(count):
            frame = tk.PhotoImage(width=self.size, height=height)
            # Копируем из листа прямоугольник i-го кадра в пустую
            # картинку: от x = i·размер до x = (i+1)·размер.
            frame.tk.call(frame, "copy", sheet,
                          "-from", i * self.size, 0,
                          (i + 1) * self.size, height,
                          "-to", 0, 0)
            self.frames.append(frame)

    def __len__(self) -> int:
        """Сколько кадров в листе."""
        return len(self.frames)

    def __getitem__(self, index: int) -> tk.PhotoImage:
        """Кадр по номеру."""
        return self.frames[index]

    def for_angle(self, angle: float) -> tk.PhotoImage:
        """Кадр для угла поворота ``angle`` (в градусах).

        На каждый кадр приходится 360 / число_кадров градусов,
        поэтому номер кадра — угол, делённый на этот шаг
        и округлённый до ближайшего целого.
        """
        step = 360 / len(self.frames)
        index = round(angle / step) % len(self.frames)
        return self.frames[index]


class Sprites:
    """Все картинки игры, загруженные один раз при запуске."""

    def __init__(self) -> None:
        """Загрузить фоны, заставку и все тайловые листы."""
        self.background = load_image("background.png")
        self.dust = SpriteSheet("dust_rocks.png", config.DUST_FRAMES)
        self.splash = load_image("splash.png")
        self.life = load_image("life.png")
        self.ship = SpriteSheet("ship.png", config.SHIP_FRAMES)
        self.ship_thrust = SpriteSheet("ship_thrust.png",
                                       config.SHIP_FRAMES)
        self.rocket = SpriteSheet("rocket.png", config.SHIP_FRAMES)
        self.big = [SpriteSheet(f"asteroid_big_{i}.png",
                                config.ASTEROID_FRAMES)
                    for i in range(config.ASTEROID_VARIANTS)]
        self.small = [SpriteSheet(f"asteroid_small_{i}.png",
                                  config.ASTEROID_FRAMES)
                      for i in range(config.ASTEROID_VARIANTS)]
        self.explosion = SpriteSheet("explosion.png",
                                     config.EXPLOSION_FRAMES)
        # Взрыв поменьше для маленьких астероидов: subsample(3) берёт
        # каждый третий пиксель, zoom(2) удваивает — итого размер 2/3.
        self.small_explosion = [frame.subsample(3, 3).zoom(2, 2)
                                for frame in self.explosion.frames]

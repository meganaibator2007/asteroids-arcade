"""Корабль игрока."""

from __future__ import annotations

import math

from src.models.space_object import SpaceObject, heading


class Ship(SpaceObject):
    """Корабль: вращается, ускоряется, тормозит о среду и стреляет.

    ``thrusting`` — включён ли двигатель (от этого зависит картинка),
    ``invulnerable`` — сколько ещё секунд корабль защищён после
    возрождения, ``cooldown`` — сколько ждать до следующего выстрела.
    """

    def __init__(self, x: float, y: float, radius: float) -> None:
        """Поставить неподвижный корабль носом вверх."""
        super().__init__(x, y, radius=radius)
        self.thrusting = False
        self.invulnerable = 0.0
        self.cooldown = 0.0

    def rotate(self, direction: int, speed: float, dt: float) -> None:
        """Повернуться: ``direction`` = -1 влево, +1 вправо."""
        self.angle = (self.angle + direction * speed * dt) % 360

    def accelerate(self, power: float, max_speed: float, dt: float) -> None:
        """Ускориться по направлению носа, не быстрее ``max_speed``.

        К скорости прибавляется ускорение × время. Если скорость стала
        больше предела, вектор скорости укорачивается до предела,
        а направление полёта сохраняется.
        """
        dx, dy = heading(self.angle)
        self.vx += dx * power * dt
        self.vy += dy * power * dt
        speed = math.hypot(self.vx, self.vy)
        if speed > max_speed:
            self.vx *= max_speed / speed
            self.vy *= max_speed / speed

    def slow_down(self, drag: float, stop_speed: float, dt: float) -> None:
        """Сопротивление среды при выключенном двигателе.

        Скорость умножается на e^(-drag × dt) — плавно падает.
        Когда она становится совсем маленькой, корабль останавливается
        полностью, как требует задание.
        """
        slow = math.exp(-drag * dt)
        self.vx *= slow
        self.vy *= slow
        if math.hypot(self.vx, self.vy) < stop_speed:
            self.vx = self.vy = 0.0

    def nose(self, distance: float) -> tuple[float, float]:
        """Координаты «носа»: точка впереди центра на ``distance``."""
        dx, dy = heading(self.angle)
        return self.x + dx * distance, self.y + dy * distance

    def tick(self, dt: float) -> None:
        """Отсчитать время защиты и перезарядки."""
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.cooldown = max(0.0, self.cooldown - dt)

"""Общий предок всех летающих объектов."""

from __future__ import annotations

import math


class SpaceObject:
    """Объект в космосе: положение, скорость, угол, вращение и радиус.

    ``angle`` — поворот картинки в градусах по часовой стрелке
    (0 — нос смотрит вверх), ``spin`` — скорость вращения в градусах
    в секунду. Поле тороидальное: улетевший за край объект появляется
    с противоположной стороны с той же скоростью и вращением.
    """

    def __init__(self, x: float, y: float, vx: float = 0.0,
                 vy: float = 0.0, radius: float = 1.0,
                 angle: float = 0.0, spin: float = 0.0) -> None:
        """Создать объект с заданными положением и скоростями."""
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.angle = angle
        self.spin = spin

    def move(self, dt: float, width: float, height: float) -> None:
        """Сдвинуть и повернуть объект за время ``dt``.

        Новое положение = старое + скорость × время. Остаток от деления
        на размер поля «заворачивает» координату: x = -3 при ширине 900
        становится 897. Скорость и вращение при этом не меняются.
        """
        self.x = (self.x + self.vx * dt) % width
        self.y = (self.y + self.vy * dt) % height
        self.angle = (self.angle + self.spin * dt) % 360

    def collides(self, other: SpaceObject) -> bool:
        """Столкнулись ли объекты: круги, расстояние меньше суммы радиусов."""
        distance = math.hypot(self.x - other.x, self.y - other.y)
        return distance < self.radius + other.radius


def heading(angle: float) -> tuple[float, float]:
    """Единичный вектор направления для угла ``angle``.

    Угол отсчитывается от направления «вверх» по часовой стрелке.
    Ось Y экрана смотрит вниз, поэтому «вверх» — это (0, -1),
    а в общем случае (sin угла, -cos угла).
    """
    rad = math.radians(angle)
    return math.sin(rad), -math.cos(rad)

"""Астероиды, ракеты и взрывы."""

from __future__ import annotations

from src.models.space_object import SpaceObject


class Asteroid(SpaceObject):
    """Астероид: летит и вращается со случайными скоростями.

    ``big`` — большой он или маленький, ``variant`` — номер картинки.
    Астероиды не сталкиваются друг с другом, а пролетают насквозь.
    """

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 spin: float, radius: float, big: bool,
                 variant: int) -> None:
        """Создать астероид."""
        super().__init__(x, y, vx, vy, radius, spin=spin)
        self.big = big
        self.variant = variant


class Rocket(SpaceObject):
    """Ракета: летит с постоянной скоростью и живёт ``life`` секунд."""

    def __init__(self, x: float, y: float, vx: float, vy: float,
                 radius: float, angle: float, life: float) -> None:
        """Создать ракету, повёрнутую по направлению полёта."""
        super().__init__(x, y, vx, vy, radius, angle=angle)
        self.life = life

    @property
    def alive(self) -> bool:
        """Не закончилось ли время жизни."""
        return self.life > 0

    def move(self, dt: float, width: float, height: float) -> None:
        """Сдвинуть ракету и уменьшить оставшееся время жизни."""
        super().move(dt, width, height)
        self.life -= dt


class Explosion:
    """Анимация взрыва: какой кадр показывать, считается по возрасту."""

    def __init__(self, x: float, y: float, duration: float,
                 frames: int, scale: float = 1.0) -> None:
        """Создать взрыв в точке ``(x, y)``."""
        self.x = x
        self.y = y
        self.duration = duration
        self.frames = frames
        self.scale = scale
        self.age = 0.0

    @property
    def alive(self) -> bool:
        """Идёт ли ещё анимация."""
        return self.age < self.duration

    @property
    def frame(self) -> int:
        """Номер кадра: доля прошедшего времени × число кадров."""
        index = int(self.age / self.duration * self.frames)
        return min(index, self.frames - 1)

    def update(self, dt: float) -> None:
        """Прибавить прошедшее время."""
        self.age += dt

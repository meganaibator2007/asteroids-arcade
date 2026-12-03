"""Рисование игрового поля на холсте tkinter."""

from __future__ import annotations

import tkinter as tk

from src import config
from src.models.game import SPLASH, Game
from src.renderers.sprites import Sprites

DYNAMIC = "dynamic"     # тег всего, что перерисовывается каждый кадр


class SceneRenderer:
    """Рисует фон, астероиды, ракеты, корабль, взрывы и заставку.

    Статичный фон рисуется один раз. Всё остальное помечено тегом
    ``dynamic``: каждый кадр оно удаляется и рисуется заново
    по текущему состоянию игры.
    """

    def __init__(self, canvas: tk.Canvas, sprites: Sprites) -> None:
        """Нарисовать статичный фон и два куска полупрозрачного слоя."""
        self.canvas = canvas
        self.sprites = sprites
        canvas.create_image(0, 0, image=sprites.background, anchor="nw")
        # Слой с полупрозрачными астероидами бесшовный по ширине.
        # Две копии стоят рядом; когда первая уезжает влево целиком,
        # вторая как раз занимает её место — получается бесконечная лента.
        self.dust = [
            canvas.create_image(0, 0, image=sprites.dust, anchor="nw"),
            canvas.create_image(config.WIDTH, 0, image=sprites.dust,
                                anchor="nw"),
        ]

    def draw(self, game: Game, blink: bool) -> None:
        """Перерисовать кадр. ``blink`` — фаза мигания защищённого корабля."""
        canvas = self.canvas
        canvas.delete(DYNAMIC)
        offset = game.dust_offset
        canvas.coords(self.dust[0], -offset, 0)
        canvas.coords(self.dust[1], config.WIDTH - offset, 0)

        if game.state == SPLASH:
            self._draw_explosions(game)
            canvas.create_image(game.width / 2, game.height / 2,
                                image=self.sprites.splash, tags=DYNAMIC)
            return
        for rock in game.asteroids:
            sheets = self.sprites.big if rock.big else self.sprites.small
            image = sheets[rock.variant].for_angle(rock.angle)
            canvas.create_image(rock.x, rock.y, image=image, tags=DYNAMIC)
        for rocket in game.rockets:
            image = self.sprites.rocket.for_angle(rocket.angle)
            canvas.create_image(rocket.x, rocket.y, image=image,
                                tags=DYNAMIC)
        self._draw_ship(game, blink)
        self._draw_explosions(game)

    def _draw_ship(self, game: Game, blink: bool) -> None:
        """Корабль: с огнём двигателя или без; после возрождения мигает."""
        ship = game.ship
        if ship is None or (ship.invulnerable > 0 and blink):
            return
        sheet = self.sprites.ship_thrust if ship.thrusting \
            else self.sprites.ship
        self.canvas.create_image(ship.x, ship.y,
                                 image=sheet.for_angle(ship.angle),
                                 tags=DYNAMIC)

    def _draw_explosions(self, game: Game) -> None:
        """Кадр анимации взрыва выбирается по его возрасту."""
        for boom in game.explosions:
            if boom.scale < 1:
                image = self.sprites.small_explosion[boom.frame]
            else:
                image = self.sprites.explosion[boom.frame]
            self.canvas.create_image(boom.x, boom.y, image=image,
                                     tags=DYNAMIC)

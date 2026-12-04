"""Рисование игрового поля на холсте tkinter."""

from __future__ import annotations

import random
import tkinter as tk

from src import config
from src.models.game import SPLASH, Game
from src.renderers.sprites import Sprites


class SpritePool:
    """Картинки на холсте, которые живут дольше одного кадра.

    Раньше каждый кадр всё стиралось и создавалось заново. Это лишняя
    работа для tkinter, и игра идёт рывками. Теперь у каждого объекта
    игры своя картинка на холсте: каждый кадр её только двигают
    (``coords``) и, если нужно, меняют кадр (``itemconfigure``).
    Картинки объектов, которых больше нет, удаляются.
    """

    def __init__(self, canvas: tk.Canvas, tag: str) -> None:
        """Пустой набор картинок с общим тегом ``tag``."""
        self.canvas = canvas
        self.tag = tag
        self.items: dict[object, list] = {}   # объект → [id, картинка]
        self.seen: set[object] = set()

    def begin(self) -> None:
        """Начать кадр: пока ни один объект не показан."""
        self.seen = set()

    def show(self, key: object, x: float, y: float,
             image: tk.PhotoImage) -> None:
        """Показать объект ``key`` в точке ``(x, y)`` картинкой ``image``."""
        self.seen.add(key)
        entry = self.items.get(key)
        if entry is None:
            item = self.canvas.create_image(x, y, image=image, tags=self.tag)
            self.items[key] = [item, image]
            return
        item, old_image = entry
        self.canvas.coords(item, x, y)
        if old_image is not image:
            self.canvas.itemconfigure(item, image=image)
            entry[1] = image

    def end(self) -> None:
        """Закончить кадр: удалить картинки объектов, которых не стало."""
        for key in [k for k in self.items if k not in self.seen]:
            self.canvas.delete(self.items.pop(key)[0])
        # Поднять слой наверх: что поднято позже, то и лежит сверху.
        self.canvas.tag_raise(self.tag)


class SceneRenderer:
    """Рисует фон, астероиды, ракеты, корабль, взрывы и заставку.

    Статичный фон рисуется один раз. Остальные объекты разложены
    по слоям (``SpritePool``) в порядке снизу вверх: фоновые камни,
    астероиды, ракеты, корабль, взрывы, заставка.
    """

    def __init__(self, canvas: tk.Canvas, sprites: Sprites) -> None:
        """Нарисовать статичный фон и подготовить слои."""
        self.canvas = canvas
        self.sprites = sprites
        canvas.create_image(0, 0, image=sprites.background, anchor="nw")
        # Камни полупрозрачного слоя: у каждого своё место на ленте,
        # своя высота и своя картинка. Числа случайные, но одинаковые
        # при каждом запуске (фиксированное зерно генератора).
        rng = random.Random(21)
        self.dust_rocks = [
            (rng.uniform(0, config.WIDTH + 2 * config.DUST_MARGIN),
             rng.uniform(40, config.HEIGHT - 40),
             sprites.dust[i % config.DUST_FRAMES])
            for i in range(config.DUST_ROCKS)]
        self.layers = {name: SpritePool(canvas, name) for name in (
            "dust", "asteroids", "rockets", "ship", "explosions", "splash")}

    def draw(self, game: Game, blink: bool) -> None:
        """Перерисовать кадр. ``blink`` — фаза мигания защищённого корабля."""
        for layer in self.layers.values():
            layer.begin()
        self._draw_dust(game)
        if game.state == SPLASH:
            self.layers["splash"].show("splash", game.width / 2,
                                       game.height / 2, self.sprites.splash)
        else:
            for rock in game.asteroids:
                sheets = self.sprites.big if rock.big else self.sprites.small
                image = sheets[rock.variant].for_angle(rock.angle)
                self.layers["asteroids"].show(rock, rock.x, rock.y, image)
            for rocket in game.rockets:
                image = self.sprites.rocket.for_angle(rocket.angle)
                self.layers["rockets"].show(rocket, rocket.x, rocket.y,
                                            image)
            self._draw_ship(game, blink)
        self._draw_explosions(game)
        for layer in self.layers.values():
            layer.end()

    def _draw_dust(self, game: Game) -> None:
        """Камни фона едут влево; ушедший за левый край появляется справа.

        Лента длиннее поля на ``DUST_MARGIN`` с каждой стороны, поэтому
        камень исчезает и появляется за краем экрана, а не на виду.
        """
        span = game.dust_span()
        for index, (x, y, image) in enumerate(self.dust_rocks):
            screen_x = (x - game.dust_offset) % span - config.DUST_MARGIN
            self.layers["dust"].show(index, screen_x, y, image)

    def _draw_ship(self, game: Game, blink: bool) -> None:
        """Корабль: с огнём двигателя или без; после возрождения мигает."""
        ship = game.ship
        if ship is None or (ship.invulnerable > 0 and blink):
            return
        sheet = self.sprites.ship_thrust if ship.thrusting \
            else self.sprites.ship
        self.layers["ship"].show("ship", ship.x, ship.y,
                                 sheet.for_angle(ship.angle))

    def _draw_explosions(self, game: Game) -> None:
        """Кадр анимации взрыва выбирается по его возрасту."""
        for boom in game.explosions:
            if boom.scale < 1:
                image = self.sprites.small_explosion[boom.frame]
            else:
                image = self.sprites.explosion[boom.frame]
            self.layers["explosions"].show(boom, boom.x, boom.y, image)

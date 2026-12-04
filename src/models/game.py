"""Правила игры: заставка, появление астероидов, столкновения, очки."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from src import config
from src.models.objects import Asteroid, Explosion, Rocket
from src.models.ship import Ship
from src.models.space_object import heading

SPLASH = "splash"
PLAYING = "playing"
PAUSED = "paused"


@dataclass
class Controls:
    """Какие клавиши управления сейчас нажаты."""

    left: bool = False
    right: bool = False
    thrust: bool = False
    fire: bool = False


class Game:
    """Вся игра «Астероиды».

    Состояния: ``SPLASH`` — показана заставка (в начале и после конца
    игры), ``PLAYING`` — идёт игра, ``PAUSED`` — пауза. Счёт и жизни
    видны всегда, даже на заставке.
    """

    def __init__(self, rng: random.Random | None = None) -> None:
        """Создать игру на заставке: 3 жизни, 0 очков."""
        self.rng = rng or random.Random()
        self.width = config.WIDTH
        self.height = config.HEIGHT
        self.state = SPLASH
        self.score = 0
        self.best = 0
        self.lives = config.START_LIVES
        self.ship: Ship | None = None
        self.asteroids: list[Asteroid] = []
        self.rockets: list[Rocket] = []
        self.explosions: list[Explosion] = []
        self.dust_offset = 0.0
        self.spawn_timer = 0.0

    # ------------------------------------------------------------------
    # Заставка и начало игры
    # ------------------------------------------------------------------
    def splash_box(self) -> tuple[float, float, float, float]:
        """Прямоугольник заставки (x1, y1, x2, y2) по центру поля."""
        x1 = (self.width - config.SPLASH_WIDTH) / 2
        y1 = (self.height - config.SPLASH_HEIGHT) / 2
        return x1, y1, x1 + config.SPLASH_WIDTH, y1 + config.SPLASH_HEIGHT

    def click(self, x: float, y: float) -> bool:
        """Обработать щелчок мыши: начать игру, если щёлкнули по заставке.

        Щелчок вне прямоугольника заставки или во время игры
        игнорируется. Возвращает True, если игра началась.
        """
        x1, y1, x2, y2 = self.splash_box()
        if self.state == SPLASH and x1 <= x <= x2 and y1 <= y <= y2:
            self.start()
            return True
        return False

    def start(self) -> None:
        """Начать новую игру: 3 жизни, 0 очков, корабль в центре."""
        self.score = 0
        self.lives = config.START_LIVES
        self.asteroids.clear()
        self.rockets.clear()
        self.explosions.clear()
        self.spawn_timer = 0.0
        self._respawn_ship()
        self.state = PLAYING

    def _respawn_ship(self) -> None:
        """Поставить неподвижный корабль в центр поля с защитой."""
        self.ship = Ship(self.width / 2, self.height / 2,
                         config.SHIP_RADIUS)
        self.ship.invulnerable = config.INVULNERABLE_TIME

    def toggle_pause(self) -> None:
        """Поставить на паузу или продолжить."""
        if self.state == PLAYING:
            self.state = PAUSED
        elif self.state == PAUSED:
            self.state = PLAYING

    def dust_span(self) -> float:
        """Длина ленты фонового слоя: ширина поля и запас слева и справа."""
        return self.width + 2 * config.DUST_MARGIN

    # ------------------------------------------------------------------
    # Один шаг игры
    # ------------------------------------------------------------------
    def update(self, dt: float, controls: Controls) -> None:
        """Сделать шаг времени ``dt`` секунд с нажатыми ``controls``."""
        if self.state == PAUSED:
            return
        # Полупрозрачный фон едет влево всегда, даже на заставке.
        # Сдвиг берём по модулю ширины ленты (поле + запас с двух сторон).
        self.dust_offset = (self.dust_offset
                            + config.DUST_SPEED * dt) % self.dust_span()
        for boom in self.explosions:
            boom.update(dt)
        self.explosions = [e for e in self.explosions if e.alive]
        if self.state != PLAYING:
            return

        self._control_ship(dt, controls)
        for rocket in self.rockets:
            rocket.move(dt, self.width, self.height)
        self.rockets = [r for r in self.rockets if r.alive]
        for rock in self.asteroids:
            rock.move(dt, self.width, self.height)
        self._spawn(dt)
        self._rocket_hits()
        self._ship_hits()

    def _control_ship(self, dt: float, controls: Controls) -> None:
        """Повернуть, разогнать или затормозить корабль, выстрелить."""
        ship = self.ship
        if controls.left:
            ship.rotate(-1, config.SHIP_TURN_SPEED, dt)
        if controls.right:
            ship.rotate(1, config.SHIP_TURN_SPEED, dt)
        ship.thrusting = controls.thrust
        if controls.thrust:
            ship.accelerate(config.SHIP_THRUST, config.SHIP_MAX_SPEED, dt)
        else:
            ship.slow_down(config.SHIP_DRAG, config.SHIP_STOP_SPEED, dt)
        ship.move(dt, self.width, self.height)
        ship.tick(dt)
        if controls.fire and ship.cooldown == 0:
            self.fire()

    def fire(self) -> None:
        """Выпустить ракету из носа корабля в сторону, куда он смотрит.

        Скорость ракеты постоянная и не зависит от скорости корабля.
        """
        ship = self.ship
        x, y = ship.nose(config.NOSE_DISTANCE)
        dx, dy = heading(ship.angle)
        self.rockets.append(Rocket(
            x, y, dx * config.ROCKET_SPEED, dy * config.ROCKET_SPEED,
            config.ROCKET_RADIUS, ship.angle, config.ROCKET_LIFE))
        ship.cooldown = config.SHOT_COOLDOWN

    # ------------------------------------------------------------------
    # Астероиды
    # ------------------------------------------------------------------
    def spawn_interval(self) -> float:
        """Пауза между астероидами: чем больше очков, тем она короче."""
        interval = (config.SPAWN_INTERVAL
                    - config.SPAWN_SPEEDUP * self.score)
        return max(config.MIN_SPAWN_INTERVAL, interval)

    def _spawn(self, dt: float) -> None:
        """Добавлять астероиды с определённой частотой."""
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_timer = self.spawn_interval()
            if len(self.asteroids) < config.MAX_ASTEROIDS:
                self.spawn_asteroid()

    def spawn_asteroid(self) -> Asteroid:
        """Создать астероид в случайном месте подальше от корабля.

        Скорость — случайное направление и случайная величина
        из диапазона, вращение — случайное в обе стороны.
        """
        while True:
            x = self.rng.uniform(0, self.width)
            y = self.rng.uniform(0, self.height)
            if self.ship is None or math.hypot(
                    x - self.ship.x, y - self.ship.y) > config.SAFE_DISTANCE:
                break
        direction = self.rng.uniform(0, 2 * math.pi)
        speed = self.rng.uniform(*config.ASTEROID_SPEED)
        big = self.rng.random() >= config.SMALL_CHANCE
        rock = Asteroid(
            x, y, speed * math.cos(direction), speed * math.sin(direction),
            spin=self.rng.uniform(*config.ASTEROID_SPIN),
            radius=config.BIG_RADIUS if big else config.SMALL_RADIUS,
            big=big,
            variant=self.rng.randrange(config.ASTEROID_VARIANTS))
        rock.angle = self.rng.uniform(0, 360)
        self.asteroids.append(rock)
        return rock

    # ------------------------------------------------------------------
    # Столкновения
    # ------------------------------------------------------------------
    def _explode(self, rock: Asteroid) -> None:
        """Убрать астероид и показать на его месте взрыв."""
        self.asteroids.remove(rock)
        scale = 1.0 if rock.big else 0.65
        self.explosions.append(Explosion(
            rock.x, rock.y, config.EXPLOSION_TIME,
            config.EXPLOSION_FRAMES, scale))

    def _rocket_hits(self) -> None:
        """Ракета попала в астероид: оба исчезают, +1 очко."""
        for rocket in list(self.rockets):
            for rock in self.asteroids:
                if rocket.collides(rock):
                    self.rockets.remove(rocket)
                    self._explode(rock)
                    self.score += config.POINTS_PER_ASTEROID
                    self.best = max(self.best, self.score)
                    break

    def _ship_hits(self) -> None:
        """Корабль врезался в астероид.

        Астероид взрывается. Если жизней уже 0 — игра окончена
        и снова показывается заставка. Иначе жизней становится
        на одну меньше, а корабль возрождается в центре.
        """
        ship = self.ship
        if ship.invulnerable > 0:
            return
        for rock in self.asteroids:
            if ship.collides(rock):
                self._explode(rock)
                if self.lives == 0:
                    self.game_over()
                else:
                    self.lives -= 1
                    self._respawn_ship()
                return

    def game_over(self) -> None:
        """Конец игры: заставка, астероиды, ракеты и корабль убраны.

        Счёт и жизни остаются на экране до новой игры.
        """
        self.state = SPLASH
        self.ship = None
        self.asteroids.clear()
        self.rockets.clear()

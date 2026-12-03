"""Тесты модели игры (без окна, только логика)."""

import math
import random
import unittest

from src import config
from src.models.game import PAUSED, PLAYING, SPLASH, Controls, Game
from src.models.objects import Asteroid, Explosion, Rocket
from src.models.ship import Ship
from src.models.space_object import SpaceObject, heading

DT = 1 / 60


def make_rock(x, y, radius=config.BIG_RADIUS):
    """Неподвижный астероид в заданной точке."""
    return Asteroid(x, y, 0, 0, spin=0, radius=radius, big=True, variant=0)


class SpaceObjectTest(unittest.TestCase):
    """Движение по тороидальному полю."""

    def test_wraps_around_and_keeps_velocity(self):
        """Улетел за правый край — появился слева с той же скоростью."""
        obj = SpaceObject(895, 10, vx=600, vy=0, spin=90)
        obj.move(DT, 900, 640)
        self.assertAlmostEqual(obj.x, 5)
        self.assertEqual(obj.vx, 600)
        self.assertEqual(obj.spin, 90)

    def test_wraps_top_edge(self):
        """Улетел за верхний край — появился снизу."""
        obj = SpaceObject(10, 2, vy=-240)
        obj.move(DT, 900, 640)
        self.assertAlmostEqual(obj.y, 638)

    def test_heading(self):
        """Угол 0 — вверх, 90 — вправо."""
        dx, dy = heading(0)
        self.assertAlmostEqual(dx, 0)
        self.assertAlmostEqual(dy, -1)
        dx, dy = heading(90)
        self.assertAlmostEqual(dx, 1)
        self.assertAlmostEqual(dy, 0)


class ShipTest(unittest.TestCase):
    """Поворот, разгон и торможение корабля."""

    def test_accelerate_limited(self):
        """Скорость не превышает предел."""
        ship = Ship(0, 0, 10)
        for _ in range(1000):
            ship.accelerate(500, 300, DT)
        self.assertAlmostEqual(math.hypot(ship.vx, ship.vy), 300)

    def test_drag_stops_ship_completely(self):
        """Без двигателя корабль в итоге полностью останавливается."""
        ship = Ship(0, 0, 10)
        ship.vx = 400
        for _ in range(600):
            ship.slow_down(config.SHIP_DRAG, config.SHIP_STOP_SPEED, DT)
        self.assertEqual((ship.vx, ship.vy), (0.0, 0.0))

    def test_rotate_keeps_angle_in_range(self):
        """Угол всегда от 0 до 360."""
        ship = Ship(0, 0, 10)
        ship.rotate(-1, 90, 1)
        self.assertAlmostEqual(ship.angle, 270)


class RocketTest(unittest.TestCase):
    """Время жизни ракеты."""

    def test_rocket_cannot_cross_field(self):
        """Путь ракеты короче меньшей стороны поля (требование 9)."""
        path = config.ROCKET_SPEED * config.ROCKET_LIFE
        self.assertLess(path, min(config.WIDTH, config.HEIGHT))

    def test_rocket_dies(self):
        """По истечении времени жизни ракета исчезает."""
        rocket = Rocket(0, 0, 100, 0, 2, 0, life=0.1)
        for _ in range(10):
            rocket.move(DT, 900, 640)
        self.assertFalse(rocket.alive)

    def test_explosion_frames(self):
        """Кадр взрыва растёт от 0 до последнего."""
        boom = Explosion(0, 0, duration=1.0, frames=16)
        self.assertEqual(boom.frame, 0)
        boom.update(0.5)
        self.assertEqual(boom.frame, 8)
        boom.update(0.49)
        self.assertEqual(boom.frame, 15)
        boom.update(0.1)
        self.assertFalse(boom.alive)


class GameTest(unittest.TestCase):
    """Правила игры."""

    def setUp(self):
        """Игра с предсказуемым генератором случайных чисел."""
        self.game = Game(random.Random(1))

    def test_initial_state(self):
        """На заставке 3 жизни и 0 очков, корабля нет."""
        self.assertEqual(self.game.state, SPLASH)
        self.assertEqual(self.game.lives, 3)
        self.assertEqual(self.game.score, 0)
        self.assertIsNone(self.game.ship)

    def test_click_outside_splash_ignored(self):
        """Щелчок мимо заставки не начинает игру."""
        self.assertFalse(self.game.click(5, 5))
        self.assertEqual(self.game.state, SPLASH)

    def test_click_on_splash_starts(self):
        """Щелчок по заставке начинает игру, корабль в центре."""
        self.assertTrue(self.game.click(config.WIDTH / 2, config.HEIGHT / 2))
        self.assertEqual(self.game.state, PLAYING)
        self.assertEqual((self.game.ship.x, self.game.ship.y),
                         (config.WIDTH / 2, config.HEIGHT / 2))

    def test_dust_moves_on_splash(self):
        """Полупрозрачный фон едет и на заставке."""
        self.game.update(1.0, Controls())
        self.assertAlmostEqual(self.game.dust_offset, config.DUST_SPEED)

    def test_asteroids_spawn(self):
        """Астероиды появляются со временем и не рядом с кораблём."""
        self.game.start()
        self.game.ship.invulnerable = 100
        for _ in range(int(5 / DT)):
            self.game.update(DT, Controls())
        self.assertGreater(len(self.game.asteroids), 1)

    def test_spawn_far_from_ship(self):
        """Новый астероид не ближе SAFE_DISTANCE к кораблю."""
        self.game.start()
        for _ in range(50):
            rock = self.game.spawn_asteroid()
            dist = math.hypot(rock.x - self.game.ship.x,
                              rock.y - self.game.ship.y)
            self.assertGreater(dist, config.SAFE_DISTANCE)

    def test_fire_from_nose_with_constant_speed(self):
        """Ракета вылетает из носа, скорость не зависит от корабля."""
        self.game.start()
        self.game.ship.vx = 300
        self.game.fire()
        rocket = self.game.rockets[0]
        self.assertAlmostEqual(math.hypot(rocket.vx, rocket.vy),
                               config.ROCKET_SPEED)
        self.assertAlmostEqual(rocket.y, config.HEIGHT / 2
                               - config.NOSE_DISTANCE)

    def test_thrust_flag(self):
        """Пока нажата стрелка вверх, двигатель включён."""
        self.game.start()
        self.game.update(DT, Controls(thrust=True))
        self.assertTrue(self.game.ship.thrusting)
        self.game.update(DT, Controls())
        self.assertFalse(self.game.ship.thrusting)

    def test_rocket_hits_asteroid(self):
        """Попадание: ракета и астероид исчезают, взрыв, +1 очко."""
        self.game.start()
        rock = make_rock(450, 100)
        self.game.asteroids.append(rock)
        self.game.rockets.append(Rocket(450, 100, 0, 0, 4, 0, 1))
        self.game.spawn_timer = 100
        self.game.update(DT, Controls())
        self.assertEqual(self.game.score, 1)
        self.assertEqual(self.game.asteroids, [])
        self.assertEqual(self.game.rockets, [])
        self.assertEqual(len(self.game.explosions), 1)

    def test_ship_crash_loses_life(self):
        """Удар о астероид: жизнь −1, корабль снова в центре и стоит."""
        self.game.start()
        ship = self.game.ship
        ship.invulnerable = 0
        ship.x, ship.y = 100, 100
        self.game.asteroids.append(make_rock(100, 100))
        self.game.spawn_timer = 100
        self.game.update(DT, Controls())
        self.assertEqual(self.game.lives, 2)
        self.assertIsNot(self.game.ship, ship)
        self.assertEqual((self.game.ship.vx, self.game.ship.vy), (0, 0))
        self.assertEqual(self.game.asteroids, [])

    def test_game_over_only_when_lives_zero(self):
        """Конец игры — если жизней было 0 в момент гибели."""
        self.game.start()
        self.game.score = 7
        self.game.lives = 0
        self.game.ship.invulnerable = 0
        self.game.asteroids.append(make_rock(450, 320))
        self.game.spawn_timer = 100
        self.game.update(DT, Controls())
        self.assertEqual(self.game.state, SPLASH)
        self.assertIsNone(self.game.ship)
        self.assertEqual(self.game.rockets, [])
        self.assertEqual(self.game.asteroids, [])
        self.assertEqual(self.game.score, 7)    # счёт остаётся на экране

    def test_asteroids_pass_through_each_other(self):
        """Астероиды не сталкиваются друг с другом."""
        self.game.start()
        self.game.ship.x = 800
        self.game.asteroids += [make_rock(200, 200), make_rock(205, 200)]
        self.game.spawn_timer = 100
        self.game.update(DT, Controls())
        self.assertEqual(len(self.game.asteroids), 2)

    def test_pause(self):
        """На паузе ничего не движется."""
        self.game.start()
        self.game.toggle_pause()
        self.assertEqual(self.game.state, PAUSED)
        offset = self.game.dust_offset
        self.game.update(1.0, Controls(thrust=True))
        self.assertEqual(self.game.dust_offset, offset)
        self.game.toggle_pause()
        self.assertEqual(self.game.state, PLAYING)


if __name__ == "__main__":
    unittest.main()

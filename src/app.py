"""Окно игры: клавиатура, мышь и игровой цикл."""

from __future__ import annotations

import time
import tkinter as tk

from src import config
from src.models.game import Controls, Game
from src.renderers.scene import SceneRenderer
from src.renderers.sprites import Sprites
from src.widgets.hud import Hud

# Какая клавиша за что отвечает. Используем keysym — название клавиши,
# оно не зависит от раскладки (русская или английская).
KEYS = {
    "Left": "left",
    "Right": "right",
    "Up": "thrust",
    "space": "fire",
}


class AsteroidsApp:
    """Связывает модель игры, рисование и события окна."""

    def __init__(self, root: tk.Tk) -> None:
        """Создать холст, загрузить картинки и подписаться на события."""
        self.root = root
        root.title("Астероиды")
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=config.WIDTH,
                                height=config.HEIGHT, highlightthickness=0,
                                bg="black")
        self.canvas.pack()

        self.game = Game()
        self.controls = Controls()
        self.sprites = Sprites()
        self.scene = SceneRenderer(self.canvas, self.sprites)
        self.hud = Hud(self.canvas, self.sprites.life)

        root.bind("<KeyPress>", self.on_key_press)
        root.bind("<KeyRelease>", self.on_key_release)
        root.bind("<Escape>", lambda event: self.game.toggle_pause())
        root.bind("<FocusOut>", self.on_focus_out)
        self.canvas.bind("<Button-1>", self.on_click)

        self.last_time = time.perf_counter()
        self.next_frame = self.last_time
        self.tick()

    def on_key_press(self, event: tk.Event) -> None:
        """Клавиша нажата — отмечаем её в ``controls``."""
        name = KEYS.get(event.keysym)
        if name:
            setattr(self.controls, name, True)

    def on_key_release(self, event: tk.Event) -> None:
        """Клавиша отпущена — снимаем отметку."""
        name = KEYS.get(event.keysym)
        if name:
            setattr(self.controls, name, False)

    def on_focus_out(self, event: tk.Event) -> None:
        """Окно потеряло фокус — считаем, что все клавиши отпущены."""
        self.controls = Controls()

    def on_click(self, event: tk.Event) -> None:
        """Щелчок мышью: игра начнётся, только если попали по заставке."""
        self.game.click(event.x, event.y)

    def tick(self) -> None:
        """Один кадр: посчитать прошедшее время, обновить, нарисовать.

        Шаг времени ``dt`` берётся по настоящим часам, чтобы скорость
        игры не зависела от того, как быстро работает компьютер.
        Слишком большой шаг (окно перетаскивали) обрезается до
        ``MAX_STEP``, иначе объекты «перепрыгнули» бы друг через друга.

        Следующий кадр планируется по расписанию, а не «через 16 мс
        после конца этого»: иначе время на расчёт и рисование каждый
        раз добавлялось бы к паузе, и кадры шли бы неровно.
        """
        now = time.perf_counter()
        dt = min(now - self.last_time, config.MAX_STEP)
        self.last_time = now

        self.game.update(dt, self.controls)
        blink = int(now * 10) % 2 == 0
        self.scene.draw(self.game, blink)
        self.hud.draw(self.game)

        self.next_frame += config.FRAME_TIME
        wait = self.next_frame - time.perf_counter()
        if wait < -config.FRAME_TIME:
            # Сильно отстали (например, окно перетаскивали) —
            # не догоняем, а начинаем расписание заново.
            self.next_frame = time.perf_counter()
            wait = 0
        self.root.after(max(1, round(wait * 1000)), self.tick)


def run() -> None:
    """Создать окно и запустить игру."""
    root = tk.Tk()
    AsteroidsApp(root)
    root.mainloop()

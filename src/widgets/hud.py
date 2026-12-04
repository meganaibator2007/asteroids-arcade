"""Панель со счётом и жизнями поверх игрового поля."""

from __future__ import annotations

import tkinter as tk

from src import config
from src.models.game import PAUSED, Game

HUD = "hud"         # тег элементов панели
FONT = ("Helvetica", 18, "bold")
SMALL_FONT = ("Helvetica", 12)


class Hud:
    """Счёт слева вверху, жизни справа вверху, надпись «Пауза».

    Видна всегда — и во время игры, и на заставке после конца игры,
    как требует задание. Надписи создаются один раз, а каждый кадр
    у них только меняется текст, и то лишь когда он изменился.
    """

    def __init__(self, canvas: tk.Canvas, life_image: tk.PhotoImage) -> None:
        """Создать надписи и значок жизни."""
        self.canvas = canvas
        right = config.WIDTH - 20
        self.score = canvas.create_text(
            20, 18, anchor="nw", font=FONT, fill=config.TEXT_COLOR,
            tags=HUD)
        self.best = canvas.create_text(
            20, 48, anchor="nw", font=SMALL_FONT,
            fill=config.MUTED_TEXT_COLOR, tags=HUD)
        self.lives = canvas.create_text(
            right, 18, anchor="ne", font=FONT, fill=config.TEXT_COLOR,
            tags=HUD)
        self.icon = canvas.create_image(0, 31, image=life_image, tags=HUD)
        self.pause = canvas.create_text(
            config.WIDTH / 2, config.HEIGHT / 2, font=FONT,
            fill=config.TEXT_COLOR, tags=HUD)
        self.texts: dict[int, str] = {}

    def _set(self, item: int, text: str) -> bool:
        """Поменять текст надписи, если он другой. True — если поменяли."""
        if self.texts.get(item) == text:
            return False
        self.canvas.itemconfigure(item, text=text)
        self.texts[item] = text
        return True

    def draw(self, game: Game) -> None:
        """Обновить панель по текущему состоянию игры."""
        self._set(self.score, f"Очки: {game.score}")
        self._set(self.best, f"Рекорд: {game.best}")
        if self._set(self.lives, f"Жизни: {game.lives}"):
            # Значок корабля ставим слева от надписи: bbox — её границы.
            left = self.canvas.bbox(self.lives)[0]
            self.canvas.coords(self.icon, left - 18, 31)
        paused = "Пауза — Esc, чтобы продолжить" \
            if game.state == PAUSED else ""
        self._set(self.pause, paused)
        self.canvas.tag_raise(HUD)

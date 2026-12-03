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
    как требует задание.
    """

    def __init__(self, canvas: tk.Canvas, life_image: tk.PhotoImage) -> None:
        """Запомнить холст и значок жизни."""
        self.canvas = canvas
        self.life_image = life_image

    def draw(self, game: Game) -> None:
        """Перерисовать панель по текущему состоянию игры."""
        canvas = self.canvas
        canvas.delete(HUD)
        canvas.create_text(20, 18, text=f"Очки: {game.score}",
                           anchor="nw", font=FONT, fill=config.TEXT_COLOR,
                           tags=HUD)
        canvas.create_text(20, 48, text=f"Рекорд: {game.best}",
                           anchor="nw", font=SMALL_FONT,
                           fill=config.MUTED_TEXT_COLOR, tags=HUD)
        right = game.width - 20
        lives = canvas.create_text(right, 18, text=f"Жизни: {game.lives}",
                                   anchor="ne", font=FONT,
                                   fill=config.TEXT_COLOR, tags=HUD)
        # Значок корабля ставим слева от надписи: bbox — её границы.
        left = canvas.bbox(lives)[0]
        canvas.create_image(left - 18, 31, image=self.life_image, tags=HUD)
        if game.state == PAUSED:
            canvas.create_text(game.width / 2, game.height / 2,
                               text="Пауза — Esc, чтобы продолжить",
                               font=FONT, fill=config.TEXT_COLOR, tags=HUD)

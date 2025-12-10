"""jt: A lightweight Tkinter Tetris clone."""

from __future__ import annotations

import random
import tkinter as tk
from dataclasses import dataclass

COLUMNS = 10
ROWS = 20
CELL = 30
START_SPEED = 550
MIN_SPEED = 130
SPEED_STEP = 20

SHAPES = {
    "I": [
        [(0, 1), (1, 1), (2, 1), (3, 1)],
        [(2, 0), (2, 1), (2, 2), (2, 3)],
    ],
    "J": [
        [(0, 0), (0, 1), (1, 1), (2, 1)],
        [(1, 0), (2, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (2, 1), (2, 2)],
        [(1, 0), (1, 1), (0, 2), (1, 2)],
    ],
    "L": [
        [(2, 0), (0, 1), (1, 1), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 2)],
        [(0, 1), (1, 1), (2, 1), (0, 2)],
        [(0, 0), (1, 0), (1, 1), (1, 2)],
    ],
    "O": [[(1, 0), (2, 0), (1, 1), (2, 1)]],
    "S": [
        [(1, 0), (2, 0), (0, 1), (1, 1)],
        [(1, 0), (1, 1), (2, 1), (2, 2)],
    ],
    "T": [
        [(1, 0), (0, 1), (1, 1), (2, 1)],
        [(1, 0), (1, 1), (2, 1), (1, 2)],
        [(0, 1), (1, 1), (2, 1), (1, 2)],
        [(1, 0), (0, 1), (1, 1), (1, 2)],
    ],
    "Z": [
        [(0, 0), (1, 0), (1, 1), (2, 1)],
        [(2, 0), (1, 1), (2, 1), (1, 2)],
    ],
}

COLORS = {
    "I": "#5bc0eb",
    "J": "#fde74c",
    "L": "#c3423f",
    "O": "#9bc53d",
    "S": "#4f9d69",
    "T": "#7768ae",
    "Z": "#f18f01",
}


@dataclass
class Piece:
    name: str
    rotation: int
    x: int
    y: int

    def rotated(self, delta: int) -> "Piece":
        return Piece(
            name=self.name,
            rotation=(self.rotation + delta) % len(SHAPES[self.name]),
            x=self.x,
            y=self.y,
        )

    def moved(self, dx: int, dy: int) -> "Piece":
        return Piece(name=self.name, rotation=self.rotation, x=self.x + dx, y=self.y + dy)

    def cells(self):
        shape = SHAPES[self.name][self.rotation]
        for cx, cy in shape:
            yield self.x + cx, self.y + cy


class TetrisGame:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.canvas = tk.Canvas(
            root,
            width=COLUMNS * CELL,
            height=ROWS * CELL,
            bg="#111318",
            highlightthickness=0,
        )
        self.canvas.pack()
        self.status = tk.StringVar()
        tk.Label(
            root,
            textvariable=self.status,
            font=("Segoe UI", 12),
            anchor="w",
            width=40,
        ).pack(pady=6)

        self.drop_job = None
        self.root.bind("<Key>", self.handle_key)
        self.reset_game()

    def reset_game(self):
        self.board = [[None for _ in range(COLUMNS)] for _ in range(ROWS)]
        self.score = 0
        self.lines = 0
        self.level = 1
        self.speed = START_SPEED
        self.current = None
        self.game_over = False
        self.spawn_piece()
        self.update_status()
        self.draw()
        self.schedule_drop()

    def spawn_piece(self):
        name = random.choice(list(SHAPES.keys()))
        start_x = COLUMNS // 2 - 2
        self.current = Piece(name=name, rotation=0, x=start_x, y=0)
        if not self.valid(self.current):
            self.game_over = True
            self.update_status(game_over=True)

    def schedule_drop(self):
        if self.drop_job:
            self.root.after_cancel(self.drop_job)
        if not self.game_over:
            self.drop_job = self.root.after(self.speed, self.tick)

    def tick(self):
        if not self.move(0, 1):
            self.lock_piece()
            self.clear_lines()
            self.spawn_piece()
        self.draw()
        self.schedule_drop()

    def valid(self, piece: Piece) -> bool:
        for x, y in piece.cells():
            if x < 0 or x >= COLUMNS or y >= ROWS:
                return False
            if y >= 0 and self.board[y][x]:
                return False
        return True

    def move(self, dx: int, dy: int) -> bool:
        nxt = self.current.moved(dx, dy)
        if self.valid(nxt):
            self.current = nxt
            return True
        return False

    def rotate(self, delta: int):
        nxt = self.current.rotated(delta)
        if self.valid(nxt):
            self.current = nxt

    def lock_piece(self):
        for x, y in self.current.cells():
            if 0 <= y < ROWS:
                self.board[y][x] = COLORS[self.current.name]

    def clear_lines(self):
        new_board = [row for row in self.board if any(cell is None for cell in row)]
        cleared = ROWS - len(new_board)
        if cleared:
            for _ in range(cleared):
                new_board.insert(0, [None for _ in range(COLUMNS)])
            self.board = new_board
            self.lines += cleared
            self.score += (cleared ** 2) * 100
            self.level = (self.lines // 10) + 1
            self.speed = max(START_SPEED - (self.level - 1) * SPEED_STEP, MIN_SPEED)
            self.update_status()

    def soft_drop(self):
        if self.move(0, 1):
            self.score += 1
            self.update_status()
            self.draw()

    def hard_drop(self):
        rows = 0
        while self.move(0, 1):
            rows += 1
        if rows:
            self.score += rows * 2
            self.lock_piece()
            self.clear_lines()
            self.spawn_piece()
            self.update_status()
            self.draw()

    def handle_key(self, event):
        if event.keysym.lower() == "r":
            self.reset_game()
            return
        if self.game_over:
            return

        dispatch = {
            "Left": lambda: self.move(-1, 0),
            "Right": lambda: self.move(1, 0),
            "Down": self.soft_drop,
            "Up": lambda: self.rotate(1),
            "x": lambda: self.rotate(1),
            "X": lambda: self.rotate(1),
            "z": lambda: self.rotate(-1),
            "Z": lambda: self.rotate(-1),
            "space": self.hard_drop,
            "Space": self.hard_drop,
        }
        action = dispatch.get(event.keysym)
        if action:
            action()
            self.draw()

    def update_status(self, game_over: bool | None = None):
        if game_over or self.game_over:
            self.status.set(f"Score {self.score} • Lines {self.lines} • Game over – press R")
        else:
            self.status.set(f"Score {self.score} • Lines {self.lines} • Level {self.level}")

    def draw(self):
        self.canvas.delete("all")
        for y, row in enumerate(self.board):
            for x, color in enumerate(row):
                if color:
                    self.draw_square(x, y, color)
        if self.current and not self.game_over:
            for x, y in self.current.cells():
                if y >= 0:
                    self.draw_square(x, y, COLORS[self.current.name])
        self.draw_grid()

    def draw_square(self, x: int, y: int, color: str):
        x0, y0 = x * CELL, y * CELL
        x1, y1 = x0 + CELL, y0 + CELL
        self.canvas.create_rectangle(x0, y0, x1, y1, fill=color, outline="#101010", width=2)

    def draw_grid(self):
        for x in range(COLUMNS + 1):
            self.canvas.create_line(x * CELL, 0, x * CELL, ROWS * CELL, fill="#1f242d")
        for y in range(ROWS + 1):
            self.canvas.create_line(0, y * CELL, COLUMNS * CELL, y * CELL, fill="#1f242d")


def main():
    root = tk.Tk()
    root.title("jt – Tetris")
    TetrisGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()

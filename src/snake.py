from collections import deque

import pygame

from src.utils import DEAD_COLOR_BODY, DEAD_COLOR_HEAD, HEAD_COLOR_FACTOR, darken_color


class Snake:
    """Represents the physical snake entity, losing length on penalty."""

    def __init__(
        self,
        start_pos: tuple[int, int],
        color: tuple[int, int, int],
        initial_length: int = 3,
        min_snake_len_val: int = 2,
    ) -> None:
        """Initialize the snake object."""
        self.body: deque[tuple[int, int]] = deque([start_pos])
        self.color: tuple[int, int, int] = color
        self.head_color: tuple[int, int, int] = darken_color(color, HEAD_COLOR_FACTOR)
        self.growing: int = max(0, initial_length - 1)
        self.is_alive: bool = True
        self.min_snake_length: int = min_snake_len_val

    def get_head(self) -> tuple[int, int] | None:
        """Get the position of the snake's head."""
        return self.body[0] if self.body else None

    def move(self, next_head_pos: tuple[int, int]) -> None:
        """Move the snake to the next head position."""
        if not self.is_alive or not next_head_pos:
            return

        self.body.appendleft(next_head_pos)
        if self.growing > 0:
            self.growing -= 1
        else:
            if len(self.body) > 1:
                self.body.pop()

        if len(self.body) < self.min_snake_length:
            self.is_alive = False

    def grow(self, amount: int = 1) -> None:
        """Grow the snake by the specified amount."""
        self.growing += amount

    def lose_body_segments(self, amount: int, agent_id: str = "Snake") -> None:
        """Removes segments from the snake's tail."""
        if not self.is_alive:
            return

        segments_lost: int = 0
        for _ in range(amount):
            if len(self.body) > self.min_snake_length:
                self.body.pop()
                segments_lost += 1
            else:
                self.is_alive = False
                break

        if len(self.body) < self.min_snake_length:
            self.is_alive = False
            print(
                f"{agent_id} DIED from length penalty! Length {len(self.body)} < {self.min_snake_length}"
            )

    def collides_with_self(self, next_head_pos: tuple[int, int]) -> bool:
        """Checks if the next head position collides with the current body (excluding the head itself)."""
        return next_head_pos in list(self.body)[1:]

    def get_occupied_cells(self) -> set[tuple[int, int]]:
        """Returns a set of occupied cells by the snake's body."""
        return set(self.body)

    def draw(self, screen: pygame.Surface, cell_size: int) -> None:
        """Draw the snake on the screen."""
        if not self.body:
            return

        head = self.get_head()
        current_body_color = self.color if self.is_alive else DEAD_COLOR_BODY
        current_head_color = self.head_color if self.is_alive else DEAD_COLOR_HEAD

        for segment in list(self.body)[1:]:
            sx, sy = segment
            pygame.draw.rect(
                screen,
                current_body_color,
                (sx * cell_size, sy * cell_size, cell_size - 1, cell_size - 1),
            )

        if head:
            hx, hy = head
            pygame.draw.rect(
                screen,
                current_head_color,
                (hx * cell_size, hy * cell_size, cell_size - 1, cell_size - 1),
            )

import random

import pygame

from src.utils import DIRECTIONS, OBSTACLE_COLOR, RED, manhattan_distance

from collections import deque


class Environment:
    """Represents the game world, including grid, obstacles, and food."""

    def __init__(
        self, width: int, height: int, cell_size: int, num_obstacles: int = 10
    ) -> None:
        """Initialize the environment."""
        self.grid_width = width
        self.grid_height = height
        self.cell_size = cell_size
        self.obstacles = set()
        self.food_pos = None
        self._generate_obstacles(num_obstacles)

    def _generate_obstacles(self, num_obstacles: int) -> None:
        self.obstacles.clear()
        for _ in range(num_obstacles):
            while True:
                pos = (
                    random.randint(0, self.grid_width - 1),
                    random.randint(0, self.grid_height - 1),
                )
                # Avoid edges and center start areas for obstacles
                if (
                    pos not in self.obstacles
                    and pos[0] > 2
                    and pos[0] < self.grid_width - 3
                    and pos[1] > 2
                    and pos[1] < self.grid_height - 3
                    and manhattan_distance(
                        pos, (self.grid_width // 4, self.grid_height // 2)
                    )
                    > 5  # Avoid P1 start
                    and manhattan_distance(
                        pos, (3 * self.grid_width // 4, self.grid_height // 2)
                    )
                    > 5  # Avoid P2 start
                ):
                    self.obstacles.add(pos)
                    break

    def place_food(self, occupied_cells: set[tuple[int, int]]) -> None:
        """Place food on the grid."""
        while True:
            pos = (
                random.randint(0, self.grid_width - 1),
                random.randint(0, self.grid_height - 1),
            )
            if pos not in occupied_cells and pos not in self.obstacles:
                self.food_pos = pos
                return

    def is_within_bounds(self, pos: tuple[int, int]) -> bool:
        """Check if a position is within the grid bounds."""
        x, y = pos
        return 0 <= x < self.grid_width and 0 <= y < self.grid_height

    def is_valid(
        self,
        pos: tuple[int, int],
        agent_body: deque[tuple[int, int]] | None = None,
        all_snake_bodies: list[deque[tuple[int, int]]] | None = None,
    ) -> bool:
        """Check if a position is a valid move."""
        if not self.is_within_bounds(pos):
            return False
        if pos in self.obstacles:
            return False
        if all_snake_bodies:
            for body_deque in all_snake_bodies:
                body_set = set(body_deque)  # Convert deque to set for faster lookup
                # Check collision with own body (excluding head if agent_body is provided)
                if agent_body and body_deque is agent_body:
                    if (
                        pos in list(body_deque)[1:]
                    ):  # Check only body segments, not head
                        return False
                # Check collision with other snakes' full bodies
                elif body_deque is not agent_body and pos in body_set:
                    return False
        return True

    def get_neighbors(self, pos: tuple[int, int]) -> list[tuple[int, int]]:
        """Get the neighbors of a position in the grid."""
        neighbors = []
        for dx, dy in DIRECTIONS:
            next_pos = (pos[0] + dx, pos[1] + dy)
            neighbors.append(next_pos)
        return neighbors

    def draw(self, screen: pygame.Surface) -> None:
        """Draw the environment on the screen."""
        for ox, oy in self.obstacles:
            pygame.draw.rect(
                screen,
                OBSTACLE_COLOR,
                (
                    ox * self.cell_size,
                    oy * self.cell_size,
                    self.cell_size - 1,  # -1 for grid effect
                    self.cell_size - 1,
                ),
            )
        if self.food_pos:
            fx, fy = self.food_pos
            pygame.draw.rect(
                screen,
                RED,
                (
                    fx * self.cell_size,
                    fy * self.cell_size,
                    self.cell_size - 1,
                    self.cell_size - 1,
                ),
            )

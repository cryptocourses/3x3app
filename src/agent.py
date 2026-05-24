import random
from collections import deque
from typing import List, Optional, Tuple

from src.environment import Environment
from src.snake import Snake
from src.strategy import Strategy
from src.utils import DIRECTIONS, LEFT, RIGHT, add_tuples, sub_tuples


class Agent:
    """Prescribe a Strategy to one of the agent (or snake). The latter will act accordingly to the former."""

    def __init__(
        self,
        snake: Snake,
        Strategy: Strategy,
        environment: Environment,
        n_step_computation: int = 1,
        agent_id: str = "Unknown",
    ) -> None:
        """Initializes the agent."""
        self.snake = snake
        self.Strategy = Strategy
        self.environment = environment
        self.n_step_computation = max(1, n_step_computation)
        self.steps_since_last_computation = n_step_computation  # Compute on first step
        self.current_path: List[Tuple[int, int]] = []
        self.agent_id = agent_id
        # Determine initial last_direction based on start pos if possible
        start_x, _ = snake.get_head()
        self.last_direction: Tuple[int, int] = (
            RIGHT if start_x < environment.grid_width / 2 else LEFT
        )

    def _get_fallback_direction(
        self, all_snake_bodies: List[deque]
    ) -> Optional[Tuple[int, int]]:
        """Finds a safe direction, preferring the last direction."""
        head = self.snake.get_head()
        if not head:
            return None  # No head, no move

        # 1. Try continuing in the last direction
        preferred_move = add_tuples(head, self.last_direction)
        if self.environment.is_valid(preferred_move, self.snake.body, all_snake_bodies):
            return self.last_direction

        # 2. Try other directions (excluding reverse)
        possible_directions = list(DIRECTIONS)
        random.shuffle(possible_directions)  # Randomize alternatives
        reverse_direction = tuple(-x for x in self.last_direction)

        for direction in possible_directions:
            if direction == reverse_direction:
                continue  # Avoid immediate 180 turns unless necessary
            next_pos = add_tuples(head, direction)
            if self.environment.is_valid(next_pos, self.snake.body, all_snake_bodies):
                return direction  # Found a valid alternative

        # 3. If all else fails, try the reverse direction (might be only option)
        next_pos = add_tuples(head, reverse_direction)
        if self.environment.is_valid(next_pos, self.snake.body, all_snake_bodies):
            return reverse_direction

        # 4. No valid move found (trapped?) - return last_direction anyway (will likely collide)
        # print(f"[DEBUG] Agent {self.snake.color} trapped! No valid fallback move.")
        return self.last_direction  # Or potentially None to signify no move possible

    def decide_next_move(
        self, all_snake_bodies: List[deque]
    ) -> Optional[Tuple[int, int]]:
        """Calculates the next position the snake head should move to."""
        if not self.snake.is_alive:
            return None

        head = self.snake.get_head()
        food_pos = self.environment.food_pos

        # --- Path Recalculation Logic ---
        recompute = False
        if not self.current_path:
            # print(f"[DEBUG] Agent {self.snake.color}: Recomputing path - No path.")
            recompute = True
        elif self.steps_since_last_computation >= self.n_step_computation:
            # print(f"[DEBUG] Agent {self.snake.color}: Recomputing path - N-step interval reached.")
            recompute = True
        elif self.current_path and not self.environment.is_valid(
            self.current_path[0], self.snake.body, all_snake_bodies
        ):
            # Check if the *next* step in the current path is still valid before taking it
            # print(f"[DEBUG] Agent {self.snake.color}: Recomputing path - Next step {self.current_path[0]} became invalid.")
            recompute = True
            self.current_path = []  # Clear invalid path

        if recompute:
            if food_pos:  # Only compute path if food exists
                current_all_bodies = [b for b in all_snake_bodies if len(b) > 0]
                # print(f"[DEBUG] Agent {self.snake.color}: Computing path from {head} to {food_pos} with Strategy {self.Strategy.__class__.__name__}")
                self.current_path = self.Strategy.compute_path(
                    self.environment,
                    head,
                    food_pos,
                    self.snake.body,
                    current_all_bodies,
                )
                self.steps_since_last_computation = 0
                # if not self.current_path:
                #     print(f"[DEBUG] Agent {self.snake.color}: Path computation failed.")
            else:
                # print(f"[DEBUG] Agent {self.snake.color}: No food, cannot compute path.")
                self.current_path = []  # No food, no path

            # If path computation failed or no food, use fallback
            if not self.current_path:
                fallback_direction = self._get_fallback_direction(all_snake_bodies)
                if fallback_direction:
                    # print(f"[DEBUG] Agent {self.snake.color}: Using fallback direction {fallback_direction}.")
                    self.last_direction = fallback_direction
                    return add_tuples(head, fallback_direction)
                else:
                    # print(f"[DEBUG] Agent {self.snake.color}: Fallback failed, no move possible.")
                    return None  # Truly trapped

        # --- Follow Current Path ---
        if self.current_path:
            next_pos = self.current_path.pop(0)
            direction_vector = sub_tuples(next_pos, head)
            if direction_vector in DIRECTIONS:  # Ensure it's a valid cardinal direction
                self.last_direction = direction_vector
            else:
                # This case shouldn't happen with valid paths but handles unexpected jumps
                # print(f"[WARN] Agent {self.snake.color}: Invalid direction vector {direction_vector} from path.")
                # Stick to last known good direction as fallback
                next_pos = add_tuples(head, self.last_direction)

            self.steps_since_last_computation += 1
            return next_pos
        else:
            # Should have been handled by recompute logic, but as a safeguard:
            # print(f"[DEBUG] Agent {self.snake.color}: Reached end of decision logic without path, using fallback.")
            fallback_direction = self._get_fallback_direction(all_snake_bodies)
            if fallback_direction:
                self.last_direction = fallback_direction
                return add_tuples(head, fallback_direction)
            else:
                return None

import random
from collections import deque
from typing import Dict, List, Optional, Set, Tuple

import pygame

from src.agent import Agent
from src.environment import Environment
from src.metrics import MetricsTracker
from src.snake import Snake
from src.strategy import BFSStrategy, Strategy  # Keep policies import
from src.utils import (
    BLACK,
    BLUE1,
    GREEN1,
    RED,
    WHITE,
)


class Game:
    """Main game class managing loop, agents, penalties, rendering, and metrics."""

    def __init__(
        self,
        width: int,
        height: int,
        cell_size: int,
        num_obstacles: int = 10,
        num_agents: int = 2,
        policies: Optional[List[Strategy]] = None,
        n_steps: Optional[List[int]] = None,
        initial_length: int = 3,
        length_penalty_val: int = 2,
        min_snake_len_val: int = 2,
        no_visualization: bool = False,
        debug_mode: bool = False,
    ) -> None:
        """Initialize the game."""
        # Pygame and display setup (only if not no_visualization)
        self.debug_mode: bool = debug_mode
        self.no_visualization: bool = no_visualization
        if not self.no_visualization:
            pygame.init()
            pygame.display.set_caption("Agentic Snake AI")
            self.game_width: int = width * cell_size
            self.game_height: int = height * cell_size
            self.screen: pygame.Surface = pygame.display.set_mode(
                (self.game_width, self.game_height)
            )
            self.clock: pygame.time.Clock = pygame.time.Clock()
            self.font: pygame.font.Font = pygame.font.SysFont(None, 24)
        else:
            self.clock: pygame.time.Clock = pygame.time.Clock()
            self.screen: pygame.Surface = None
            self.font: pygame.font.Font = None
        self.game_over_flag: bool = False
        self.winner_info: str = "None"
        self.restart_requested: bool = False
        self.quit_requested: bool = False

        self.length_penalty: int = length_penalty_val
        self.min_snake_length_global: int = max(1, min_snake_len_val)
        if self.debug_mode:
            print(
                f"[CONFIG] Length Penalty: {self.length_penalty}, Min Length: {self.min_snake_length_global}"
            )

        self.environment: Environment = Environment(
            width, height, cell_size, num_obstacles
        )
        self.agents: List[Agent] = []
        self.agent_scores: Dict[Agent, int] = {}
        self.agent_id_map: Dict[Agent, str] = {}

        # --- Agent Creation ---
        start_positions: List[Tuple[int, int]] = [
            (width // 4, height // 2),
            (3 * width // 4, height // 2),
        ]
        colors: List[Tuple[int, int, int]] = [
            GREEN1,
            BLUE1,
            (255, 165, 0),
            (128, 0, 128),
        ]
        default_policies: List[Strategy] = [BFSStrategy(), BFSStrategy()]
        default_n_steps: List[int] = [1, 1]

        if policies is None:
            policies: List[Strategy] = default_policies[:num_agents]
        if n_steps is None:
            n_steps: List[int] = default_n_steps[:num_agents]
        if len(policies) != num_agents or len(n_steps) != num_agents:
            raise ValueError("Number of policies and n_steps must match num_agents")

        initial_occupied: Set[Tuple[int, int]] = set(self.environment.obstacles)
        agent_initial_lengths: Dict[str, int] = {}

        for i in range(num_agents):
            agent_id_str: str = f"P{i + 1}"
            start_pos: Tuple[int, int] = start_positions[i % len(start_positions)]
            while start_pos in initial_occupied:
                if self.debug_mode:
                    print(
                        f"[WARN] Predefined start pos {start_pos} for {agent_id_str} occupied. Finding new..."
                    )
                start_pos = (
                    random.randint(1, width - 2),
                    random.randint(1, height - 2),
                )
            initial_occupied.add(start_pos)

            snake = Snake(
                start_pos,
                colors[i % len(colors)],
                initial_length=initial_length,
                min_snake_len_val=self.min_snake_length_global,
            )
            strategy = policies[i]
            agent = Agent(
                snake,
                strategy,
                self.environment,
                n_step_computation=n_steps[i],
                agent_id=agent_id_str,
            )
            self.agents.append(agent)
            self.agent_scores[agent] = 0
            self.agent_id_map[agent] = agent_id_str
            agent_initial_lengths[agent_id_str] = len(snake.body)
            if self.debug_mode:
                print(
                    f"Created {agent_id_str}: Pos={start_pos}, Color={snake.color}, Strategy={Strategy.__class__.__name__}, N={n_steps[i]}, InitLen={len(snake.body)}"
                )

        # --- Initialize Metrics Tracker ---
        self.metrics_tracker: MetricsTracker = MetricsTracker(
            self.agent_id_map.values()
        )
        self.metrics_tracker.log_initial_lengths(agent_initial_lengths)

        # Place initial food
        self.environment.place_food(self._get_current_occupied_cells())
        if self.debug_mode:
            print(f"Initial food placed at: {self.environment.food_pos}")

    # --- Helper methods from original implementation ---
    def _get_agent_id_str(self, agent: Agent) -> str:
        return self.agent_id_map.get(agent, "UnknownAgent")

    def _get_all_snake_bodies(self) -> List[deque]:
        return [agent.snake.body for agent in self.agents if agent.snake.body]

    def _get_current_occupied_cells(self) -> Set[Tuple[int, int]]:
        occupied = set(self.environment.obstacles)
        for agent in self.agents:
            if agent.snake.body:
                occupied.update(agent.snake.get_occupied_cells())
        return occupied

    def _handle_input(self) -> None:
        if self.no_visualization:
            return
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if self.debug_mode:
                    print("Input: Quit (Window Close)")
                self.quit_requested = True
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.debug_mode:
                        print("Input: Quit (Escape Key)")
                    self.quit_requested = True
                    return
                if event.key == pygame.K_r and self.game_over_flag:
                    if self.debug_mode:
                        print("Input: Restart (R Key)")
                    self.restart_requested = True
                    return

    def _log_step_and_lengths(self, active_agents: List[Agent]) -> None:
        """Logs the current game step and lengths of active agents."""
        self.metrics_tracker.log_step()
        for agent in active_agents:
            if agent.snake.is_alive:
                self.metrics_tracker.log_agent_length(
                    self._get_agent_id_str(agent), len(agent.snake.body)
                )

    def _get_active_agents(self) -> List[Agent]:
        """Identifies agents that are currently alive."""
        active = [agent for agent in self.agents if agent.snake.is_alive]
        if not active:
            if not self.game_over_flag:
                if self.debug_mode:
                    print("[GAME] Update: No active agents left.")
                self.game_over_flag = True
                self.winner_info = "Draw - No survivors"
                self.metrics_tracker.log_game_end(self.winner_info)  # Log end here
        return active

    def _decide_agent_moves(
        self, active_agents: List[Agent]
    ) -> Dict[Agent, Tuple[int, int]]:
        """Gets the intended next position for each active agent."""
        intended_next_positions = {}
        current_all_bodies = self._get_all_snake_bodies()
        for agent in active_agents:
            next_pos = agent.decide_next_move(current_all_bodies)
            if next_pos:
                intended_next_positions[agent] = next_pos
        return intended_next_positions

    def _detect_collisions(
        self,
        active_agents: List[Agent],
        intended_next_positions: Dict[Agent, Tuple[int, int]],
    ) -> Dict[Agent, Tuple[str, str]]:
        """Detects all types of collisions based on intended moves."""
        collisions_this_step = {}  # agent -> (collision_type, target_agent_id_or_None)
        position_targets = {}  # pos -> list_of_agents_targeting_pos

        # Map intended positions to agents targeting them
        for agent, pos in intended_next_positions.items():
            if pos not in position_targets:
                position_targets[pos] = []
            position_targets[pos].append(agent)

        for agent in active_agents:
            agent_id = self._get_agent_id_str(agent)
            next_pos = intended_next_positions.get(agent)

            if not next_pos or agent in collisions_this_step:
                continue  # Skip if no move or already collided

            collision_logged = False

            # Check Walls & Obstacles
            if not self.environment.is_within_bounds(next_pos):
                if self.debug_mode:
                    print(f"[COLLISION] {agent_id} WALL at {next_pos}.")
                collisions_this_step[agent] = ("wall", None)
                self.metrics_tracker.log_collision(agent_id, "wall")
                collision_logged = True
            elif next_pos in self.environment.obstacles:
                if self.debug_mode:
                    print(f"[COLLISION] {agent_id} OBSTACLE at {next_pos}.")
                collisions_this_step[agent] = ("obstacle", None)
                self.metrics_tracker.log_collision(agent_id, "obstacle")
                collision_logged = True

            if collision_logged:
                continue

            # Check Self-collision
            if agent.snake.collides_with_self(next_pos):
                if self.debug_mode:
                    print(f"[COLLISION] {agent_id} SELF at {next_pos}.")
                collisions_this_step[agent] = ("self", None)
                self.metrics_tracker.log_collision(agent_id, "self")
                collision_logged = True

            if collision_logged:
                continue

            # Check Head-on Collision
            agents_at_target = position_targets.get(next_pos, [])
            if len(agents_at_target) > 1:
                colliding_agents_str = ", ".join(
                    [self._get_agent_id_str(a) for a in agents_at_target]
                )
                if self.debug_mode:
                    print(
                        f"[COLLISION] HEAD-ON at {next_pos} involving: {colliding_agents_str}."
                    )
                for current_agent in agents_at_target:
                    if current_agent not in collisions_this_step:
                        other_agent = next(
                            (a for a in agents_at_target if a != current_agent), None
                        )
                        other_agent_id = (
                            self._get_agent_id_str(other_agent) if other_agent else None
                        )
                        collisions_this_step[current_agent] = (
                            "head-on",
                            other_agent_id,
                        )
                        self.metrics_tracker.log_collision(
                            self._get_agent_id_str(current_agent),
                            "head-on",
                            target=other_agent_id,
                        )
                collision_logged = True  # Might set flag multiple times, ok

            # Check Head-to-Body Collision (only if no other collision yet for agent)
            if not collision_logged:
                for other_agent in active_agents:
                    if agent == other_agent:
                        continue
                    # Check against *all* segments of the other snake
                    if next_pos in other_agent.snake.get_occupied_cells():
                        other_agent_id = self._get_agent_id_str(other_agent)
                        if self.debug_mode:
                            print(
                                f"[COLLISION] {agent_id} BODY at {next_pos} with {other_agent_id}'s body."
                            )
                        collisions_this_step[agent] = ("body", other_agent_id)
                        self.metrics_tracker.log_collision(
                            agent_id, "body", target=other_agent_id
                        )
                        # collision_logged = True # Don't set flag here, let loop continue
                        break  # Agent hit something, stop checking other bodies for *this* agent

        return collisions_this_step

    def _apply_penalties_and_log_deaths(self, collisions_this_step: dict) -> set:
        """Applies length penalties for collisions and logs resulting deaths."""
        agents_killed_this_turn = set()
        if not collisions_this_step:
            return agents_killed_this_turn  # Return empty set

        for agent, (collision_type, target_id) in collisions_this_step.items():
            agent_id = self._get_agent_id_str(agent)
            if agent.snake.is_alive:  # Only penalize living snakes
                initial_length = len(agent.snake.body)
                was_alive = agent.snake.is_alive
                agent.snake.lose_body_segments(self.length_penalty, agent_id)
                final_length = len(agent.snake.body)
                # Log penalty event regardless of death
                self.metrics_tracker.log_penalty(
                    agent_id, initial_length - final_length, final_length
                )
                # Check and log death *after* penalty
                if was_alive and not agent.snake.is_alive:
                    if self.debug_mode:
                        print(
                            f"[DEATH] {agent_id} died due to '{collision_type}' collision penalty."
                        )
                    agents_killed_this_turn.add(agent)
                    self.metrics_tracker.log_death(
                        agent_id, f"{collision_type}_collision"
                    )  # Log specific death reason

        return agents_killed_this_turn  # Return set of agents killed

    def _execute_moves_and_handle_food(
        self, active_agents: List[Agent], intended_next_positions: dict, collisions_this_step: dict
    ) -> Tuple[bool, Agent]:
        """Executes valid moves for surviving agents and handles food consumption."""
        food_eaten_this_step = False
        agent_that_ate = None

        for agent in active_agents:
            # Move only if alive AFTER penalties AND was NOT involved in a collision this turn
            if (
                agent.snake.is_alive
                and agent not in collisions_this_step
                and agent in intended_next_positions
            ):
                next_pos = intended_next_positions[agent]
                agent.snake.move(next_pos)

                # Check for eating food AFTER successful move
                if (
                    not food_eaten_this_step
                    and self.environment.food_pos
                    and agent.snake.get_head() == self.environment.food_pos
                ):
                    agent_id = self._get_agent_id_str(agent)
                    food_pos = self.environment.food_pos  # Capture before clearing
                    if self.debug_mode:
                        print(f"[GAME] {agent_id} ATE food at {food_pos}.")
                    agent.snake.grow()
                    self.agent_scores[agent] += 1  # Update old score system
                    food_eaten_this_step = True
                    agent_that_ate = agent
                    self.metrics_tracker.log_food_eaten(agent_id, food_pos)
                    # Log length change immediately after growth
                    self.metrics_tracker.log_agent_length(
                        agent_id, len(agent.snake.body)
                    )

        return food_eaten_this_step, agent_that_ate

    def _check_game_over(self) -> None:
        """Checks if the game over conditions are met and logs the result."""
        if self.game_over_flag:  # Already over
            return

        current_living_snakes = [a for a in self.agents if a.snake.is_alive]
        num_living_snakes = len(current_living_snakes)
        num_total_agents = len(self.agents)

        game_end_reason = None
        is_over = False

        if num_total_agents <= 1:  # Single player game ends when snake dies
            if num_living_snakes == 0:
                is_over = True
                self.winner_info = "Player Died"
                game_end_reason = "Player Died"

        elif num_living_snakes <= 1:  # Multi-player game ends with 1 or 0 survivors
            is_over = True
            if num_living_snakes == 1:
                winner_agent = current_living_snakes[0]
                self.winner_info = self._get_agent_id_str(winner_agent)
                game_end_reason = f"Winner: {self.winner_info}"
            else:  # num_living_snakes == 0
                self.winner_info = "Draw"
                game_end_reason = "Draw - All players died"

        if is_over:
            self.game_over_flag = True
            print(f"[GAME] Game Over! {game_end_reason}")
            self.metrics_tracker.log_game_end(self.winner_info)

    def _place_new_food_if_needed(
        self,
        food_eaten_this_step: bool,
        collisions_this_step: dict,
        agent_that_ate: Agent,
    ) -> None:
        """Places new food if it was eaten or a head-on collision occurred."""
        head_on_collision_occurred = any(
            v[0] == "head-on" for v in collisions_this_step.values()
        )

        if (
            food_eaten_this_step or head_on_collision_occurred
        ) and not self.game_over_flag:
            occupied = self._get_current_occupied_cells()
            # Ensure food doesn't spawn immediately on the head of the snake that just ate
            if agent_that_ate and agent_that_ate.snake.is_alive:
                occupied.add(agent_that_ate.snake.get_head())
            self.environment.place_food(occupied)
            if self.debug_mode and self.environment.food_pos:
                print(f"[GAME] New food placed at {self.environment.food_pos}")

    def _update(self) -> None:
        """Updates the game state by calling modularized helper methods."""
        if self.game_over_flag:
            return

        # Stage 0: Identify active agents (also checks for immediate game over if none left)
        active_agents = self._get_active_agents()
        if (
            not active_agents or self.game_over_flag
        ):  # Check flag again as _get_active_agents might set it
            return  # Exit if no agents or game ended

        # Stage 0.5: Log step and current lengths
        self._log_step_and_lengths(active_agents)

        # Stage 1: Decide Next Moves
        intended_next_positions = self._decide_agent_moves(active_agents)

        # Stage 2: Detect Collisions
        collisions_this_step = self._detect_collisions(
            active_agents, intended_next_positions
        )

        # Stage 3: Apply Penalties and Log Deaths
        # No need to store agents_killed_this_turn currently
        self._apply_penalties_and_log_deaths(collisions_this_step)

        # Stage 4: Execute Valid Moves & Handle Food
        food_eaten_this_step, agent_that_ate = self._execute_moves_and_handle_food(
            active_agents, intended_next_positions, collisions_this_step
        )

        # Stage 5: Check Game Over Conditions (after moves/penalties)
        self._check_game_over()

        # Stage 6: Place New Food (if necessary and game not over)
        self._place_new_food_if_needed(
            food_eaten_this_step, collisions_this_step, agent_that_ate
        )

    def _draw(self) -> None:
        if self.no_visualization or not self.screen or not pygame.display.get_init():
            return

        self.screen.fill(BLACK)
        self.environment.draw(self.screen)

        for agent in self.agents:
            agent.snake.draw(self.screen, self.environment.cell_size)

        score_y = 5
        for i, agent in enumerate(self.agents):
            agent_id = self._get_agent_id_str(agent)
            Strategy_name = agent.Strategy.__class__.__name__.replace("Strategy", "")
            n_step = agent.n_step_computation
            length = self.metrics_tracker.final_length.get(
                agent_id, len(agent.snake.body)
            )
            status = "Alive" if agent.snake.is_alive else "Dead"
            score = self.metrics_tracker.food_eaten_count.get(agent_id, 0)
            text_color = agent.snake.color if agent.snake.is_alive else WHITE
            status_text = f"{agent_id} ({Strategy_name},N={n_step}) | Food: {score} | Len: {length} | {status}"
            status_surface = self.font.render(status_text, True, text_color)
            self.screen.blit(status_surface, (5, score_y))
            score_y += 18

        if self.game_over_flag:
            final_winner_display = self.metrics_tracker.winner
            over_text = "GAME OVER!"
            over_text_lines = [over_text]
            if final_winner_display != "None":
                if "Draw" in final_winner_display:
                    over_text_lines.append(final_winner_display)
                else:
                    over_text_lines.append(f"Winner: {final_winner_display}")
            if not self.no_visualization:
                over_text_lines.append("Press R to Restart, ESC to Quit")

            large_font = pygame.font.SysFont(None, 60)
            small_font = pygame.font.SysFont(None, 30)
            total_height = (
                large_font.get_height()
                + (len(over_text_lines) - 1) * small_font.get_height()
            )
            start_y = (self.game_height // 2) - (total_height // 2)
            current_y = start_y
            for i, line in enumerate(over_text_lines):
                font = large_font if i == 0 else small_font
                color = RED if i == 0 else WHITE
                surface = font.render(line, True, color)
                rect = surface.get_rect(
                    center=(self.game_width // 2, current_y + font.get_height() // 2)
                )
                bg_rect = rect.inflate(10, 10)
                s = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
                s.fill((0, 0, 0, 180))
                self.screen.blit(s, bg_rect.topleft)
                self.screen.blit(surface, rect)
                current_y += font.get_height()

        pygame.display.flip()

    def run(self, game_speed: int = 10) -> Tuple[str, MetricsTracker]:
        """Runs the game loop."""
        self.restart_requested = False
        self.quit_requested = False
        self.game_over_flag = False

        game_running = True
        while game_running:
            self._handle_input()
            if self.quit_requested:
                game_running = False
                break
            if self.restart_requested:
                game_running = False
                break

            if not self.game_over_flag:
                self._update()

            self._draw()

            if not self.no_visualization:
                self.clock.tick(game_speed)

            # Exit loop conditions
            if (
                self.game_over_flag and self.no_visualization
            ):  # End immediately if no viz
                game_running = False
            # If viz is on, loop continues until R/ESC handled by _handle_input

        # --- Post-Loop Cleanup ---
        if not self.no_visualization and pygame.display.get_init():
            pygame.quit()  # Quit pygame instance if it was open

        # --- Return Status ---
        if self.quit_requested:
            return "QUIT", self.metrics_tracker
        elif self.restart_requested:
            return "RESTART", self.metrics_tracker
        else:
            return "ENDED", self.metrics_tracker

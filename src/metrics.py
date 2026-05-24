import time
from collections import defaultdict


class MetricsTracker:
    """Tracks game events and agent statistics for a single game run."""

    def __init__(self, agent_ids: list[str]) -> None:
        """Initialize the metrics tracker."""
        self.start_time: float = time.time()
        self.end_time: float | None = None
        self.game_step: int = 0
        self.agent_ids: list[str] = list(agent_ids)

        # --- Data Storage ---
        self.events: list[dict] = []
        self.length_history: dict[str, list[tuple[int, int]]] = {
            agent_id: [] for agent_id in self.agent_ids
        }
        self.final_status: dict[str, str] = {
            agent_id: "Unknown" for agent_id in self.agent_ids
        }
        self.final_length: dict[str, int] = {agent_id: 0 for agent_id in self.agent_ids}
        self.food_eaten_count: dict[str, int] = {
            agent_id: 0 for agent_id in self.agent_ids
        }
        self.winner: str = "None"

    def log_step(self) -> None:
        """Increments the game step counter."""
        self.game_step += 1

    def log_initial_lengths(self, agent_lengths_dict: dict[str, int]) -> None:
        """Logs the starting lengths of all agents at step 0."""
        if self.game_step == 0:
            for agent_id, length in agent_lengths_dict.items():
                if agent_id in self.agent_ids:
                    self.length_history[agent_id].append((0, length))
                    self.final_length[agent_id] = length
                    self._log_event("initial_length", agent_id=agent_id, length=length)
                else:
                    print(
                        f"[Metrics WARN] Tried to log initial length for unknown agent_id: {agent_id}"
                    )
        else:
            print("[Metrics WARN] Tried to log initial lengths after game step 0.")

    def log_agent_length(self, agent_id: str, length: int) -> None:
        """Logs the length of a specific agent at the current step."""
        if agent_id in self.length_history:
            self.final_length[agent_id] = length
            if (
                self.length_history[agent_id]
                and self.length_history[agent_id][-1][0] == self.game_step
            ):
                self.length_history[agent_id][-1] = (self.game_step, length)
            else:
                self.length_history[agent_id].append((self.game_step, length))
        else:
            print(
                f"[Metrics WARN] Attempted to log length for unknown agent_id: {agent_id}"
            )

    def _log_event(self, event_type: str, **details: dict) -> None:
        """Internal helper to log an event with timestamp and step."""
        event_data = {
            "step": self.game_step,
            "time": time.time() - self.start_time,
            "type": event_type,
            **details,
        }
        self.events.append(event_data)

    def log_collision(
        self, agent_id: str, collision_type: str, target: str | None = None
    ) -> None:
        """Logs a collision event."""
        details = {"agent_id": agent_id, "collision_type": collision_type}
        if target:
            details["target_agent_id"] = target
        self._log_event("collision", **details)

    def log_food_eaten(self, agent_id: str, food_pos: tuple[int, int]) -> None:
        """Logs a food eaten event."""
        if agent_id in self.food_eaten_count:
            self.food_eaten_count[agent_id] += 1
        self._log_event("food_eaten", agent_id=agent_id, position=food_pos)

    def log_death(self, agent_id: str, reason: str) -> None:
        """Logs an agent death event."""
        if agent_id in self.final_status:
            self.final_status[agent_id] = f"Died ({reason} at step {self.game_step})"
        self._log_event("death", agent_id=agent_id, reason=reason)

    def log_penalty(self, agent_id: str, amount: int, new_length: int) -> None:
        """Logs when an agent loses length due to a penalty."""
        if agent_id in self.final_length:
            self.final_length[agent_id] = new_length
        self._log_event(
            "penalty", agent_id=agent_id, amount=amount, new_length=new_length
        )

    def log_game_end(self, winner_info: str) -> None:
        """Logs the end of the game."""
        self.end_time = time.time()
        self.winner = winner_info
        for agent_id in self.agent_ids:
            if self.final_status[agent_id] == "Unknown":
                if self.final_length[agent_id] > 0:
                    self.final_status[agent_id] = "Survived"
                else:
                    self.final_status[agent_id] = (
                        f"Died (End of game at step {self.game_step})"
                    )

        self._log_event("game_end", winner=winner_info)

    def get_collision_stats(self) -> dict:
        """Calculates statistics about collisions from logged events."""
        stats = {
            "total_collisions": 0,
            "by_type": defaultdict(int),
            "by_agent": {agent_id: defaultdict(int) for agent_id in self.agent_ids},
            "head_on_pairs": defaultdict(int),
        }
        head_on_events_this_step = {}

        for event in self.events:
            if event["type"] == "collision":
                stats["total_collisions"] += 1
                ctype = event["collision_type"]
                agent_id = event["agent_id"]

                stats["by_type"][ctype] += 1
                if agent_id in stats["by_agent"]:
                    stats["by_agent"][agent_id][ctype] += 1

                if ctype == "head-on" and "target_agent_id" in event:
                    target_id = event["target_agent_id"]
                    step = event["step"]
                    pair = tuple(sorted((agent_id, target_id)))

                    if step not in head_on_events_this_step:
                        head_on_events_this_step[step] = set()

                    if pair not in head_on_events_this_step[step]:
                        stats["head_on_pairs"][pair] += 1
                        head_on_events_this_step[step].add(pair)

        return stats

    def get_final_summary_data(self) -> dict:
        """Returns key metrics for this game run, suitable for aggregation."""
        if not self.end_time:
            self.end_time = time.time()

        collision_stats = self.get_collision_stats()

        summary = {
            "duration": self.end_time - self.start_time,
            "steps": self.game_step,
            "winner": self.winner,
            "total_collisions": collision_stats["total_collisions"],
            "collisions_by_type": dict(collision_stats["by_type"]),
            "agent_data": {},
        }

        for agent_id in self.agent_ids:
            agent_summary = {
                "final_length": self.final_length.get(agent_id, 0),
                "final_status": self.final_status.get(agent_id, "Unknown"),
                "food_eaten": self.food_eaten_count.get(agent_id, 0),
                "collisions_initiated": dict(
                    collision_stats["by_agent"].get(agent_id, {})
                ),
            }
            summary["agent_data"][agent_id] = agent_summary

        return summary

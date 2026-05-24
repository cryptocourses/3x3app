from typing import List, Tuple

# Colors
WHITE: Tuple[int, int, int] = (255, 255, 255)
BLACK: Tuple[int, int, int] = (0, 0, 0)
RED: Tuple[int, int, int] = (213, 50, 80)  # Food & Penalty Text
GREEN1: Tuple[int, int, int] = (0, 170, 110)  # Snake 1 color
BLUE1: Tuple[int, int, int] = (0, 110, 170)  # Snake 2 color
OBSTACLE_COLOR: Tuple[int, int, int] = (100, 100, 100)
HEAD_COLOR_FACTOR: float = 0.7  # Slightly darker head
DEAD_COLOR_BODY: Tuple[int, int, int] = (80, 80, 80)
DEAD_COLOR_HEAD: Tuple[int, int, int] = (50, 50, 50)

# Directions (using tuples for easier calculations)
UP: Tuple[int, int] = (0, -1)
DOWN: Tuple[int, int] = (0, 1)
LEFT: Tuple[int, int] = (-1, 0)
RIGHT: Tuple[int, int] = (1, 0)
DIRECTIONS: List[Tuple[int, int]] = [UP, DOWN, LEFT, RIGHT]


# --- Helper Functions ---
def add_tuples(t1: Tuple[int, int], t2: Tuple[int, int]) -> Tuple[int, int]:
    """Add two tuples component-wise."""
    return (t1[0] + t2[0], t1[1] + t2[1])


def sub_tuples(t1: Tuple[int, int], t2: Tuple[int, int]) -> Tuple[int, int]:
    """Subtract two tuples component-wise."""
    return (t1[0] - t2[0], t1[1] - t2[1])


def manhattan_distance(p1: Tuple[int, int], p2: Tuple[int, int]) -> int:
    """Manhattan distance between two points."""
    return abs(p1[0] - p2[0]) + abs(p1[1] - p2[1])


def darken_color(color: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    """Darken a color by a factor."""
    return tuple(max(0, int(c * factor)) for c in color)


def get_agent_id(agent: object, agents_list: List[object]) -> str:
    """Get the ID of an agent."""
    try:
        return f"P{agents_list.index(agent) + 1}"
    except ValueError:
        return "UnknownAgent"

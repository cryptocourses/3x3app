from collections import deque

from src.environment import Environment
import random
import heapq


class Strategy:
    def compute_path(
            self,
            environment: Environment,
            start_pos: tuple,
            goal_pos: tuple,
            agent_snake_body: deque,
            all_snake_bodies: list,
    ) -> list:
        """
        Computes a path using random actions.

        Args:
            environment (Environment): The environment to search
            start_pos (tuple): The starting position
            goal_pos (tuple): The goal position
            agent_snake_body (deque): The body of the agent snake
            all_snake_bodies (list[deque]): A list of body deques for all snakes

        Returns:
            list[tuple] | None: The shortest path from start_pos to goal_pos as a list of positions
        """
        raise NotImplementedError

    def _reconstruct_path(self, came_from: dict, start: tuple, goal: tuple) -> list:
        """
        Method used in the compute_path methods.
        Computes a path between start and goal by iterating came_from.

        Returns:
            list[tuple] | None: Path between start and goal.
        """
        path = []
        current = goal
        try:
            while current != start:
                if current not in came_from:
                    return None
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path
        except Exception:
            return None


class ReflexStrategy(Strategy):
    def compute_path(
            self,
            environment: Environment,
            start_pos: tuple,
            goal_pos: tuple,
            agent_snake_body: deque,
            all_snake_bodies: list[deque],
    ) -> list[tuple] | None:
        neighbors = environment.get_neighbors(start_pos)

        # just shuffle neighbors to make it random
        random.shuffle(neighbors)

        for neighbor in neighbors:
            # environment.is_valid checks for everything around so other snakes, walls, obstacles, etc
            if environment.is_valid(neighbor, agent_snake_body, all_snake_bodies):
                return [neighbor]

        return None


class BFSStrategy(Strategy):
    def compute_path(
            self,
            environment: Environment,  # The environment to search
            start_pos: tuple,  # The starting position
            goal_pos: tuple,  # The goal position
            agent_snake_body: deque,  # The body of the agent snake
            all_snake_bodies: list[deque],  # A list of body deques for all snakes
    ) -> list[tuple] | None:
        """
        Computes a path using Breadth First Search.

        Args:
            environment (Environment): The environment to search
            start_pos (tuple): The starting position
            goal_pos (tuple): The goal position
            agent_snake_body (deque): The body of the agent snake
            all_snake_bodies (list[deque]): A list of body deques for all snakes

        Returns:
            list[tuple] | None: The shortest path from start_pos to goal_pos as a list of positions
        """
        queue = deque([(start_pos, [start_pos])])  # Queue of (position, path)
        visited = {start_pos}  # Set of visited positions
        came_from = {start_pos: None}  # Dict of position -> previous position
        while queue:  # As long as there are elements in the queue
            current_pos, _ = queue.popleft()  # Get the current position and its path
            if current_pos == goal_pos:
                return self._reconstruct_path(
                    came_from, start_pos, goal_pos
                )  # Use this to return the wanted path
            neighbors = environment.get_neighbors(
                current_pos
            )  # Get the neighbors of current_pos
            for neighbor in neighbors:
                if neighbor not in visited and environment.is_valid(
                        neighbor, agent_snake_body, all_snake_bodies
                ):  # Check if neighbor is valid
                    visited.add(neighbor)  # Mark as visited
                    came_from[neighbor] = current_pos  # Store the previous position
                    queue.append((neighbor, None))  # Add to the queue
        return None  # No path found


class DFSStrategy(Strategy):
    def compute_path(
            self,
            environment: Environment,
            start_pos: tuple,
            goal_pos: tuple,
            agent_snake_body: deque,
            all_snake_bodies: list[deque],
    ) -> list[tuple] | None:
        stack = [start_pos]
        visited = {start_pos}
        came_from = {start_pos: None}

        while stack:
            current = stack.pop()  # iterating through the stack

            if current == goal_pos:
                return self._reconstruct_path(came_from, start_pos, goal_pos)  # if we got there, just return the path

            for neighbor in environment.get_neighbors(
                    current):  # now we iterate through possible moves from the current position, planning the moves
                if neighbor not in visited and environment.is_valid(
                        neighbor, agent_snake_body, all_snake_bodies
                ):  # if the neighbor is not in visited and is valid (not in the wall body or obstacle), append him
                    visited.add(neighbor)
                    came_from[neighbor] = current
                    stack.append(neighbor)
        return None


class UCSStrategy(Strategy):
    def compute_path(
            self,
            environment: Environment,
            start_pos: tuple,
            goal_pos: tuple,
            agent_snake_body: deque,
            all_snake_bodies: list[deque],
    ) -> list[tuple] | None:
        # we use priority queue here
        pq = [(0, start_pos)]

        came_from = {start_pos: None}
        cost_so_far = {start_pos: 0}

        while pq:
            # we pop the node with lowest cost
            current_cost, current = heapq.heappop(pq)

            # check for the goal
            if current == goal_pos:
                # we build the list of coordinates with parent method
                return self._reconstruct_path(came_from, start_pos, goal_pos)

            for neighbor in environment.get_neighbors(current):
                new_cost = current_cost + 1  # uniform step cost

                # if this choice was not before or there is a cheaper way
                if neighbor not in cost_so_far or new_cost < cost_so_far[neighbor]:
                    # make sure its safe
                    if environment.is_valid(neighbor, agent_snake_body, all_snake_bodies):
                        cost_so_far[neighbor] = new_cost
                        came_from[neighbor] = current
                        heapq.heappush(pq, (new_cost, neighbor))

        return None  # return none if no path to the food 
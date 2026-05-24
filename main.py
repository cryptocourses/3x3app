import random
import sys
import time
from collections import defaultdict

import numpy as np

from src.game import Game
from src.strategy import BFSStrategy, DFSStrategy, UCSStrategy, ReflexStrategy

# --- Configuration ---
CONFIG = {
    "GRID_WIDTH": 15,
    "GRID_HEIGHT": 15,
    "CELL_SIZE": 30,
    "NUM_AGENTS": 2,
    "AGENT_POLICIES": [
        UCSStrategy(),
        BFSStrategy()
    ],
    "AGENT_N_STEPS": [
        1,
        1,
    ],
    "INITIAL_SNAKE_LENGTH": 3,
    "GAME_SPEED": 5,
    "NUM_OBSTACLES": 2,
    "LENGTH_PENALTY": 4,
    "MIN_SNAKE_LENGTH": 2,
    "NUM_TRIALS": 1,  
    "NO_VISUALIZATION": False,  # Set to False to see the games run
    "DEBUG_MODE": False,
}


# --- Statistics Aggregation ---
def aggregate_stats(all_metrics_data: list, num_trials: int, agent_ids: list) -> None:
    """Prints aggregate statistics from multiple trials, including per-agent collisions.

    Parameters:
    all_metric_data (list): List of the results obtained, where each entry is a trial (a complete game). For a given trial, statistics such as "duration", "steps", "winner", "total_collisions" can be accessed.
    num_trials (int): Number of trials actually ran to obtain the results.
    agent_ids (list): agent(s) ID(s) from which the statistics are extracted, allowing to ignore some players to focus on the performance of others.

    Returns:
    Print the statistics in the terminal. Can pip to a file.
    """

    if not all_metrics_data:
        print("No metrics data collected to aggregate.")
        return

    print(f"\n--- Aggregate Statistics ({num_trials} Trials) ---")

    # --- Initialize Data Lists ---
    all_durations = []
    all_steps = []
    all_winners = []
    all_total_collisions = []
    agg_collisions_by_type = defaultdict(list)
    agent_final_lengths = {agent_id: [] for agent_id in agent_ids}
    agent_food_eaten = {agent_id: [] for agent_id in agent_ids}
    agent_wins = {agent_id: 0 for agent_id in agent_ids}
    draws = 0
    agent_survival_rate = {agent_id: 0 for agent_id in agent_ids}
    agent_collisions_initiated = {agent_id: defaultdict(list) for agent_id in agent_ids}

    # --- Collect Data ---
    for data in all_metrics_data:
        all_durations.append(data["duration"])
        all_steps.append(data["steps"])
        all_winners.append(data["winner"])
        all_total_collisions.append(data["total_collisions"])

        for c_type, count in data["collisions_by_type"].items():
            agg_collisions_by_type[c_type].append(count)

        winner_str = str(data["winner"]).lower()
        is_draw = "draw" in winner_str or "none" in winner_str

        if is_draw:
            draws += 1
        else:
            for agent_id in agent_ids:
                if agent_id in data["winner"]:
                    agent_wins[agent_id] += 1
                    break  # Only count one winner per game

        for agent_id, agent_data in data["agent_data"].items():
            if agent_id in agent_ids:
                agent_final_lengths[agent_id].append(agent_data["final_length"])
                agent_food_eaten[agent_id].append(agent_data["food_eaten"])
                if "survived" in agent_data["final_status"].lower():
                    agent_survival_rate[agent_id] += 1
                # Collect per-agent collision counts for each trial
                for c_type, count in agent_data["collisions_initiated"].items():
                    agent_collisions_initiated[agent_id][c_type].append(count)

    # --- Calculate and Print Stats ---
    print("\nOverall Game Stats:")
    print(
        f"  Avg Duration: {np.mean(all_durations):.2f}s (StdDev: {np.std(all_durations):.2f})"
    )
    print(f"  Avg Steps: {np.mean(all_steps):.1f} (StdDev: {np.std(all_steps):.1f})")
    print(
        f"  Avg Total Collisions: {np.mean(all_total_collisions):.1f} (StdDev: {np.std(all_total_collisions):.1f})"
    )

    print("\nWin/Draw Distribution:")
    print(f"  Draws: {draws} ({draws / num_trials:.1%})")
    for agent_id in agent_ids:
        wins = agent_wins[agent_id]
        print(f"  {agent_id} Wins: {wins} ({wins / num_trials:.1%})")

    print("\nCollision Type Averages (Overall per game):")
    all_collision_types = set(agg_collisions_by_type.keys())
    for agent_data in agent_collisions_initiated.values():
        all_collision_types.update(agent_data.keys())

    for c_type in sorted(list(all_collision_types)):
        # Calculate overall average for this type
        counts = agg_collisions_by_type.get(c_type, [])
        full_counts = counts + [0] * (num_trials - len(counts))  # Pad with zeros
        print(
            f"  - {c_type.capitalize()}: Avg {np.mean(full_counts):.2f} (StdDev: {np.std(full_counts):.2f})"
        )

    print("\nAgent Stats & Collisions Initiated (Averages per game):")
    for agent_id in agent_ids:
        print(f"  --- {agent_id} ---")
        lengths = agent_final_lengths[agent_id]
        food = agent_food_eaten[agent_id]
        survival = agent_survival_rate[agent_id] / num_trials
        print(
            f"    Avg Final Length: {np.mean(lengths):.1f} (StdDev: {np.std(lengths):.1f})"
        )
        print(f"    Avg Food Eaten: {np.mean(food):.1f} (StdDev: {np.std(food):.1f})")
        print(f"    Survival Rate: {survival:.1%}")

        print(f"    Collisions Initiated by {agent_id}:")
        agent_collisions = agent_collisions_initiated[agent_id]
        if not agent_collisions:
            print("      None")
        else:
            for c_type in sorted(
                list(all_collision_types)
            ):  # Iterate through all possible types
                counts = agent_collisions.get(
                    c_type, []
                )  # Get counts for this agent and type
                full_counts = counts + [0] * (
                    num_trials - len(counts)
                )  # Pad with zeros
                # Only print if the agent ever initiated this type or it's a known type
                if np.mean(full_counts) > 0 or c_type in agent_collisions:
                    print(
                        f"      - {c_type.capitalize()}: Total: {np.sum(full_counts)}, Avg {np.mean(full_counts):.2f} (StdDev: {np.std(full_counts):.2f})"
                    )


def run_experiments() -> None:
    """Run the game CONFIG["NUM_TRIALS"] times and then use the trials to produce statistics, printed using aggregate_stats function."""

    num_trials = CONFIG["NUM_TRIALS"]
    NO_VISUALIZATION = CONFIG["NO_VISUALIZATION"]
    all_game_metrics_data = []

    print(f"Starting {num_trials} trials...")
    start_time_multi = time.time()

    for i in range(num_trials):
        trial_num = i + 1
        print(f"\n----- Starting Trial {trial_num}/{num_trials} -----")
        try:  #
            game = Game(
                width=CONFIG["GRID_WIDTH"],
                height=CONFIG["GRID_HEIGHT"],
                cell_size=CONFIG["CELL_SIZE"],
                num_obstacles=CONFIG["NUM_OBSTACLES"],
                num_agents=CONFIG["NUM_AGENTS"],
                policies=CONFIG["AGENT_POLICIES"],
                n_steps=CONFIG["AGENT_N_STEPS"],
                initial_length=CONFIG["INITIAL_SNAKE_LENGTH"],
                length_penalty_val=CONFIG["LENGTH_PENALTY"],
                min_snake_len_val=CONFIG["MIN_SNAKE_LENGTH"],
                no_visualization=NO_VISUALIZATION,
                debug_mode=CONFIG["DEBUG_MODE"],
            )

            speed = 0 if NO_VISUALIZATION else CONFIG["GAME_SPEED"]
            status, metrics_tracker = game.run(game_speed=speed)

            all_game_metrics_data.append(metrics_tracker.get_final_summary_data())

            print(f"----- Trial {trial_num} Ended (Status: {status}) -----")

            if status == "QUIT":
                print("Quit requested during interactive run. Stopping trials.")
                break

        except Exception as e:
            print(f"[ERROR] Trial {trial_num} failed: {e}")
            import traceback

            traceback.print_exc()
            # break #

    end_time_multi = time.time()
    print("\n----- Multi-Trial Run Complete -----")
    completed_trials = len(all_game_metrics_data)
    print(
        f"Total time for {completed_trials} trials: {end_time_multi - start_time_multi:.2f} seconds"
    )

    # --- Aggregate and Display Statistics ---
    if all_game_metrics_data:
        agent_ids_list = list(all_game_metrics_data[-1].get("agent_data", {}).keys())
        if agent_ids_list:
            aggregate_stats(all_game_metrics_data, completed_trials, agent_ids_list)
        else:
            print("Could not determine agent IDs for aggregation.")

    print("\nExiting program.")
    sys.exit()


def set_seed(seed: int) -> None:
    """Sets a seed for reproducibility"""
    random.seed(seed)
    np.random.seed(seed)


if __name__ == "__main__":
    seed = 424242
    set_seed(seed)
    run_experiments()

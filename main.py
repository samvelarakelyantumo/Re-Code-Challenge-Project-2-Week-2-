import argparse
import sys
from dataclasses import replace

from config import (
    CONFIG_FILE, load_config, save_config, update_config, parse_value, describe,
)
from history import (
    load_history, record_run, get_run, format_history, format_comparison,
)
from node import Node
from plan import generate_plan, format_plan, format_earliest, save_plan_json, save_plan_csv
from registry import (
    add_node,
    remove_node,
    show_nodes,
    add_edge,
    remove_edge,
    update_node,
    next_id,
)
from storage import load_nodes, save_nodes


def ask_weight(prompt="Enter weight: "):
    text = input(prompt)
    try:
        return float(text)
    except ValueError:
        raise ValueError("Weight must be a number")


def ask_id(prompt):
    text = input(prompt).strip()
    try:
        return int(text)
    except ValueError:
        raise ValueError("ID must be a whole number")


def ask_ids(prompt):
    """Read IDs separated by spaces or commas. Empty line = empty list."""
    parts = input(prompt).replace(",", " ").split()
    try:
        return [int(p) for p in parts]
    except ValueError:
        raise ValueError("IDs must be whole numbers")


# ---- actions (used by both the commands and the menu) ----

def do_add(nodes, label, weight, filename):
    node_id = next_id(nodes)
    add_node(nodes, Node(node_id, label, weight))
    save_nodes(nodes, filename)
    print(f"Added with ID {node_id}.")


def do_remove(nodes, node_id, filename):
    if remove_node(nodes, node_id):
        save_nodes(nodes, filename)
        print("Removed successfully.")
    else:
        print("Not found.")


def do_link(nodes, node_id, parent_id, filename):
    if add_edge(nodes, node_id, parent_id):
        save_nodes(nodes, filename)
        print("Link added successfully.")
    else:
        print("That link already exists.")


def do_unlink(nodes, node_id, parent_id, filename):
    if remove_edge(nodes, node_id, parent_id):
        save_nodes(nodes, filename)
        print("Link removed.")
    else:
        print("That link does not exist.")


def do_schedule(nodes, config, save=True):
    """Build the plan, show it, and (optionally) save it and store it in history."""
    if not nodes:
        print("Nothing added yet")
        return

    plan = generate_plan(nodes, config)
    print(format_plan(plan, config))

    if save:
        save_plan_json(plan, config.output_file)
        save_plan_csv(plan, config.csv_file)
        entry, added = record_run(plan, config.history_file, config.history_limit)
        print(f"\nSaved to {config.output_file} and {config.csv_file}.")
        if added:
            print(f"Stored as run {entry['run']} in {config.history_file}.")
        else:
            print(f"Same as run {entry['run']} (unchanged), history not extended.")


def do_update(nodes, node_id, weight, deps, filename, config):
    update_node(nodes, node_id, weight, deps)   # raises if invalid, changes nothing
    save_nodes(nodes, filename)
    print(f"Unit {node_id} updated. Regenerating the plan...")
    do_schedule(nodes, config)


def do_compare(config, run_a=None, run_b=None):
    history = load_history(config.history_file)
    if run_a is None and run_b is None:
        if len(history) < 2:
            print("Need at least two stored runs to compare.")
            return
        old, new = history[-2], history[-1]
    elif run_a is not None and run_b is not None:
        old, new = get_run(history, run_a), get_run(history, run_b)
    else:
        raise ValueError("Give two run numbers, or none for the last two")
    print(format_comparison(old, new))


def do_config(config, config_file, action, key, value):
    if action == "set":
        if key is None or value is None:
            raise ValueError("Usage: config set <name> <value>")
        config = update_config(config, key, value)
        save_config(config, config_file)
        print(f"Saved to {config_file}.")
    print("Settings:")
    print(describe(config))
    return config


# ---- interactive menu (no arguments) ----

def run_menu(nodes, filename, config, config_file):
    while True:
        print("\n--- Menu ---")
        print("1. Add node")
        print("2. Remove node")
        print("3. List nodes")
        print("4. Add link")
        print("5. Remove link")
        print("6. Update node (weight / dependencies)")
        print("7. Show schedule")
        print("8. Show earliest start times")
        print("9. Settings")
        print("10. Run history")
        print("11. Compare last two runs")
        print("12. Exit")

        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                label = input("Enter label: ")
                weight = ask_weight()
                do_add(nodes, label, weight, filename)

            elif choice == "2":
                node_id = ask_id("Enter ID to remove: ")
                do_remove(nodes, node_id, filename)

            elif choice == "3":
                show_nodes(nodes)

            elif choice == "4":
                node_id = ask_id("Enter the ID that needs another: ")
                parent_id = ask_id("Enter the required ID: ")
                do_link(nodes, node_id, parent_id, filename)

            elif choice == "5":
                node_id = ask_id("Enter the ID that needs another: ")
                parent_id = ask_id("Enter the required ID to remove: ")
                do_unlink(nodes, node_id, parent_id, filename)

            elif choice == "6":
                node_id = ask_id("Enter ID to update: ")
                text = input("New weight (empty = keep): ").strip()
                weight = float(text) if text else None
                deps = None
                if input("Change dependencies? (y/n): ").strip().lower() == "y":
                    deps = ask_ids("New full list of required IDs (empty = none): ")
                do_update(nodes, node_id, weight, deps, filename, config)

            elif choice == "7":
                do_schedule(nodes, config)

            elif choice == "8":
                print(format_earliest(nodes))

            elif choice == "9":
                config = do_config(config, config_file, "show", None, None)
                key = input("Setting to change (empty = none): ").strip()
                if key:
                    value = input("New value: ")
                    config = do_config(config, config_file, "set", key, value)

            elif choice == "10":
                print(format_history(load_history(config.history_file)))

            elif choice == "11":
                do_compare(config)

            elif choice == "12":
                print("Goodbye!")
                break

            else:
                print("Invalid option.")

        except ValueError as error:
            print("Error:", error)


# ---- argparse ----

def build_parser():
    parser = argparse.ArgumentParser(
        description="Run without a command to open the interactive menu."
    )
    parser.add_argument(
        "--file", default="data.json",
        help="JSON data file (default: data.json)",
    )
    parser.add_argument(
        "--config", default=CONFIG_FILE,
        help=f"settings file (default: {CONFIG_FILE})",
    )

    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="add a node")
    p_add.add_argument("label", help='label, in quotes if it has spaces')
    p_add.add_argument("weight", type=float, help="positive number")

    p_remove = sub.add_parser("remove", help="remove a node")
    p_remove.add_argument("node_id", type=int, help="ID of the node")

    sub.add_parser("list", help="list all nodes")

    p_link = sub.add_parser("link", help="node X needs node Y to be done first")
    p_link.add_argument("node_id", type=int, help="the node that waits (X)")
    p_link.add_argument("needs_id", type=int, help="the node that must be done first (Y)")

    p_unlink = sub.add_parser("unlink", help="remove the 'X needs Y' link")
    p_unlink.add_argument("node_id", type=int, help="the node that waits (X)")
    p_unlink.add_argument("needs_id", type=int, help="the required node (Y)")

    p_update = sub.add_parser(
        "update", help="change weight and/or dependencies, then rebuild the plan"
    )
    p_update.add_argument("node_id", type=int, help="ID of the node")
    p_update.add_argument("--weight", type=float, help="new weight")
    p_update.add_argument(
        "--deps", type=int, nargs="*", default=None,
        help="new FULL list of required IDs (give none to clear)",
    )

    p_sched = sub.add_parser("schedule", help="build, show and save the plan")
    p_sched.add_argument("--limit", help="parallel limit for this run (number or 'none')")
    p_sched.add_argument("--tie-break", help="tie-break rule for this run")
    p_sched.add_argument("--no-save", action="store_true",
                         help="only show the plan, do not write files or history")

    sub.add_parser("earliest", help="earliest possible start of each node (no limit)")

    p_conf = sub.add_parser("config", help="show or change scheduling settings")
    p_conf.add_argument("action", nargs="?", choices=["show", "set"], default="show")
    p_conf.add_argument("key", nargs="?")
    p_conf.add_argument("value", nargs="?")

    sub.add_parser("history", help="list stored runs")

    p_cmp = sub.add_parser("compare", help="compare two stored runs (default: last two)")
    p_cmp.add_argument("run_a", type=int, nargs="?")
    p_cmp.add_argument("run_b", type=int, nargs="?")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        config = load_config(args.config)

        # commands that do not need the node file
        if args.command == "config":
            do_config(config, args.config, args.action, args.key, args.value)
            return
        if args.command == "history":
            print(format_history(load_history(config.history_file)))
            return
        if args.command == "compare":
            do_compare(config, args.run_a, args.run_b)
            return

        nodes = load_nodes(args.file)

        if args.command is None:
            run_menu(nodes, args.file, config, args.config)
        elif args.command == "add":
            do_add(nodes, args.label, args.weight, args.file)
        elif args.command == "remove":
            do_remove(nodes, args.node_id, args.file)
        elif args.command == "list":
            show_nodes(nodes)
        elif args.command == "link":
            do_link(nodes, args.node_id, args.needs_id, args.file)
        elif args.command == "unlink":
            do_unlink(nodes, args.node_id, args.needs_id, args.file)
        elif args.command == "update":
            do_update(nodes, args.node_id, args.weight, args.deps, args.file, config)
        elif args.command == "schedule":
            if args.limit is not None:
                config = replace(config, max_parallel=parse_value("max_parallel", args.limit))
            if args.tie_break is not None:
                config = replace(config, tie_break=args.tie_break)
            do_schedule(nodes, config, save=not args.no_save)
        elif args.command == "earliest":
            print(format_earliest(nodes))

    except ValueError as error:
        print("Error:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()

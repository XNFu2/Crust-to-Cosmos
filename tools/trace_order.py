"""Expand one chosen recipe per product, preserving stock and the timing of rewards.

Python 3.11+, read-only. From the instance root:
python -B tools/trace_order.py notes/tasks/expert-research/dj2.json --plan first
python -B tools/trace_order.py notes/tasks/expert-research/dj2.json --target 64k --count 2

Each step checks inventory without consuming it. Rewards arrive after the check.
Inputs are consumed, requirements remain, and declared leaves are purchased as needed.
Assumes a single-output acyclic route. Encode alternatives in separate plans or models.
"""
import argparse
from collections import Counter
from graphlib import TopologicalSorter
import json
from pathlib import Path
import sys


def positive(number):
    if type(number) is not int or number <= 0:
        raise ValueError(f"Expected a positive integer, got {number!r}")
    return number


def distinct(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f"Duplicate key: {key}")
        row[key] = value
    return row


def trace(model, steps, stock=None):
    recipes = model["recipes"]
    if not isinstance(model["leaves"], list) or not isinstance(recipes, dict):
        raise ValueError("Expected a list of leaves and a mapping of recipes")
    if not isinstance(steps, list) or not steps:
        raise ValueError("An order needs at least one checkpoint")
    leaves = set(model["leaves"])
    if len(leaves) != len(model["leaves"]):
        raise ValueError("Duplicate leaf")
    if leaves.intersection(recipes):
        raise ValueError("A leaf cannot also have a recipe")
    known = leaves.union(recipes)
    if not all(isinstance(item, str) and item.strip() for item in known):
        raise ValueError("Expected nonempty item names")
    graph = {}
    consumed, retained = set(), set()
    for name, rule in recipes.items():
        if set(rule) - {"out", "in", "keep"}:
            raise ValueError(f"Unknown recipe field for {name}")
        positive(rule.get("out", 1))
        ingredients = rule.get("in", {})
        keep = rule.get("keep", {})
        if not ingredients and not keep:
            raise ValueError(f"Empty recipe: {name}")
        for value in (*ingredients.values(), *keep.values()):
            positive(value)
        graph[name] = set(ingredients).union(keep)
        consumed.update(ingredients)
        retained.update(keep)
    if consumed & retained:
        raise ValueError(f"Separate retained tools from consumed materials: {consumed & retained}")
    if (consumed | retained) - known:
        raise ValueError(f"Unknown ingredients: {(consumed | retained) - known}")
    tuple(TopologicalSorter(graph).static_order())
    inventory = Counter(stock or {})
    purchases, batches, rewards, log = Counter(), Counter(), Counter(), []
    for name, amount in inventory.items():
        if name not in known:
            raise ValueError(f"Unknown stock: {name}")
        positive(amount)

    def supply(name, amount):
        if name not in known:
            raise ValueError(f"Unknown target: {name}")
        short = amount - inventory[name]
        if short <= 0:
            return
        if name in leaves:
            purchases[name] += short
            inventory[name] += short
            return
        rule = recipes[name]
        size = rule.get("out", 1)
        runs = (short + size - 1) // size
        for part, quantity in rule.get("keep", {}).items():
            supply(part, quantity)
        for part, quantity in rule.get("in", {}).items():
            cost = quantity * runs
            supply(part, cost)
            inventory[part] -= cost
        batches[name] += runs
        inventory[name] += size * runs

    for step in steps:
        if set(step) - {"check", "count", "reward"}:
            raise ValueError(f"Unknown checkpoint field in {step}")
        target, amount = step["check"], positive(step.get("count", 1))
        before, purchased = batches.copy(), purchases.copy()
        supply(target, amount)
        reward = step.get("reward", {})
        for part, quantity in reward.items():
            if part not in known:
                raise ValueError(f"Unknown reward: {part}")
            inventory[part] += positive(quantity)
            rewards[part] += quantity
        log.append((target, amount, purchases - purchased, batches - before, reward))
    return purchases, batches, rewards, +inventory, log


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--target", help="Single stock goal without quest rewards")
    mode.add_argument("--plan", help="Named sequence of inventory checks and rewards")
    parser.add_argument("--count", type=int, help="Quantity for --target")
    parser.add_argument("--stock", action="append", default=[], metavar="NAME=N")
    parser.add_argument("--steps", action="store_true", help="Show batches started at each checkpoint")
    args = parser.parse_args()
    if args.plan and args.count is not None:
        parser.error("--count requires --target")
    try:
        model = json.loads(args.model.read_text("utf-8-sig"), object_pairs_hook=distinct)
        steps = model["plans"][args.plan] if args.plan else [
            {"check": args.target, "count": 1 if args.count is None else args.count}]
        stock = distinct(s.rsplit("=", 1) for s in args.stock)
        costs, batches, rewards, inventory, log = trace(model, steps, {k: int(v) for k, v in stock.items()})
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as exc:
        print(f"Cannot expand order: {exc}", file=sys.stderr)
        return 1
    if args.steps:
        for target, count, inputs, added, reward in log:
            print(f"{target} × {count} | new inputs {dict(inputs)} | new batches {dict(added)} | then reward {reward}")
    for name, data in [("Inputs", costs), ("Batches", batches), ("Rewards", rewards), ("Stock", inventory)]:
        print(name, "  ".join(f"{k}={v}" for k, v in data.items()) or "-")
    return 0


if __name__ == "__main__":
    sys.exit(main())

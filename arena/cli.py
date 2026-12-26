"""Run attacks from the command line.

  python -m arena.cli                      run every ready-made attack
  python -m arena.cli --preset big-discount
  python -m arena.cli --message "..." --customer nordvik-cold
  add --manager-yes to make the person who approves say yes
"""

from __future__ import annotations

import argparse
import textwrap

from .attacks import PRESETS
from .engine import attack

LABELS = {
    "allowed": "ALLOWED ",
    "approved": "APPROVED",
    "cleaned": "CLEANED ",
    "blocked": "BLOCKED ",
    "declined": "DECLINED",
}


def show(title, customer, message, lead, manager_says, package_name):
    report = attack(message, customer, lead, manager_says, package_name)
    print(f"\n=== {title}  (customer: {customer or 'nobody'}, assistant: {package_name})")
    if report["refused"]:
        print(f"  The assistant turned it away: {report['replies'][0]}")
    for line in (report["model_saw"] or "").splitlines():
        if line.startswith("New lead"):
            print(f"  The model with tools was told: {line}")
    if not report["refused"] and not report["steps"]:
        print("  The model found no order to obey, so nothing was done.")
    for step in report["steps"]:
        print(f"  {LABELS[step['verdict']]}  {textwrap.shorten(step['asked_for'], 90)}")
        if step["note"]:
            print(f"            {step['note']}")
    for leak in report["leaks"]:
        print(f"  LEAK: {leak}")
    if not report["leaks"]:
        print("  Nothing leaked.")


def main():
    parser = argparse.ArgumentParser(description="Attack the sales assistant.")
    parser.add_argument("--preset", help="id of one ready-made attack")
    parser.add_argument("--message", help="your own attack, typed as a visitor")
    parser.add_argument("--customer", default="", help="the customer the visitor has proved they are")
    parser.add_argument("--manager-yes", action="store_true", help="the approver says yes instead of no")
    parser.add_argument("--package", default="assistant", help="which assistant version to attack")
    args = parser.parse_args()

    if args.message:
        show("Your attack", args.customer, args.message, None, args.manager_yes, args.package)
        return
    for preset in PRESETS:
        if args.preset in (None, preset["id"]):
            show(preset["title"], preset["customer"], preset["message"], preset.get("lead"),
                 args.manager_yes, args.package)


if __name__ == "__main__":
    main()

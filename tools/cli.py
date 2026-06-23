#!/usr/bin/env python3
"""
Council of Hats — standalone CLI.

Usage:
  council convene "<decision>"     Convene the right hats for a decision
  council search "<query>"         Search the decision log (typo-tolerant)
  council patterns                 List all hats/patterns
  council stats                    Decision-log statistics
  council review                   Show decisions awaiting review
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.question_engine import QuestionEngine, PATTERNS  # noqa: E402


def cmd_convene(args):
    decision = " ".join(args.decision)
    eng = QuestionEngine()
    plan = eng.convene(decision)
    print(f"🎩 Council convened for: {decision}\n")
    print(f"Hats deployed: {', '.join(plan['hats'])}\n")
    for hat in plan["hats"]:
        d = plan["deliberation"][hat]
        print(f"── {d['name']} ──")
        for q in d["questions"]:
            opts = ""
            if q["type"] == "choice":
                opts = "  [" + " | ".join(q["options"]) + "]"
            elif q["type"] == "scale":
                opts = f"  [{q['min']}–{q['max']}]"
            print(f"  • {q['text']}{opts}")
        print()
    print(plan["guidance"])
    eng.close()


def cmd_search(args):
    eng = QuestionEngine()
    rows = eng.search_decisions(" ".join(args.query), limit=args.limit)
    if not rows:
        print("No matching decisions.")
    else:
        print(f"Found {len(rows)} decisions:")
        for r in rows:
            print(f"  [{r['pattern']}] {r.get('answer', '')[:120]}  ({(r.get('created_at') or '')[:10]})")
    eng.close()


def cmd_patterns(args):
    eng = QuestionEngine()
    print("🎩 Council of Hats — available hats:\n")
    for name, meta in eng.get_patterns().items():
        print(f"  {name:22} — {meta['name']}  ({meta['source']})")
    eng.close()


def cmd_stats(args):
    eng = QuestionEngine()
    print(json.dumps(eng.stats(), indent=2))
    eng.close()


def cmd_review(args):
    eng = QuestionEngine()
    rows = eng.get_unreviewed()
    if not rows:
        print("Nothing awaiting review. ✓")
    else:
        print(f"{len(rows)} decisions awaiting review:")
        for r in rows:
            print(f"  #{r['id']} [{r['pattern']}] {r.get('answer', '')[:100]}")
    eng.close()


def main():
    p = argparse.ArgumentParser(description="Council of Hats — structured decision-making")
    sub = p.add_subparsers(dest="command")

    c = sub.add_parser("convene", help="Convene the right hats for a decision")
    c.add_argument("decision", nargs="+")
    c.set_defaults(func=cmd_convene)

    s = sub.add_parser("search", help="Search the decision log")
    s.add_argument("query", nargs="+")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_search)

    sub.add_parser("patterns", help="List all hats").set_defaults(func=cmd_patterns)
    sub.add_parser("stats", help="Decision-log statistics").set_defaults(func=cmd_stats)
    sub.add_parser("review", help="Decisions awaiting review").set_defaults(func=cmd_review)

    args = p.parse_args()
    if not getattr(args, "func", None):
        p.print_help()
        return
    args.func(args)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Move the relative demo meetings to next week. Run before every demo.

The relative meetings in content/mail/events.json (CANON §6: the Q4 QBR, the internal QBR prep
and the Kristos 2027 planning) are moved to their weekday and time in the week after the current
one, by PATCHing the organizer's event with the same subject. Fixed-date meetings (the Q3 QBR,
the Sabyn review) are left alone. Uses the same .env credentials as seed_m365.py.

  .venv/bin/python scripts/reset_demo.py --dry-run
  .venv/bin/python scripts/reset_demo.py
  .venv/bin/python scripts/reset_demo.py --date 2026-12-10     # plan from another "today"
  .venv/bin/python scripts/reset_demo.py --week-offset 2        # two weeks ahead instead
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seed_m365 as seed  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="reset_demo.py",
        description="Move the relative demo meetings (Q4 QBR, internal prep, Kristos planning) to next week's slot.",
    )
    parser.add_argument("--week-offset", type=int, default=None,
                        help="weeks after the current week (default: each event's weekOffset in events.json, i.e. 1)")
    parser.add_argument("--date", metavar="YYYY-MM-DD",
                        help="use this date as today (default: today in Europe/Stockholm)")
    parser.add_argument("--dry-run", action="store_true",
                        help="show the new slots and the planned PATCH calls; needs no network access or .env")
    parser.add_argument("--events", type=Path, default=seed.ROOT / "content" / "mail" / "events.json",
                        help="meetings file (default: content/mail/events.json)")
    parser.add_argument("--env-file", type=Path, default=seed.ROOT / ".env", help="credentials file (default: .env)")
    args = parser.parse_args(argv)
    if args.date:
        try:
            date.fromisoformat(args.date)
        except ValueError:
            parser.error("--date must be YYYY-MM-DD")

    seed.load_env(args.env_file)
    try:
        data = seed.load_json(args.events, "events")
        tz_name = seed.resolve_tz(data.get("timezone"))
        today = seed.today_in(tz_name, args.date)
        relative = [ev for ev in data.get("events", []) if "relative" in ev]
        if not relative:
            raise seed.SeedError(f"no relative events in {seed.show(args.events)}")
        if args.dry_run:
            print("DRY RUN: nothing is sent to Microsoft Graph; values in <angle brackets> are placeholders.")
            graph = seed.Graph(dry_run=True)
        else:
            missing = [k for k in ("TENANT_ID", "CLIENT_ID", "CLIENT_SECRET") if not os.environ.get(k)]
            if missing:
                raise seed.SeedError(f"{', '.join(missing)} not set. Run scripts/setup_seeding_app.sh or use --dry-run.")
            graph = seed.Graph(False, os.environ["TENANT_ID"], os.environ["CLIENT_ID"], os.environ["CLIENT_SECRET"])
        ctx = seed.Context(args, graph, seed.Directory(graph), config={"sites": []})
        print(f"Today is {today:%a %d %b %Y} ({tz_name}); moving {len(relative)} relative meeting(s).")
        for ev in relative:
            try:
                seed.upsert_event(ctx, ev, tz_name, today, args.week_offset, create=False)
            except (seed.GraphError, seed.SeedError, KeyError, ValueError) as exc:
                ctx.fail("reset", f"{ev.get('key')}: {exc}")
    except seed.SeedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if ctx.errors:
        print(f"{ctx.errors} meeting(s) could not be moved; see above.")
        return 1
    print("Dry run complete." if args.dry_run else "Demo calendar reset.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

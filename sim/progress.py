"""Live progress. Simulations call report(); `python sim/progress.py` draws the bars."""
import json
import os
import shutil
import sys
import time
from pathlib import Path

FILE = Path(__file__).parent / "results" / "progress.json"


def report(stage, item, done, total, note="", overall=None):
    """stage: what is running; item: the current fluid; overall: (fluids finished, fluids in all)."""
    FILE.parent.mkdir(exist_ok=True)
    try:
        old = json.loads(FILE.read_text(encoding="utf-8"))
    except Exception:
        old = {}
    now = time.time()
    same = old.get("stage") == stage and old.get("item") == item and old.get("done", 0) <= done
    data = dict(stage=stage, item=item, done=done, total=total, note=note, overall=overall, now=now,
                start=old["start"] if same else now, start_done=old.get("start_done", 0) if same else done)
    tmp = FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    for _ in range(20):  # Windows refuses the swap while the watcher is reading
        try:
            os.replace(tmp, FILE)
            return
        except PermissionError:
            time.sleep(0.02)


def bar(done, total, width=20):
    f = min(1, done / total) if total else 0
    return "[" + "#" * round(f * width) + "-" * (width - round(f * width)) + f"] {f * 100:5.1f}%"


def clock(s):
    return f"{int(s // 3600)}h {int(s % 3600 // 60):02d}m" if s >= 3600 else f"{int(s // 60)}m {int(s % 60):02d}s"


def watch():
    os.system("")  # turns on ANSI codes in Windows consoles
    print("DataCool fluid simulation. Ctrl+C closes this view; the simulation keeps running.\n\n\n\n")
    while True:
        try:
            d = json.loads(FILE.read_text(encoding="utf-8"))
        except Exception:
            time.sleep(0.5)
            continue
        moved, spent = d["done"] - d["start_done"], d["now"] - d["start"]
        finished = d["stage"] == "Finished"
        left = "" if finished else f"{clock(spent / moved * (d['total'] - d['done']))} left" if moved > 0 and spent > 2 else "timing..."
        quiet = time.time() - d["now"]
        lines = [
            f"{d['stage']}: {d['item']}",
            f"  step {bar(d['done'], d['total'])}  {left}" if d["total"] else f"  running for {clock(time.time() - d['start'])}",
            f"  all  {bar(*d['overall'])}  {d['overall'][0]} of {d['overall'][1]} done" if d.get("overall") else "",
            f"  {d['note']}" + (f"   (no update for {clock(quiet)})" if quiet > 90 and not finished and d['total'] else ""),
        ]
        cols = shutil.get_terminal_size().columns - 1  # a wrapped line would break the redraw
        sys.stdout.write("\x1b[4A" + "".join(f"\x1b[2K{x[:cols]}\n" for x in lines))
        sys.stdout.flush()
        time.sleep(0.5)


if __name__ == "__main__":
    try:
        watch()
    except KeyboardInterrupt:
        pass

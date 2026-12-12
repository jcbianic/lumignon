"""The seed of the demo: its agents, its board, and its cards, all through the same `debussy` commands you would type.

`main(root, run)` is called by `./lumignon` with Debussy up and the replay as its Claude Code. `run(*args)` is `debussy *args`, its output returned.
"""
import json
import re
import time
from pathlib import Path

AGENTS = ["wren", "flint", "moss"]


def wait(what, until, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        found = until()
        if found:
            return found
        time.sleep(1)
    raise SystemExit(f"Timed out waiting for {what}.")


def agents(root, run):
    ids = {}
    for name in AGENTS:
        made = run("agent", "create", "--name", name.capitalize())
        ids[name] = re.search(r"created (\w+)", made).group(1)
        (root / "agents" / f"{ids[name]}.toml").write_text((root / "demo" / "templates" / "agents" / f"{name}.toml").read_text())
    (root / "demo" / ".ids.json").write_text(json.dumps(ids))
    return ids


def board(root, run):
    made = run("board", "create", "--name", "Lanterne")
    board_id = re.search(r"creating (\w+)", made).group(1)
    wait("the board", lambda: board_id in run("board", "list"))
    return board_id


def card(run, n):
    return json.loads(run("card", "show", "--id", str(n), "--json"))


def line(c, kind, **kw):
    """The last journal line of a kind (and fields), or None."""
    found = [j for j in c["journal"] if j["kind"] == kind and all(j.get(k) == v for k, v in kw.items())]
    return found[-1] if found else None


def drive(run, n, script, end):
    """One demo card, taken to its resting state. The Director's acts (the answer, the verdicts, the merge) are this script's: it is the visitor's
    part of the story, played once so that the board opens with cards at every state. The agents' parts are the replay's."""
    wait(f"card {n}'s question", lambda: line(card(run, n), "artifact", artifact="questions"), 120)
    wait(f"card {n}'s framing", lambda: line(card(run, n), "artifact", artifact="framing") and card(run, n)["card"]["state"] == "framing", 120)
    if end == "framing":
        return
    c = card(run, n)
    asked = line(c, "artifact", artifact="questions")
    run("card", "answer", "--id", str(n), "--artifact", str(asked["id"]), "--question", script["question"]["id"], "--option", script["answer"])
    wait(f"card {n}'s framing, settled", lambda: sum(1 for j in card(run, n)["journal"] if j["kind"] == "artifact" and j["artifact"] == "framing") >= 2)
    run("card", "decide", "--id", str(n), "--decision", "framing", "--option", "go")
    wait(f"card {n} to validate", lambda: card(run, n)["card"]["state"] == "validation", 180)
    if end == "validation":
        return
    run("card", "decide", "--id", str(n), "--decision", "validation", "--option", "ok")
    wait(f"card {n} to land", lambda: card(run, n)["card"]["state"] == "landing" and line(card(run, n), "question"), 120)
    question = line(card(run, n), "question")
    run("card", "write", "--id", str(n), "--kind", "answer", "--to", str(question["id"]), "Merged.")
    wait(f"card {n} to be delivered", lambda: card(run, n)["card"]["state"] == "delivered", 120)


def main(root: Path, run, empty=False):
    (root / "agents").mkdir(exist_ok=True)
    ids = agents(root, run)
    board_id = board(root, run)
    wait("the board to be loaded", lambda: "Lanterne" in run("board", "list").split("not a board")[0], 60)
    if empty:
        print("Your board is ready, with no card.")
        return
    scripts = json.loads((root / "demo" / "content" / "cards.json").read_text())
    for script in scripts:
        made = run("card", "create", "--board", board_id, "--title", script["title"], "--brief", script["brief"])
        n = int(re.search(r"created (\d+)", made).group(1))
        print(f"Card {n}: {script['title']}")
        drive(run, n, script, script["end"])
    print("The demo is seeded.")

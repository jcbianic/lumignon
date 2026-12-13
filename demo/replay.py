"""The steps of the replay (see demo/claude): what an agent run does on a card, played from demo/content/cards.json.

A run is the handler of a card woken by something: the card's birth, a Director's answer, a verdict. The replay reads where the card stands
(its state and its journal) and plays the next step, with the same `debussy` commands a real agent uses. The words are written for this demo.
"""
import json
import re
import time
from pathlib import Path


def ids(here: Path) -> dict:
    return json.loads((here / ".ids.json").read_text())


def cards(here: Path) -> list:
    return json.loads((here / "content" / "cards.json").read_text())


def toml_string(text: str) -> str:
    return json.dumps(text, ensure_ascii=False)


def questions_toml(q: dict) -> str:
    options = ",\n".join(f'  {{ id = {toml_string(i)}, label = {toml_string(label)} }}' for i, label in q["options"])
    return (
        "[[questions]]\n"
        f"id = {toml_string(q['id'])}\ntext = {toml_string(q['text'])}\ncontext = {toml_string(q['context'])}\n"
        f"recommend = {toml_string(q['recommend'])}\nwhy = {toml_string(q['why'])}\n"
        f"options = [\n{options},\n]\n"
    )


def write_board(prompt, here, say):
    board = re.search(r"boards/(\w+)\.toml", prompt)
    text = (here / "templates" / "board.toml").read_text()
    for name, i in ids(here).items():
        text = text.replace(f"@{name.upper()}@", i)
    (here.parent / "boards").mkdir(exist_ok=True)
    (here.parent / "boards" / f"{board.group(1)}.toml").write_text(text)
    say(f"The board {board.group(1)} is written from the template of this demo.")


def play(prompt, debussy, say, here: Path):
    if re.search(r"boards/\w+\.toml", prompt) and "à écrire" in prompt:  # the board steward's run
        return write_board(prompt, here, say)
    mine = re.search(r"card show --id (\d+)", prompt) or re.search(r"## Ta carte : (\d+)", prompt)
    if not mine:
        say("Nothing to do.")
        return
    n = mine.group(1)
    import subprocess
    shown = subprocess.run(["debussy", "card", "show", "--id", n, "--json"], capture_output=True, text=True)
    card = json.loads(shown.stdout)
    title = card["card"]["title"]
    script = next((c for c in cards(here) if c["title"] == title), None)
    if script is None:
        say("This card is not one the demo plays: nothing to replay.")  # a card of your own, on a board that kept the demo's agents
        return
    tmp = here.parent / ".runtime" / "replay" / f"card-{n}"
    tmp.mkdir(parents=True, exist_ok=True)
    state = card["card"]["state"]
    journal = card["journal"]

    def count(kind, **kw):
        return sum(1 for j in journal if j["kind"] == kind and all(j.get(k) == v for k, v in kw.items()))

    def last(kind, **kw):
        idx = [i for i, j in enumerate(journal) if j["kind"] == kind and all(j.get(k) == v for k, v in kw.items())]
        return idx[-1] if idx else -1

    def after(kinds, index):
        return any(j["kind"] in kinds for j in journal[index + 1 :])

    def progress(text):
        debussy("card", "progress", "--id", n, text)
        time.sleep(1.5)

    if state == "framing":
        framed = count("artifact", artifact="framing")
        if framed == 0:
            progress("Framing the card.")
            (tmp / "framing.md").write_text(script["framing"])
            (tmp / "questions.toml").write_text(questions_toml(script["question"]))
            debussy("card", "artifact", "--id", n, "--type", "questions", "--file", str(tmp / "questions.toml"), "--interactive")
            debussy("card", "artifact", "--id", n, "--type", "framing", "--file", str(tmp / "framing.md"))
            progress("Framing and one question deposited: waiting for the Director.")
            say("Framing and questionnaire deposited. The Director answers, then takes the verdict.")
        elif after(("answer", "reply", "closing"), last("artifact", artifact="framing")):
            q = script["question"]
            chosen = next(label for i, label in q["options"] if i == script["answer"])
            text = script["framing"] + f"\n## Settled with the Director\n{q['text']} {chosen}.\n"
            (tmp / "framing.md").write_text(text)
            debussy("card", "artifact", "--id", n, "--type", "framing", "--file", str(tmp / "framing.md"))
            progress("The Director's answer is in the framing: waiting for the verdict.")
            say("Framing deposited again with the answer.")
        else:
            say("Waiting for the Director.")
    elif state == "build":
        if count("artifact", artifact="demo") == 0 or after(("decision",), last("artifact", artifact="demo")):
            for line in script["build"]:
                progress(line)
            files = []
            manifest = ['commit = "replay"', ""]
            for name, key, description in script["shots"]:
                src = here / "content" / "shots" / name
                files.append(str(src))
                manifest += ["[[shots]]", f'file = "{name}"', f'key = "{key}"', 'side = "after"', f"description = {toml_string(description)}", ""]
            (tmp / "manifest.toml").write_text("\n".join(manifest))
            debussy("card", "artifact", "--id", n, "--type", "demo", "--file", str(tmp / "manifest.toml"), *[x for f in files for x in ("--file", f)])
            debussy("card", "state", "--id", n, "--to", "validation")
            say("Demo deposited, the card is ready for validation.")
    elif state == "validation":
        verdict = [j for j in journal if j["kind"] == "decision" and j.get("decision") == "validation"]
        if verdict and verdict[-1].get("option") == "ok":
            debussy("card", "artifact", "--id", n, "--type", "pr", "--url", "https://github.com/jcbianic/lanterne/commit/" + script["commit"], "--title", script["pr_title"] + " (the commit in Lanterne)")
            debussy("card", "state", "--id", n, "--to", "landing")
            debussy("card", "write", "--id", n, "--kind", "question", script["landing"])
            say("Pull request declared, the card is in landing and waits for the merge.")
        elif verdict:
            debussy("card", "state", "--id", n, "--to", "build")
            say("Fix noted: back to build.")
        else:
            say("Waiting for the Director's validation.")
    elif state == "landing":
        asked = last("question")
        if asked < 0:
            debussy("card", "write", "--id", n, "--kind", "question", script["landing"])
        elif after(("answer",), asked):
            debussy("card", "state", "--id", n, "--to", "delivered")
            say("Merged: the card is delivered.")
        else:
            say("Waiting for the merge.")
    else:
        say("Nothing to do in this state.")

# Lumignon

*Lumignon* (French): the end of a candle wick that still burns.

Lumignon is a Debussy instance. Its Product is [Lanterne](https://github.com/jcbianic/lanterne), a small browser game. You explore a cave. The halo of light around your lantern shrinks. You catch fireflies to refill it.

> **This is a demo. The agents are replays: no model runs, no account, nothing billed.**
> What the agents write on the cards already on the board was written for this demo. A script in this repository plays it back.
> When you switch to your own agents, they run on Claude Code, under your account, and use your quota.

## Replayed and real

Lanterne's code was written for this demo, apart from the cards: the game already has what the seeded cards describe.


| Replayed | Real |
|---|---|
| What the agents write on the seeded cards: questions, build notes, pull request titles and links (the links point to the commits of Lanterne, not to pull requests) |
| The Director's answers and verdicts on the seeded cards, played once by the seed script | Debussy: the console, the board, the questions, the decisions, the journal |
| | Lanterne: the game and its code |
| | The agent files (Flint, Moss, Wren) |

## Look around (free)

You need Python 3, [uv](https://docs.astral.sh/uv/), git, Node 22 and pnpm, on macOS or Linux. The script runs `uv sync`, which downloads Python 3.14 and Debussy `v0.3.0-nightly.1` (a nightly build).

```
git clone https://github.com/jcbianic/lumignon && cd lumignon
./lumignon play
```

The first start builds the console. It can take several minutes on a new machine. When it is up, the script prints a login link. Open it.

## What to try

1. Open the card **A passage to deeper caves**. It waits for an answer to a question. Read the options and the recommendation, then answer.
2. Give the framing verdict: Go. The card moves on.
3. Open the card **Fireflies refill the lantern, and count as the score**. It waits for your validation. Validate it. Agents ask for a decision. They never take it.
4. Open [Lanterne](https://github.com/jcbianic/lanterne) and clone it.
5. Play: open `index.html` in a browser.

## Reset

```
./lumignon reset
```

This wipes the board and seeds the demo again, then starts it. Anything you did on the board is gone, including a board started with `own`.

Stop with Ctrl-C. Run `./lumignon play` again to come back to the demo, as you left it.

If you started a board with `own`, `./lumignon play` refuses to start over it. `./lumignon reset` erases that board and starts the demo.

## Continue the game with your own agents

**Not yet tested by a third party.** Your agents cannot push to `jcbianic/lanterne`: fork it first, and change `product` in `debussy.toml` to your fork.

You need Claude Code, installed and signed in. The agents run under your account and use your quota.

```
./lumignon own
```

The board starts empty. The seeded cards belong to the demo and are not carried over. Create your own cards. Run `./lumignon own` again to come back to them. `./lumignon reset` erases them.

## License

Apache-2.0. See [LICENSE](LICENSE).

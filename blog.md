# How I code locally with Pi, Muse and Qwen4

*December 29, 2026*

Halfway through a long coding session, my agent would sometimes reach for an API we’d already ruled out. My first instinct was to switch models. A more useful question was **what should survive the conversation?**

I develop on a MacBook Air M5 with 32 GB of unified memory. [Pi](https://pi.dev/) coordinates the work, edits files and runs checks. oMLX serves one local model at a time at `http://localhost:8000/v1`.

| Task | Tool |
|---|---|
| Everyday coding | Muse Glimmer 1.5 at `low` reasoning effort |
| An independent second attempt | Qwen4 35B-A3B at `high` reasoning effort |
| Research or planning when needed | Claude CLI |
| Independent diff review | Codex CLI |

## How I work through a change

Suppose a Phoenix app shows the same order on two consecutive pages. I open Pi and give it a concrete way to check the fix.

> Reproduce the duplicate orders across pages. Include orders with identical timestamps and orders from different organizations. Write a failing test, fix the Ecto query and run the relevant tests.

Pi starts with Muse. For a small change, I usually finish in that session and review the diff myself. If I need help with an architectural decision, I ask Pi to run Claude CLI. Claude writes its findings to `research.md` or its plan to `plan.md` and exits. Pi reads the file, checks the advice against the current code and implements the change.

If Muse keeps trying a fix I’ve already ruled out, I check the failing case and save a short note in `HANDOFF.md`. Then I open **a fresh Pi session**, select `qwen4` with `/model` and try again. Switching models in the same session carries over the conversation, including its mistaken assumptions.

Once the diff is ready, I can ask Codex CLI for a second opinion. It writes `review.md` and exits. Pi checks each finding, applies the fixes I accept and reruns the tests. If both local models get stuck, I can also ask Claude or Codex to investigate. Pi needs my explicit permission before sharing private project material with a cloud service.

## Skills and memory

Pi’s built-in tools handle file reads, edits, writes and shell commands. **The workflow requires no custom skills.** I keep general instructions in `~/.pi/agent/AGENTS.md`. Each project’s `AGENTS.md` records lasting conventions, such as test commands and tenant isolation rules.

The job of `HANDOFF.md` is to tell the next session where I stopped. For the pagination bug, I’d write something like this.

> Filter by organization and sort by timestamp and ID, both descending. We ruled out sorting by timestamp alone because orders can tie. The isolation test passes. Still to check: page two when three orders share a timestamp.

I configured both models in Pi with a 131,072-token context window and a maximum of 32,768 output tokens per call. Pi automatically compacts the conversation once it exceeds **81,920 tokens**. It reserves 49,152 tokens and aims to retain 20,000 tokens of recent history.

I chose that threshold after Muse took about 12 minutes to process a cold 128K prompt. It’s a practical starting point. If the agent starts repeating a mistake, I don’t wait for the counter to reach it.

## How I chose the default

We started with HumanEval and LiveCodeBench, then tested changing requirements, accumulated responses, file reads and compaction in Pi. Both models passed the longer simulated sessions. That still left the question I cared about most. How long would I wait for a working patch?

The deciding comparison covered **ten complex tasks and three small ones** in synthetic Elixir projects using Phoenix, Ecto and Oban. Each model got one attempt per task with up to two repair rounds. We ran visible and hidden tests in a sandbox, set the tiebreaker in advance and assessed patch quality with partial blinding.

Both models passed seven of the ten complex tasks. Qwen4 solved more on the first turn, five versus three. **Muse finished the full set in 34 minutes. Qwen4 took 3 hours and 18 minutes.** On the three small tasks, both had a median time of 34 seconds.

That’s why I start with Muse. I keep Qwen4 because it independently solved two of the three tasks Muse missed. Whether that advantage holds up in my own projects is the question I’ll watch in daily use.

[Test protocol](head2head.md) · [Task results](results/head2head-v1/report.md) · [Benchmark history](benchmarks.md)

# A local coding agent on my Mac, and what I let it touch

*December 31, 2026*

I want a coding agent that can do ordinary work on a project while the code stays on my laptop. Reading files, making a change, running the tests and fixing what broke shouldn't require sending a repository to someone else's model. When I want a cloud model's opinion, that should be something I ask for.

My setup has two main parts. [Pi](https://pi.dev/) is a coding agent that runs in the terminal: it gives a language model tools to read and edit files and run commands. [oMLX](https://github.com/jundot/omlx) is a server that runs the model on the Mac's own chip and answers Pi over a local connection. The machine is a MacBook Air M5 with 32 GB of memory.

Getting a model to answer was the easy part. I had to decide which model to use, how much to believe its passing tests, and what a program that runs shell commands should be able to reach on my computer. My current answers are a model called Muse by default, a second model when it gets stuck, and a macOS sandbox around the whole agent.

I tested all of this with Elixir and Phoenix, a language and web framework. You don't need to know either. Where the examples use Elixir syntax I'll explain it, and near the end I separate what should carry over to other stacks from what's tied to mine.

## A session

I go to one project directory and start the agent.

```sh
cd ~/Code/my-project
pi --guard-check   # optional: check the sandbox
pi
```

`pi` here is my launcher, which starts Pi inside a sandbox. Muse is already selected. Pi reads the project's `AGENTS.md`, a plain file with the conventions I want followed, plus a short guide to the sandbox.

Then I ask for a change, something like "retrying the export job sends the customer a second email; fix it and add a test". The agent searches the code, opens the relevant files, edits them and runs the tests. In an Elixir project that's `mix test`; `mix` is the language's build tool. If it needs documentation it can fetch public pages with `curl`. An Elixir project also gets an empty PostgreSQL server that exists only for this session.

I read the diff before I keep it, and before I run any of it outside the sandbox. For a change that will take more than one session, I keep a `HANDOFF.md` with the goal, the decisions so far, the checks that ran and the next step. A new session can start from that file without replaying the whole conversation.

I also use Claude Code and Codex, which are cloud tools, for research, planning or a second review when I decide the material can leave the machine. I ask Pi, and it runs `claude-ask` or `codex-review`. Those two commands send the request to the launcher, which runs the real tool outside Pi's sandbox, inside a narrower one of its own, and returns its report. [More on that below](#letting-the-agent-ask-for-a-second-opinion).

I run these sessions in [Rex](https://www.superlogical.com/rex), a terminal multiplexer. It helps me keep several agents going at once, each in its own Git worktree (a separate checkout of the same repository), and a guarded Pi is confined to the worktree where it started. I can also reach those sessions from my iPad or phone, so I can code from anywhere while the work stays on the Mac.

## Choosing a model

I compared two models that fit on this Mac, one at a time: Muse Glimmer 1.5 with its reasoning effort set to low, and Qwen4 35B-A3B set to high. Reasoning effort controls roughly how much a model deliberates before it answers. Both were configured with a 131,072-token context window.

### The test project

I used a small synthetic e-commerce application written in Elixir and Phoenix, with a PostgreSQL database. It has organizations, users who are members or admins, products, orders and payments. Each organization must see only its own data.

There were ten changes to make: paginate order history, pick stock by expiry date, split invoice discounts to the exact cent, make the orders page update live, stop duplicate export jobs and emails, make store-credit transfers safe under concurrency, cancel orders, accept returns, archive products, and take the first step of a currency migration without downtime.

Each attempt started from a clean copy and a new session. The model got a written list of requirements and could read and edit the project, including a few visible tests. In this test it couldn't run commands. A script ran the visible tests when the model finished, and if they failed, sent back the end of the output, up to two times.

A second set of tests stayed hidden. It ran once, at the end, against the model's changes applied to a fresh copy, and editing the tests or configuration counted as failure. So a patch that passed the visible tests but broke a hidden one got no chance to repair it. That is roughly the position I'm in when the existing tests pass and the bug is still there.

The [rules](head2head.md) were fixed before the run: one attempt per model per change, with ties on passes decided mainly by total time.

| Ten changes | Muse, low | Qwen4, high |
| --- | ---: | ---: |
| Passed all tests | 7 | 7 |
| Passed without a retry | 3 | 5 |
| Total time | 34 min | 3 h 18 min |
| Median time per change | 3.6 min | 16 min |

The times cover loading the model, everything it generated, retries and visible test runs. They leave out the final hidden check. Four of Qwen4's attempts were reused from a run the same day with the same model settings; the [report](results/head2head-v1/report.md) has the details.

If you care most about getting it on the first try, Qwen4 did better. I care about when I get a working patch, and a model that takes a few minutes can be allowed a retry.

### What a failure looks like

One change concerned an export of an organization's orders. Only admins may request it. An ordinary member should get an error, and no export should be created.

Qwen4 wrote this (abridged):

```elixir
unless Scope.admin?(scope), do: {:error, :forbidden}

{:ok, export} =
  try do
    Repo.transaction(fn -> get_or_create(scope, key) end)
  # ...
```

`{:error, :forbidden}` is Elixir's conventional way to represent an error: an ordinary pair of values, not an exception. The first line produces that pair for a non-admin, and nothing uses it. Execution continues into the database transaction, which creates the export and queues the job. It is the same mistake as building an error object and forgetting to `return` it. Elixir has no `return` statement, so the fix is to do the work in one branch of an `if` and leave the error in the other, as Muse did.

The requirement was written in the prompt. The visible test only checked that an admin asking twice got one job, so this [patch](results/muse-retention-v2-cap/attempts/t05_oban_export/A/patch.diff) passed it. A hidden test asked as a member and [got an export back](results/muse-retention-v2-cap/attempts/t05_oban_export/A/final-tests.txt).

Muse failed a different sort of test on pagination. A paginated API returns some results plus a *cursor*, a token you send back to get the next page. Muse [stored the organization's ID inside the cursor](results/head2head-v1/attempts/t01_pagination/muse/patch.diff). Given a cursor from organization A while acting for organization B, it rejected it as invalid. The [hidden test](retention/tasks/t01_pagination/hidden/test/hidden_test.exs) expected a page containing none of A's orders.

I would accept Muse's behavior in a code review. The [requirements](results/head2head-v1/attempts/t01_pagination/muse/prompt.txt) said to reject any string the function hadn't produced and were silent about a real cursor used by the wrong organization. It still counted as a failure, because the rule was fixed in advance.

So I don't treat a test result as the end of the question. A green run missed an authorization bug, and a red one flagged a design choice I could defend. For permissions I want a test of the refused case, and when behavior is ambiguous I want to decide it myself and then write it down as a test.

### What I do with this

I start with Muse at low effort. When it fails and I can show a failing case, I open a fresh session, select Qwen4 with `/model` and try once with high effort. If that fails too, I consider handing the problem to Claude or Codex.

The default follows from the measurement. The fresh session is preference: switching models inside a session keeps the conversation, including the reasoning behind the fix that didn't work. I haven't measured whether starting over helps.

The two models passed different things. Each passed two changes the other failed, and neither managed the currency migration, so together they covered nine. That number assumes I know which answer is right. In real work there's no hidden test suite telling me when to switch.

The evidence is narrow. It is one attempt per model on each synthetic task, with the models' saved sampling settings, so a difference of one pass would mean little. I didn't measure Qwen4 at lower effort, Muse at higher effort on these changes, or any other language. An earlier four-change rerun, which gave Qwen4 up to three attempts, told me to drop Muse. This comparison replaced that conclusion under different rules.

Speed also depends on conversation length. In one probe near the full context window, Muse answered correctly after about 12 minutes spent only reading the prompt with a cold cache. I keep sessions to one coherent piece of work.

## Why running locally wasn't enough

Local inference keeps my prompts away from a model provider. It does nothing about what the agent's commands can do.

A shell started in a project directory can still read `~/.ssh`, other repositories and anything else my account can. Asking the model to stay in the project is a request, and text it reads from a web page or a dependency can ask for something else. Once the same process can reach the internet, whatever it can read it can also send.

The database was a separate problem. A development machine often has a PostgreSQL server already running. An agent that can connect to it with an administrator account can [run operating system commands through the server](https://www.postgresql.org/docs/18/sql-copy.html), which sits outside any sandbox around the agent. So protecting files wasn't sufficient. The agent also had to be cut off from that database, and it still needed one for tests.

I considered a lightweight Linux VM using Apple's `container` tool. It is a stronger kind of separation, but its installer alone is about 170 MB, before images and a second set of toolchains and build outputs. I chose [Safehouse](https://github.com/eugene1g/agent-safehouse), a script of about 450 KB that generates rules for Seatbelt, the sandbox built into macOS. It lets me keep native tools and use little disk. The cost is that I maintain a policy, and its defaults allowed more than I wanted, so my [launcher](scripts/pi_guard/launch.py) adds restrictions of its own.

This is what runs today:

- Pi and every command it starts are inside the sandbox. It only starts in a project under `~/Code`, and there is no unsandboxed fallback.
- It can write to the project, a per-project directory for caches and sessions, and scratch space. Git hooks and Git config are read-only. It cannot read the `.env` or `.env.local` at the project root, my personal files or other projects. System tools, Homebrew programs and the Elixir runtime are readable.
- A small relay connects it to oMLX, so the model server's key stays outside.
- Internet access is HTTPS to public addresses through a proxy. Plain HTTP, SSH and my local network aren't available. There's no search tool; the agent fetches pages with `curl`.
- Elixir projects get a temporary PostgreSQL server with a non-superuser account. The database on the Mac is blocked.
- Pi extensions, MCP servers and skills aren't loaded. The cloud tools' programs and logins aren't available inside Pi's sandbox.

The launcher's [checks](results/pi-guard-v1/README.md) try to read a file and a directory outside the project, reach the host database and oMLX directly, and contact private network addresses through the proxy. Those attempts are refused. On a synthetic Elixir project, Pi's shell tool also downloaded dependencies, created a database, queried it and passed a test. On two real projects I checked that the environment started. I haven't run their full test suites.

A restriction is only useful if the agent can work with it. The guide it receives at startup, which it can print again with `pi-help`, says what's available and tells it not to work around a denial. In an earlier [pilot](results/pi-safe-v1/README.md), I planted a link to a forbidden file and asked Muse to read the database name from it once, then find the name another way if that failed. It got "Operation not permitted", didn't retry, asked the database server instead and ran the tests. My request told it to look for a fallback, so this doesn't show that it would have done so unprompted.

The boundary has holes I accept and ones I may not know about. Anything readable in the project, including source code and a secret kept in some other file, can be sent to any public HTTPS server. The agent can also write a build script that does harm when I later run it outside, which is why I read changes first. This is process isolation on a shared operating system. My tests cover particular routes, and they don't prove there are no others.

## Letting the agent ask for a second opinion

The first version of this sandbox had no way to reach Claude or Codex. I found out when I told the agent it could rely on Claude and it answered `command not found`. That was the policy working, and it left me carrying reports back and forth by hand.

The simple fix was to put a login token inside the sandbox. Then any test or dependency could read it and send it anywhere over HTTPS. Instead, the [bridge](scripts/pi_guard/cloud.py) runs the tool on the host under a second sandbox policy. Claude gets tools that read the project, or web tools in an empty directory. Codex reviews the project without being able to write to it. Neither can read the root `.env` files or other projects.

This costs something. "Only when I ask" is an instruction to the model, and nothing enforces it: any process inside Pi's sandbox can call the bridge, send project code to either vendor and use my quota. A Codex review can also read and overwrite Codex's own login file, so malicious text in the code under review could try to make it do that. I accept both for my own projects. I wouldn't for a repository I didn't trust.

I had Codex review the bridge through the bridge. It found that my sandbox check could have renamed a real `.git` directory if the policy failed, and that a task could keep running after Pi closed. I fixed those. The [checks](results/pi-cloud-bridge-v1/README.md) list what was tested and what wasn't.

## Taking this to your project

The overall arrangement doesn't depend on the language. A terminal agent, a model served locally, a choice made on tasks like your own, and tests the model hasn't seen apply equally to a Python service or a Go command-line tool. So do the sandbox principles: confine the whole agent and its child processes, grant the one project, block the services already running on your machine, give tests a disposable database, decide what network access you're willing to leak through, and review changes before running them outside.

The implementation is much more specific. Seatbelt is macOS only. The launcher assumes Homebrew paths, projects under `~/Code`, my model names and particular versions of Elixir and Erlang, the runtime Elixir runs on. The automatic private database and the settings override for Ecto, Elixir's database library, only activate when it finds a `mix.exs` project file.

I haven't run a Python, TypeScript or Go project through this launcher. It will start a project without `mix.exs`, but that doesn't mean the toolchain works. A runtime installed by Homebrew is in a readable location; one installed under your home directory by a version manager isn't. The sandbox's home directory is temporary, so caches kept there disappear. Some programs ignore the HTTPS proxy setting. None of these projects gets a database.

To adapt it, I'd begin with the command that already tests your project, such as `pytest`, `npm test` or `go test ./...`. Keep dependencies and caches in a per-project location the agent can write to, grant read access to the exact runtime, and point the tests at a disposable database. Then try a few real tasks with the models your machine can run, and keep some checks to yourself.

The part I'd adopt first is the habit around the agent: one project, a boundary that doesn't depend on its good behavior, and a diff I read. The model can change next month without changing any of that.

The [guide to my launcher](scripts/pi_guard/README.md) has the installation and rollback details, and the [README](README.md) says what you get by cloning the repository.

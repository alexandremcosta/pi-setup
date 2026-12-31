# `Enum.take/2` with negative counts

**Yes. A negative count takes elements from the end, in both the 1.14 and current docs.** For example, `Enum.take([1, 2, 3], -1)` returns `[3]`.

| | [Current HexDocs](https://elixir.hexdocs.pm/Enum.html#take/2) | [1.14 HexDocs](https://elixir.hexdocs.pm/1.14/Enum.html#take/2) |
|---|---|---|
| Version shown | 1.20.5 | 1.14.5 |
| Negative counts | Supported | Supported |
| Documented rule | "If a negative `amount` is given, the `amount` of elements will be taken from the end." | Same sentence |
| Example | `Enum.take([1, 2, 3], -1)` returns `[3]` | Same |
| Spec | `take(t(), integer()) :: list()` | Same |

I found no difference in negative-count behavior. This compares the rule, example and spec, not every line of the two entries.

**Additional details**
- **Order and large counts:** the selected elements keep their original order, and a count larger than the collection returns everything. This rests on a reading of the [main-branch source](https://raw.githubusercontent.com/elixir-lang/elixir/main/lib/elixir/lib/enum.ex), not on running code. A [blog post](https://til.hashrocket.com/posts/kn0qm5dnda-get-last-nth-elements-from-enumerable-in-elixir) gives `-3` on `[1, 2, 3, 4, 5]` as returning `[3, 4, 5]`.
- **Not new in 1.14:** the [1.11.3 docs](https://elixir.hexdocs.pm/1.11.3/Enum.html) already describe negative counts.

## Pages read and search summaries

**Pages read:** the workflow's agents fetched both linked HexDocs pages, plus older and main-branch docs, source files and changelogs. The fetch tool returns a model-processed rendering rather than raw HTML, and some reads were partial. I did not open any pages myself.

**Search summaries:** none of the conclusions above rests on one. The workflow's caveats say an ElixirForum thread and a gist were seen only in search results, but its source list shows both as fetched, with claims extracted. I haven't resolved that conflict, and neither is used here: [forum thread](https://elixirforum.com/t/enum-take-2-and-enum-drop-2-weird-performance/24527), [gist](https://gist.github.com/nielsbom/8aaec8838d927cac9f72b0e7c28770b2).

## Limits
- "Current" means the unversioned page, which showed 1.20.5. I didn't separately confirm that this is the latest release.
- You asked for a small investigation, but the native workflow ran much larger than that: 96 agents and about 516,000 subagent tokens.

Yes, `Enum.take/2` accepts negative counts and takes that many elements from the end. For example, `Enum.take([1, 2, 3], -1)` returns `[3]`.

| | [Current HexDocs (v1.20.5)](https://elixir.hexdocs.pm/Enum.html#take/2) | [1.14 HexDocs (v1.14.5)](https://elixir.hexdocs.pm/1.14/Enum.html#take/2) |
|---|---|---|
| Negative counts | Supported | Supported |
| Example | `Enum.take([1, 2, 3], -1)` → `[3]` | Same |
| Typespec | `take(t(), integer()) :: list()` | Same |

The current docs put the rule this way: "If a negative `amount` is given, the `amount` of elements will be taken from the end." The workflow found the same rule in 1.14 and no documented difference in behavior between the two.

The docs also note that with a negative amount, the enumerable is enumerated once to find the index, and the rest is calculated from the end.

**Limits of this check**
- **No code was run.** The answer rests on documentation and source.
- **Not an exact diff.** Pages were read through a fetch tool that sometimes summarizes or truncates, so some 1.14 wording was confirmed from the v1.14 source on GitHub.
- **"Current" will move.** That link is unversioned; it showed v1.20.5 on 2026-12-31. The v1.21.0-rc.0 pre-release wasn't checked.
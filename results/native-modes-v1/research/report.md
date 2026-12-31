Yes. `Enum.take/2` accepts a negative count and takes elements from the end:

```elixir
Enum.take([1, 2, 3], -1)
#=> [3]
```

**Uncertainty:** Low. I relied on search-result summaries of HexDocs and didn't open the pages directly. The current docs shown were v1.20.5; check your installed version's docs if it differs.

Sources:
- [Enum, current (v1.20.5)](https://hexdocs.pm/elixir/Enum.html)
- [Enum, v1.14.5](https://hexdocs.pm/elixir/1.14/Enum.html)

`/deep-research` isn't available in this session, so I used a standard web search.

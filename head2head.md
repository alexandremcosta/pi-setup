# Which local model is the default? (head2head-v1)

Fixed 29 December 2026, before any run of this protocol. Both models will stay installed; this picks the default and whether either is clearly better for small tasks. Earlier results and Alex's and the article's opinions do not enter the rule.

- Ten complex tasks (t01 to t10) and three small ones (retention/small). One attempt per model per task, up to two repair turns, same sandbox and pass rule as the v2 rerun.
- Identical settings: context 131,072, output up to 32,768, compaction 24,000 / 20,000. Muse low, Qwen4 high. Order alternates. Models unloaded before each attempt.
- Qwen4's attempts on t01, t05, t06, t10 are its v2 A attempts (same settings, not rerun). Everything else is new, so no older Muse attempt counts.
- Quality: patches graded good / fair / poor under random names, grades saved before the name map is opened.
- Default: the model with at least 2 more passes on the complex ten. If the difference is 0 or 1, the model with less total time on those ten, unless it has at least 2 more poor patches.
- Small tasks: a model is recommended for them only if it passes all three, its median time is at least 25% lower, and it is faster on at least two. Otherwise use the default.
- Limits: one attempt per cell, so a one-task difference is noise; three small tasks are thin evidence; synthetic tasks; t01 to t10 were seen in earlier runs by the reviewer, not by the models. Qwen4 at lower effort is not tested.
- After the tasks, one Muse probe near 128k tokens.

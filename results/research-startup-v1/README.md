# Command registration · Claude Code 2.1.358 · 31 December 2026

[Startup probe](../../scripts/research_startup.py) sent only the initialize control request from empty temporary directories. The saved responses retain command counts and workflow-related names, omitting values for account and session fields.

The Pro account had Dynamic workflows off in /config. The original tool list, adding Skill, default tools, removing restricted mode, and explicitly setting disableWorkflows to false all yielded 52 commands without deep-research. The interactive toggle wrote enableWorkflows to user settings. Restored the absent preference and removed the temporary trust entry before comparing [control2](control2/init.json) and [optin-enable2](optin-enable2/init.json). Only the latter added per-call enableWorkflows true. It registered 54 commands including deep-research and workflow-authoring.

[Anthropic workflow documentation](https://code.claude.com/docs/en/workflows) describes the Pro opt-in. Recheck the setting after CLI upgrades. [Runtime traces](../research-trace-v1/) separately check invocation.

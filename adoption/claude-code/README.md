# Claude Code optional startup adapter

Ordinary HACF adoption uses native instructions and the [Quick Start](../../README.md#quick-start). This adapter is optional; use it only when a named startup agent and Plan default are useful in the actual environment.

## Optional startup adapter

Use the [README setup](../../README.md#setup-reference-for-humans-and-ai) to install the project instructions. If keeping the completed [project configuration](../../project-configuration.md) as a file, import it from the adopting project's `CLAUDE.md`.

```text
@project-configuration.md
```

For projects that need a named startup agent and a Plan permission-mode default, copy the [agent definition](.claude/agents/human-ai-collaboration.md) into the adopting project's `.claude/agents/` and merge the [settings fragment](.claude/settings.fragment.json) into `.claude/settings.json`. Preserve existing permission rules, resolve conflicts over the default agent or mode with the owner, and check any headless jobs sharing these settings.

Use a Claude Code build that supports the agent's empty body and `initialPrompt`. Where the adapter is unavailable, use the normal project instructions and choose Plan manually when needed. [Custom agents](https://code.claude.com/docs/en/sub-agents) · [Settings](https://code.claude.com/docs/en/settings) · [Instruction imports](https://code.claude.com/docs/en/memory#import-additional-files)

In a fresh session, confirm `@human-ai-collaboration`, the effective permission mode and the loaded instructions. Agent or permission-mode overrides can change the defaults. The profile can also be selected with `claude --agent human-ai-collaboration --permission-mode plan`. The authorized human controls any change to native permissions.

The named agent and Plan default are optional startup aids, not required for ordinary HACF use. Check actual agent and settings discovery; `/status` and `/memory` can help where supported. Preserve managed policies and review local, user and command-line overrides. Do not equate Plan mode or a prompt requesting read-only work with an enforceable security boundary; check applicable tool, sandbox, connector and hook controls separately. See [permissions](https://code.claude.com/docs/en/permissions).

## Verify activation

Follow the [common verification guidance](../../README.md#verify-configuration-and-application). Check the selected agent, loaded instructions, applicable framework revision and effective native permission mode in a fresh session. The adapter does not establish enforceable access restrictions or sustained application.

# Claude Code adoption

This optional setup and recovery supplement can be consulted when the [Quick Start](../../README.md#quick-start) needs platform-specific support. The [common setup reference](../../README.md#ai-assisted-project-initialization) and [project configuration template](../../project-configuration.md) are optional aids. The applicable core governs collaboration. This supplement focuses on interactive local Claude Code sessions; check the actual client and execution environment for cloud, headless and other sessions.

## Identify and configure the environment

Check the client, version, account, working directory, repository, effective instructions, settings sources and permitted tools. Merge the completed HACF configuration into existing project instructions. Preserve managed, user-level, local and scoped rules; do not install project-specific guidance globally.

Use `CLAUDE.md` and its supported imports or shared repository instructions where available. Recent Claude Code versions can read `AGENTS.md` directly under certain configurations; check the actual version, Project instructions setting and effective files. By default in supported versions, a project-level `CLAUDE.md` or `CLAUDE.local.md` can prevent automatic `AGENTS.md` discovery. An explicit `@AGENTS.md` import remains an option when appropriate. Avoid duplicating instructions and reconcile role conflicts when using shared files. See [instruction discovery and memory](https://code.claude.com/docs/en/memory).

Retrieve the applicable framework under the [revision policy](../../framework/core.md#framework-revision). Use authorized retrieval or a compatible revision-labelled local copy when needed. Distinguish published, checked-out and candidate revisions. Reuse existing authoritative records; auto memory and session history do not replace them.

## Optional startup adapter

Use the [README setup](../../README.md#setup-reference-for-humans-and-ai) to install the project instructions. If keeping the completed [project configuration](../../project-configuration.md) as a file, import it from the adopting project's `CLAUDE.md`.

```text
@project-configuration.md
```

For projects that need a named startup agent and a Plan permission-mode default, copy the [agent definition](.claude/agents/human-ai-collaboration.md) into the adopting project's `.claude/agents/` and merge the [settings fragment](.claude/settings.fragment.json) into `.claude/settings.json`. Preserve existing permission rules, resolve conflicts over the default agent or mode with the owner, and check any headless jobs sharing these settings.

Use a Claude Code build that supports the agent's empty body and `initialPrompt`. Where the adapter is unavailable, use the normal project instructions and choose Plan manually when needed. [Custom agents](https://code.claude.com/docs/en/sub-agents) · [Settings](https://code.claude.com/docs/en/settings) · [Instruction imports](https://code.claude.com/docs/en/memory#import-additional-files)

In a fresh session, confirm `@human-ai-collaboration`, the effective permission mode and the loaded instructions. Agent or permission-mode overrides can change the defaults. The profile can also be selected with `claude --agent human-ai-collaboration --permission-mode plan`. The authorized human controls any change to native permissions.

The named agent and Plan default are optional startup aids, not required for ordinary HACF use. Check actual agent and settings discovery; `/status` and `/memory` can help where supported. Preserve managed policies and review local, user and command-line overrides. Do not equate Plan mode or a prompt requesting read-only work with an enforceable security boundary; check applicable tool, sandbox, connector and hook controls separately. See [permissions](https://code.claude.com/docs/en/permissions).

## Connect authoritative information

Reuse authorized local or remote sources. Verify the connected account, available MCP tools and specific read or write actions, not merely the server name. Connector availability can differ by client, login method, configuration and organization policy. See [MCP configuration](https://code.claude.com/docs/en/mcp).

For Google Drive or other remote records, distinguish retrieval, creating new files and editing existing authoritative documents. Do not assume a Drive connector can edit an existing document. Where direct updates are unavailable, use an authorized human writer and verify saved content under [CI6](../../framework/core.md#core-obligations). Keep credentials and private record references out of shared repositories unless disclosure is authorized.

## Execution, continuity and verification

Establish bounded outcomes, applicable instructions, permitted actions, verification, retry limit and stopping point under [SP3](../../framework/practices.md#sp3-delegation-and-execution). Check repository state before editing. Preserve existing work and separate implementation, commit, push, merge and release authority. Use subagents or other sessions only when useful and authorized; verify their actual context, scope and permissions.

On resumption or transfer, retrieve the authoritative entry point and any necessary handoff under [SP5](../../framework/practices.md#sp5-context-engineering-and-continuity). Preserve decisions, applicable revision, repository state and open checks. Inspect actual workspace state after interruption rather than resetting or blindly retrying.

Follow the [common verification guidance](../../README.md#verify-configuration-and-application). In a fresh session, verify the loaded instructions and framework revision, and use a representative read-only planning request with a real project constraint. Check focused human input before consequential dependent work and bounded execution when authorized. Verify the adapter and permission mode separately if used. Report observed behaviour and gaps; keep this supplement as setup and recovery material.

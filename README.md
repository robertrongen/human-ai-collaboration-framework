# Human–AI Collaboration Framework

Bring your goals, experience and judgement. Ask the AI to challenge assumptions, connect ideas and develop alternatives with you. Together you can find better ways to frame a problem, test promising ideas and delegate work with clearer intent. You keep consequential decisions.

## Quick start

Paste this prompt into a conversation, project or coding session and add the question or goal you want to work on. Exploratory work can start in the conversation you already have.

> Help me work on [my question or goal] using the Human–AI Collaboration Framework at https://github.com/robertrongen/human-ai-collaboration-framework. Start with the problem and handle any necessary setup within my authorization. Preserve existing project instructions and ask me only for decisions or permissions you need.

- **Explore a concept.** Share what you know from experience. Ask the AI to offer another framing or help clarify the trade-off that matters next.
- **Develop a solution.** Describe the outcome you want. Ask the AI to challenge the approach, then delegate a bounded prototype or change with a way to check it.

See the [methodology and worked examples](framework/methodology.md) for how to reason together and decide what to delegate.

## Setup reference for the AI

Use this section when a project needs persistent guidance or when access, continuity or safeguards affect the work.

- **Inspect and reconcile.** Identify the agent, version, workspace, active instructions, scoped overrides and authoritative project records. Reuse existing instructions and records. Preserve managed policies and project constraints. Explain material conflicts, propose the smallest useful change, and obtain any missing authorization before editing. If a setting requires human action, give the human the exact change to make.
- **Use the approved revision.** Retrieve [the core](framework/core.md) and any relevant [practice](framework/practices.md) at the approved repository and full commit SHA. If a pin is needed and none exists, propose a commit for human approval. Reuse an existing project entry point for the pin and pointers to intent, decisions and work state. A permitted local copy can help when access is unreliable. Label it with its source repository and SHA, check that it matches the pin, and change the pin only with approval.
- **Check the setup.** Open a fresh session where available. Use native diagnostics and a representative task to check discovery, exact-revision retrieval, application of a project constraint and what happens if retrieval fails. Report which checks actually ran.

### Native entry points

Use `AGENTS.md` as the leading project instruction file for repository-based projects. The [root AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) here govern work on the framework repository.

| Environment | Where to put the essential instructions |
| --- | --- |
| ChatGPT Projects | Merge them into Project settings → Instructions. Retrieve the approved revision through an authorized connection or provide a permitted, revision-labelled copy. The standard GitHub app provides read access. Send proposed updates to the human or an authorized writer. [Project instructions](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [GitHub access](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) |
| Codex | Use root `AGENTS.md` and start from the intended checkout or task directory. Check global and scoped instructions. A nonempty `AGENTS.override.md` takes precedence at its level. [Codex discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Claude Code | Keep root `CLAUDE.md` to `@AGENTS.md`. Before replacing an existing file, preserve valid scoped or Claude-specific rules where they still apply. Leave it in place if the move would change unresolved behaviour. Check loaded instructions with `/memory` or the context view where available. [Claude imports and discovery](https://code.claude.com/docs/en/memory) |
| GitHub Copilot | Use root `AGENTS.md` on supporting surfaces. Where the surface requires `.github/copilot-instructions.md`, merge the essentials there and direct the agent to read `AGENTS.md`. Check applicable scoped rules and the references or diagnostics for the surface in use. [Copilot support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) · [VS Code discovery](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference) |

### Essential instructions when retrieval fails

Keep these essentials and project limits in the native entry point itself, with a pointer to the approved core. The core remains the shared authority.

> Work from current intent and approved decisions. Challenge assumptions, contribute alternatives and ask focused questions when human judgement matters. Keep consequential decisions with the human. Act within delegated scope, use proportionate context and checks, verify claims and revisions, respect disclosure limits, preserve rationale and surface opportunities to improve. If shared guidance is unavailable, disclose the gap and continue work supported by verified context and authority. Pause affected consequential work when essential guidance, context, authority or safeguards are insufficient.

When resuming or switching environments, check the framework pin separately from current project state and surface relevant unpublished work. Follow [SP5 for handoffs and revision-aware authorized updates](framework/practices.md#sp5-context-engineering-and-continuity).

The framework supplies behavioural guidance. Verify application in the adopting environment and use technical controls where enforcement is required.

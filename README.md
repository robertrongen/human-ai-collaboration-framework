# Human–AI Collaboration Framework

Bring your goals, experience and judgement. Ask the AI to challenge assumptions, connect ideas and develop alternatives with you. Together you can find better ways to frame a problem, test promising ideas and delegate work with clearer intent. You keep consequential decisions.

## Quick start

Paste this prompt into a conversation, project or coding session and add the question or goal you want to work on. Exploratory work can start in the conversation you already have.

> Help me with [my question or goal]. Read `framework/core.md` first from https://github.com/robertrongen/human-ai-collaboration-framework. Use `main` as the authoritative published release. Then start with the problem. Briefly report what you actually retrieved, its commit SHA if available, and what you could not verify. Preserve existing constraints, keep consequential choices with me, and ask before the first update to any project record or memory unless I have given update authority. If this becomes multi-session or delegated work, follow the README setup reference within my authorization. If context, authority or guidance is missing, continue bounded exploration and pause affected consequential work. Briefly report how you used the framework at the end of each response.

A recorded revision is a framework commit ID saved in your project instructions or project record, the shared place for project decisions and current state.

- **Explore a concept.** Share what you know from experience. Ask the AI to offer another framing or help clarify the trade-off that matters next.
- **Develop a solution.** Describe the outcome you want. Ask the AI to challenge the approach, then delegate a bounded prototype or change with a way to check it.

See the [methodology and worked examples](framework/methodology.md) for how to reason together and decide what to delegate.

### Use a specific commit

If you want to keep the framework on a specific revision, or your project already has an approved pin, use this version of the prompt. Replace “Use `main` as the authoritative published release.” with the following, substituting the full SHA of the approved commit.

> Use commit `<full-commit-sha>` as the approved framework revision for this project. Verify that commit and apply the guidance from it.

Record the approved commit in the project instructions or project record so later sessions use the same revision.

## Setup reference for the AI

Use this section when work spans sessions, delegates development, involves decisions that must persist or more than one agent or environment, or when access, continuity or safeguards affect the work. Reconsider it when exploration turns into such work.

- **Inspect and reconcile.** Identify the agent, version, workspace, active instructions, scoped overrides and authoritative project records. Reuse existing instructions and records. Preserve managed policies and project constraints. Explain material conflicts, propose the smallest useful change, and obtain any missing authorization before editing. If a setting requires human action, give the human the exact change to make.
- **Resolve the revision.** Use the approved commit explicitly pinned in project instructions or the project record. Otherwise use the authoritative repository's `main` branch. Retrieve [the core](framework/core.md) and relevant [practices](framework/practices.md) from the same revision. Apply the retrieved guidance without separate revision approval. Reuse an existing project entry point for any pin and links to intent, decisions and current state. If useful, supply a permitted local copy labelled with its source repository and SHA, and verify it against the applicable revision. Obtain approval before changing an explicit pin or the project's release policy. If no project entry point exists and the work is sustained, propose a short project record (intent, applicable framework revision, update authority, decisions, current work state and open actions) and create it once approved.
- **Verify access and use.** On first setup, when the revision changes or when asked, report the source, what you actually retrieved and its commit SHA if available. Disclose access or verification gaps. Verify discovery and behaviour separately in a fresh session where available. Use a representative task to check an existing project constraint and recovery from retrieval failure. Recheck when the revision or environment changes. A URL, search result or uploaded file alone establishes neither exact retrieval nor application.

### Native entry points

Use `AGENTS.md` as the leading project instruction file for repository-based projects. The [root AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) here govern work on the framework repository.

| Environment | Where to put the essential instructions |
| --- | --- |
| ChatGPT Projects | Merge them into Project settings → Instructions. Retrieve the approved revision through an authorized connection or provide a permitted, revision-labelled copy. The standard GitHub app provides read access. Send proposed updates to the human or an authorized writer. [Project instructions](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [GitHub access](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) |
| Claude Projects | Use **Set project instructions** for the essentials and Project knowledge **+** for permitted copies of the approved core and relevant practices, labelled with the full SHA. The GitHub picker adds selected files from a branch. Verify the actual revision before relying on a sync, and use a permitted snapshot if exact retrieval cannot be established. Open a fresh project chat to verify retrieval and use. [Project setup](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects) · [GitHub integration](https://support.claude.com/en/articles/10167454-use-the-github-integration) |
| Codex | Use root `AGENTS.md` and start from the intended checkout or task directory. Check global and scoped instructions. A nonempty `AGENTS.override.md` takes precedence at its level. [Codex discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Claude Code | Keep root `CLAUDE.md` to `@AGENTS.md`. Before replacing an existing file, preserve valid scoped or Claude-specific rules where they still apply. Leave it in place if the move would change unresolved behaviour. Check loaded instructions with `/memory` or the context view where available. [Claude imports and discovery](https://code.claude.com/docs/en/memory) |
| GitHub Copilot | Use root `AGENTS.md` on supporting surfaces. Where the surface requires `.github/copilot-instructions.md`, merge the essentials there and direct the agent to read `AGENTS.md`. Check applicable scoped rules and the references or diagnostics for the surface in use. [Copilot support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) · [VS Code discovery](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference) |

### Essential instructions for native entry points

Keep these essentials and project limits in the native entry point itself, with a pointer to the approved core. The core remains the shared authority.

> Work from current intent and approved decisions. Challenge assumptions, contribute alternatives and ask focused questions when human judgement matters. Keep consequential decisions with the human. Act within delegated scope, use proportionate context and checks, verify claims and revisions, respect disclosure limits, preserve rationale and surface opportunities to improve. If shared guidance is unavailable, disclose the gap and continue work supported by verified context and authority. Pause affected consequential work when essential guidance, context, authority or safeguards are insufficient. At start or resumption, read the project record if one exists. At milestones (such as a completed deliverable, a consequential decision or a change of direction), reconsider the approach and any applicable method. Record consequential decisions in the project record without waiting to be asked, but ask before the first update to a record or memory unless update authority is established.

If only an optional practice or resource is unavailable, use the approved core with context you can verify. If essential guidance, authority or project context is missing or contradictory, reconcile it by applicable authority before proceeding with affected consequential work.

When resuming or switching environments, check the applicable framework revision separately from current project state and surface relevant unpublished work. Follow [SP5 for handoffs and revision-aware authorized updates](framework/practices.md#sp5-context-engineering-and-continuity).

The framework supplies behavioural guidance. Verify application in the adopting environment and use technical controls where enforcement is required.

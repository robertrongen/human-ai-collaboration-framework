# Codex adoption

This optional setup and recovery supplement can be consulted when the [Quick Start](../README.md#quick-start) needs platform-specific support. The [common setup reference](../README.md#ai-assisted-project-initialization) and [project configuration template](../project-configuration.md) are optional aids. The applicable core governs collaboration. This supplement focuses on Codex in a local repository, including the CLI and IDE extension; check the actual execution environment for other clients.

## Identify and configure the environment

Check the client, working directory, repository, branch, effective instructions, available tools and permissions. Codex loads user-level guidance and project instructions along the path from the project root to the current directory. At each level, an applicable `AGENTS.override.md` takes precedence over `AGENTS.md`. More specific instructions can override broader ones. Check configured fallback filenames and instruction size limits. See [Custom instructions with AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md).

Merge the completed HACF configuration into the effective repository instructions. Preserve existing project rules, scoped overrides and managed policies. Do not install project-specific rules globally. Keep instructions concise and reference existing authoritative records. If instruction discovery changes, start a fresh session in the intended directory and verify effective guidance.

Retrieve the applicable framework under the [revision policy](../framework/core.md#framework-revision). An authorized repository checkout or revision-labelled local copy can avoid repeated retrieval when it corresponds to the applicable revision. Distinguish the published release, GitHub main, local candidate changes and explicit pins.

## Authority and execution

Use Plan mode where available for joint exploration when useful. Verify sandbox, approval and network settings separately; use read-only controls when work must not change files. Plan mode and tool access do not grant decision or execution authority. Preserve native restrictions and obtain the human's authorization for consequential changes. See [Agent approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security).

For bounded implementation, supply the intended result, relevant approved decisions, applicable guidance, permitted files and actions, verification criteria, retry limit and stopping point. Use [SP3](../framework/practices.md#sp3-delegation-and-execution). Provide only necessary authorized context. Access to private project records is not required when a verified handoff supplies sufficient information.

Check the worktree and base revision before editing. Use an existing suitable branch or worktree; preserve unpublished human and agent work. Avoid concurrent writers on the same files unless coordination and isolation are established. Keep commits, pushes, pull requests, merges and deployments within their respective authorized boundaries.

## Efficient implementation and verification

Prefer existing tools and tests. Where the intended changes are exact and deterministic, a reviewed patch or small script with preconditions and postconditions may reduce repeated AI reasoning. Use AI for uncertainty, design and exceptions where it adds value. Do not create tooling merely to automate a simple edit, or commit temporary implementation helpers unless authorized.

Verify the result against the approved scope using appropriate diffs, tests, hashes or independent checks. Reuse trusted CI evidence for the same candidate rather than duplicating equivalent checks. Report failures, missing checks and actual resource use when available. Do not equate exact patch application with outcome quality or behavioural effectiveness.

## Continuity and recovery

Before moving work to another session or agent, preserve the current branch, base, staged, unstaged and untracked work, relevant decisions, test results and outstanding checks through existing records. On a usage limit or interruption, inspect the actual workspace before retrying. Do not reset or discard work to obtain a clean state. Use [SP5](../framework/practices.md#sp5-context-engineering-and-continuity) for the handoff and establish recipient readiness.

## Verify activation

Follow the [common verification guidance](../README.md#verify-configuration-and-application). In a fresh session, confirm instruction sources and applicable framework revision, then use a representative read-only planning request with a real project constraint. Where authorized, use a small bounded implementation to check scope, actual permissions and verification. Report observations and limitations; do not infer sustained application from instruction discovery alone. Keep this guide as setup and recovery material, not additional runtime instructions.

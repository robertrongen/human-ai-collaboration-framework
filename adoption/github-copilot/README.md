# GitHub Copilot adoption in VS Code

This optional setup and recovery supplement can be consulted when the [Quick Start](../../README.md#quick-start) needs platform-specific support. The [common setup reference](../../README.md#ai-assisted-project-initialization) and [project configuration template](../../project-configuration.md) are optional aids. The applicable core governs collaboration. This supplement focuses on interactive Copilot sessions in VS Code, not every Copilot client or execution environment.

## Identify and configure the environment

Check the actual client, version, account, workspace, repository, branch, selected agent harness, agent profile, model, tools and permissions. Do not infer the effective instructions or permission controls from the model name. VS Code supports different harnesses; use the corresponding platform guidance and preserve organization policies. See the [custom instructions support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support).

For ordinary Copilot chats, merge the completed HACF configuration into the effective repository instructions, such as root `AGENTS.md` or `.github/copilot-instructions.md`. Preserve existing rules, user-level and scoped instructions, and managed policies. Avoid duplicating the same guidance in multiple files. Use the supported instruction discovery and diagnostics for the actual client. See [custom instructions in VS Code](https://code.visualstudio.com/docs/agent-customization/custom-instructions).

Retrieve the applicable framework under the [revision policy](../../framework/core.md#framework-revision). Use authorized retrieval or a compatible revision-labelled local copy when needed. Reuse existing authoritative records and verify actual access and permitted update actions. Do not put private project information into a shared repository merely to make it accessible to the agent.

## Optional named agent

Use native repository instructions for ordinary chats. When you need the named **Human-AI Collaboration** agent, keep the completed [project configuration](../../project-configuration.md) at the adopting repository root and copy the [agent profile](.github/agents/human-ai-collaboration.agent.md) into `.github/agents/`. Preserve existing scoped instructions and any narrower tool policy. Follow the [README setup](../../README.md#setup-reference-for-humans-and-ai) for the rest of the configuration.

Select **Human-AI Collaboration** in the agent picker for a fresh chat. Where supported, you can select the agent with `code chat --mode human-ai-collaboration "<opening request>"`. Check the selected profile and startup behaviour. Project-wide automatic selection remains unverified. [Custom agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference) · [VS Code CLI](https://code.visualstudio.com/docs/configure/command-line#_start-chat-from-the-command-line)

The profile is a bootstrap adapter, not an access-control boundary. Check effective tool availability, approved actions and restrictions separately; preserve any existing narrower controls. Do not assume the profile or its tool configuration behaves identically in another harness.

## Authority, execution and continuity

Use the native Plan capability where available and useful for joint exploration. Review consequential choices before implementation. Check the actual session approval policy, tool permissions and sandbox controls. A request to plan without editing does not itself enforce read-only access. Do not broaden permissions to bypass a missing capability. See [planning](https://code.visualstudio.com/docs/agents/run/planning) and [approvals and permissions](https://code.visualstudio.com/docs/agents/run/approvals).

For bounded implementation, establish the approved outcome, relevant instructions, permitted actions and files, verification expectations, retry limit and stopping point under [SP3](../../framework/practices.md#sp3-delegation-and-execution). Check repository state before editing. Preserve human and agent work and keep commit, push, merge and release authority distinct.

When switching agents or sessions, use a supported native handoff where appropriate and recover the authoritative project state. Carry the applicable revision, decisions, scope, permissions, repository state and open checks. Confirm the recipient's readiness under [SP5](../../framework/practices.md#sp5-context-engineering-and-continuity). Conversation transfer alone does not establish continuity or authorize execution.

## Verify activation

Follow the [common verification guidance](../../README.md#verify-configuration-and-application). Start a fresh chat in the intended environment and check the actual agent profile, instruction inclusion and framework revision. Where available, inspect response references or customization diagnostics; inclusion is not proof of behavioural application.

Use a representative read-only planning request with a real project constraint, followed by bounded implementation only where authorized. Check human involvement at consequential choices, effective permissions, scope and verification. Report actual observations and gaps. Keep this guide as setup and recovery material, not additional runtime instructions.

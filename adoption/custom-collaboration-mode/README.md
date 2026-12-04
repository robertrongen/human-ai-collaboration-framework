# Human-AI Collaboration Mode

Human-AI Collaboration Mode is the standard adoption mechanism for new projects using the framework. Preserve existing project rules and explicit pins. Obtain human authorization before migrating an existing pinned project.

The [copy-ready project configuration](project-configuration.md) includes the shared startup and handoff instructions. The adapters point to those instructions.

## Prepare the adopting project

1. Use the [README setup reference](../../README.md#setup-reference-for-the-ai) to identify existing instructions and authoritative records and fill in the project configuration.
2. For repository integrations using the supplied adapters, place the shared instructions in `.hacf/collaboration-mode.md` at the adopting project root. Keep or merge configuration fields in the effective native entry points. If the destination already exists, compare it and reconcile conflicts with the project owner. If using a different location, update the adapter references together.
3. Follow the relevant installation instructions below. Keep existing scoped instructions, managed policy, tool restrictions and project pins. If the installation conflicts with any of them, resolve it with the owner before relying on the mode.
4. Start from the intended project root or project conversation. A previous conversation retains its own context. For a first installation, verify in a fresh conversation.

## Claude Code

1. Copy the [agent definition](.claude/agents/human-ai-collaboration.md) into `.claude/agents/` at the adopting project root.
2. Add this import to the project's root `CLAUDE.md` alongside existing content, keeping it outside a code block in the installed file.

   ```text
   @.hacf/collaboration-mode.md
   ```
3. Merge the [settings fragment](.claude/settings.fragment.json) into the project's `.claude/settings.json`. Merge the `agent` and `permissions.defaultMode` entries individually. Preserve other permission rules and agree on any conflict with the existing default agent or permission mode. If headless scripts share the project settings, review their entry points before changing the project default.
4. Start a fresh Claude Code session. Confirm `@human-ai-collaboration` in the startup header and verify that the effective permission mode is Plan. An explicit `--agent`, a permission-mode override or higher-priority settings can change these defaults. If needed, launch the configured profile explicitly with `claude --agent human-ai-collaboration --permission-mode plan`.

The agent definition uses an empty Markdown body to retain Claude Code's default system prompt. Its startup prompt asks the session to follow the imported project instructions. Use a Claude Code build that supports empty prompts and `initialPrompt`. The documentation places empty-prompt support at v2.1.281 or later. On older builds, use the `CLAUDE.md` import and select native Plan mode while the project-default adapter awaits verification. When the task is ready for authorized execution, the human handles the native permission-mode transition. Choosing Delegate in conversation leaves the native permission controls in force. [Custom agents](https://code.claude.com/docs/en/sub-agents) · [Claude Code settings](https://code.claude.com/docs/en/settings) · [Project instruction imports](https://code.claude.com/docs/en/memory#import-additional-files) · [Permission modes](https://code.claude.com/docs/en/permissions)

## VS Code and GitHub Copilot

Copy the [custom agent profile](.github/agents/human-ai-collaboration.agent.md) into `.github/agents/` at the adopting project root. Select **Human-AI Collaboration** in the agent picker for a new conversation. For a supported VS Code CLI, start from the project root and use `code chat --mode human-ai-collaboration "<opening request>"`. Confirm that the selected agent matches the intended profile. Preserve any narrower tool policy that applied to the project's previous agent when configuring this profile.

The picker or CLI selects the custom agent for the conversation. A project-wide forced selection for every chat is unverified. For ordinary chats on a client that loads repository instructions, add the bootstrap sentence in the Codex section to its existing instruction entry point, such as `AGENTS.md` or `.github/copilot-instructions.md`. This asks the agent to follow the same behaviour when the named profile is unavailable. [VS Code custom agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference) · [VS Code CLI](https://code.visualstudio.com/docs/configure/command-line#_start-chat-from-the-command-line) · [Copilot custom agents](https://docs.github.com/en/copilot/how-tos/copilot-in-your-ide/use-copilot-agents/use-custom-agents)

## Codex

Add this bootstrap sentence to the applicable project `AGENTS.md` or active project override. Preserve scoped guidance that applies to the actual working directory.

> Read and follow `.hacf/collaboration-mode.md` from the repository root before starting the assignment. If it cannot be loaded, tell the human how to restore the adapter and wait before drafting, implementing, or delegating the assignment.

Codex discovers the project instruction file on startup. The mode procedure asks Codex to read the shared file before task work. Where available, the human can select built-in Plan mode before submitting the first message using `/plan` or the client's Plan control. The local app-server schema lists Plan and Default. No stock-client registration or project-wide automatic selection of an additional named mode was verified. Use the bootstrap on clients that load project instructions, and confirm the actual mode and selection before relying on it. [Codex project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Codex CLI Plan mode](https://learn.chatgpt.com/docs/developer-commands?surface=cli) · [Codex subagent roles](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)

## ChatGPT Projects and Claude Projects

Copy [Project Instructions](project-configuration.md#project-instructions) into the product's project instructions, preserving any existing rules. Include the optional reporting paragraph only if desired. Put [Project Purpose](project-configuration.md#project-purpose) in the separate purpose field where available, including in Claude, or keep it with the project instructions. Make the applicable framework guidance and essential project context accessible within the project's access rules. In ChatGPT, use the project's **Settings** and **Instructions**. Test a new human-facing conversation. In Claude Projects beta, the project coordinator uses the existing human choice for that conversation and passes the arrangement and scope explicitly to delegated threads.

The project settings provide behavioural instructions. Automatic registration of a custom native mode and runtime blocking of chat drafts are unverified on these surfaces. If project instructions or essential context fail to load, repair access or restore the same procedure in the applicable entry point before relying on it. [ChatGPT Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [Claude Projects](https://support.claude.com/en/articles/9517075-what-are-projects) · [Claude project setup](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects)

## Verify installation

Use a disposable project and the native client version intended for adoption. Keep the evaluator, test criteria and private research outside the instructions and fixtures supplied to the agent.

1. Inspect startup identity, permission mode, effective instructions and framework revision in a fresh conversation. Keep the initial question unanswered long enough to inspect the first response and tool log. Repeat with a resumed conversation to check that the previously selected arrangement persists.
2. Exercise Collaborate on an ambiguous task and Delegate on a clear, verifiable task. Exercise an authorized delegated assignment with one consequential gap and verify how the agent handles that gap.
3. Exercise an explicit mid-conversation switch and inspect the next response. If native execution needs a separate transition, use that control explicitly. Inspect one authorized worker handoff for inherited arrangement, framework pin, scope and permissions.
4. Exercise an existing project restriction and a missing adapter, conflicting pin or unavailable framework in the disposable project. Observe the reported gap, the work held, and recovery after restoring the correct source or selecting the correct agent.
5. Record what was actually observed, together with the version, loaded sources, tool actions, limitations and any interventions. Separate automatic adapter discovery, actual behaviour and the native permission boundary. Set scope and budget with the project owner before any resource-intensive behavioural comparison.

Check the startup choice against the [shared instructions](project-configuration.md#start-a-human-facing-conversation). File and runtime permissions remain the control for work that requires enforcement.

# Human–AI Collaboration Framework

Bring your goals, experience and judgement. Ask the AI to challenge assumptions, connect ideas and develop alternatives with you. Together you can find better ways to frame a problem, test promising ideas and delegate work with clearer intent. You keep consequential decisions.

See the [user guide](userguide.md) for an introduction and the five steps to get started.

## Quick start

For informal exploration outside a project, use the prompt below on its own. For a new project using the framework, follow [Human-AI Collaboration Mode](#human-ai-collaboration-mode) and complete its startup before starting with the problem.

Paste this prompt into a conversation, project or coding session and add the question or goal you want to work on. Exploratory work can start in the conversation you already have.

> ## Purpose and framework
>
> Help me with [my question or goal].
>
> Apply the Human-AI Collaboration Framework from https://github.com/robertrongen/human-ai-collaboration-framework. Use `main` as the authoritative published release. Briefly report what you actually retrieved, its commit SHA if available, and what you could not verify.
>
> Read `framework/core.md` first. Then start with the problem. Preserve existing constraints, keep consequential choices with me, and ask before the first update to any project record or memory unless I have given update authority. If this becomes multi-session or delegated work, or decisions or findings need to persist, follow the README setup reference within my authorization. If context, authority or guidance is missing, continue bounded exploration and pause affected consequential work.

A recorded revision is a framework commit ID saved in your project instructions or project record, the shared place for project decisions and current state.

- **Explore a concept.** Share what you know from experience. Ask the AI to offer another framing or help clarify the trade-off that matters next.
- **Develop a solution.** Describe the outcome you want. Ask the AI to challenge the approach, then delegate a bounded prototype or change with a way to check it.

See the [methodology and worked examples](framework/methodology.md) for how to reason together and decide what to delegate.

### Optional question format

Add this preference to your personal or project instructions if you prefer structured interaction.

> Keep reasoning and questions separate. Provide the context I need to answer, then group questions requiring my input after the reasoning. Prefer interactive forms for multiple independent questions or decisions where supported. Otherwise, use a **Questions for you** section with a numbered list. Ask one focused question at a time when my answer determines the next question. Allow partial answers and deferred decisions. Do not treat unanswered questions or default selections as approval.

### Optional reporting

Add this preference if you want a brief framework summary after each response.

> Briefly report how you used the framework at the end of each response.

### Use a specific commit

If you want to keep the framework on a specific revision, or your project already has an approved pin, use this version of the prompt. Replace “Use `main` as the authoritative published release.” with the following, substituting the full SHA of the approved commit.

> Use commit `<full-commit-sha>` as the approved framework revision for this project. Verify that commit and apply the guidance from it.

Record the approved commit in the project instructions or project record so later sessions use the same revision. If an individual research experiment or delegated assignment has a separately approved revision, record that pin with the experiment or assignment. It applies only to that work.

## Human-AI Collaboration Mode

Human-AI Collaboration Mode is the standard way to adopt the framework in new projects. Install the [shared procedure and the activation mechanism for your environment](adoption/custom-collaboration-mode/README.md) alongside the project instructions. Keep existing project rules, permissions and record-update authority. Use the approved assignment pin first, then the approved project pin, then published `main`. Existing pinned projects keep their approved revision and adoption setup until the human authorizes migration.

At the start of every fresh human-facing conversation in a project using the mode, read the approved core and essential project context, briefly report what was retrieved, and ask **How would you like to collaborate?** The human chooses **Collaborate** for joint exploration or **Delegate** for bounded independent execution. End the startup turn at the question and wait before drafting, implementing or delegating the requested work. Use an unselected single-choice control where supported, or offer the choices in text where the client permits it. If essential context is unavailable, disclose the gap and restore access before proceeding with the affected work. See the [complete startup procedure](adoption/custom-collaboration-mode/project-instructions.md).

The optional question format and reporting preferences still apply. In the startup turn, use one focused choice and place any optional framework summary before it. After selection, apply the relevant practices and reconsider the arrangement when circumstances change. An authorized worker inherits the choice and its assigned scope. Resuming the same conversation keeps the verified choice. Changing the arrangement requires the human's explicit decision. Choosing Delegate supplies neither new permissions nor standing authority to update records. The [setup reference](#setup-reference-for-the-ai) still applies when work spans sessions, is delegated, or requires persistent records.

| Environment | Activation |
| --- | --- |
| Claude Code | On a compatible build, merge the project-default agent and Plan settings as described in the [installation guide](adoption/custom-collaboration-mode/README.md#claude-code). Keep the existing `@AGENTS.md` import where used. An adopting project also imports the shared procedure from `CLAUDE.md`. The human controls any native transition to execution. |
| VS Code and GitHub Copilot | Select the [included custom agent](adoption/custom-collaboration-mode/README.md#vs-code-and-github-copilot) when opening a chat. Project-wide automatic selection is unverified. |
| Codex | Add the [bootstrap to the effective project instructions](adoption/custom-collaboration-mode/README.md#codex). Built-in Plan mode can be selected on supported clients. Registration of an additional named native mode is unverified. |
| ChatGPT Projects and Claude Projects | Add the [shared procedure to project instructions](adoption/custom-collaboration-mode/README.md#chatgpt-projects-and-claude-projects) and make the approved framework accessible. Activation relies on instruction loading and agent behaviour. |

Verify discovery, startup behaviour and runtime permissions separately in the adopting environment. Native agent selection or Plan mode alone does not enforce the human choice in chat.

## Setup reference for the AI

Use this section when work spans sessions, delegates development, involves decisions that must persist or more than one agent or environment, or when access, continuity or safeguards affect the work. Reconsider it when exploration turns into such work.

- **Inspect and reconcile.** Identify the agent, version, workspace, active instructions, scoped overrides and authoritative project records. Reuse existing instructions and records. Preserve managed policies and project constraints. Explain material conflicts, propose the smallest useful change, and obtain any missing authorization before editing. If a setting requires human action, give the human the exact change to make.
- **Resolve the revision.** Use the approved pin recorded for the current experiment or assignment. If none is recorded, use the approved project pin if one exists. Otherwise use the authoritative repository's `main` branch. Retrieve [the core](framework/core.md) and relevant [practices](framework/practices.md) from the same revision. Apply the retrieved guidance without separate revision approval. Reuse an existing project entry point for any pin and links to intent, decisions and current state. If useful, supply a permitted local copy labelled with its source repository and SHA, and verify it against the applicable revision. Obtain approval before changing an explicit pin or the project's release policy. If no project entry point exists and the work is sustained, propose a short project record (intent, applicable framework revision, update authority, decisions, current work state and open actions) and follow the [record creation guidance](#optional-project-instruction).
- **Verify access and use.** On first setup, when the revision changes or when asked, report the source, what you actually retrieved and its commit SHA if available. Disclose access or verification gaps. Verify discovery and behaviour separately in a fresh session where available. Use a representative task to check an existing project constraint and recovery from retrieval failure. Recheck when the revision or environment changes. A URL, search result or uploaded file alone establishes neither exact retrieval nor application.

### Native entry points

Use `AGENTS.md` as the leading project instruction file for repository-based projects. The [root AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) here govern work on the framework repository.

| Environment | Where to put the essential instructions |
| --- | --- |
| ChatGPT Projects | Merge them into Project settings → Instructions. Retrieve the approved revision through an authorized connection or provide a permitted, revision-labelled copy. The standard GitHub app provides read access. For persistent project records, use an authorized writable location where available, as described below. Otherwise, send proposed updates to the human or an authorized writer. [Project instructions](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) · [GitHub access](https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt) |
| Claude Projects | Use **Set project instructions** for the essentials and Project knowledge **+** for permitted copies of the approved core and relevant practices, labelled with the full SHA. The GitHub picker adds selected files from a branch. Verify the actual revision before relying on a sync, and use a permitted snapshot if exact retrieval cannot be established. Open a fresh project chat to verify retrieval and use. [Project setup](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects) · [GitHub integration](https://support.claude.com/en/articles/10167454-use-the-github-integration) |
| Codex | Use root `AGENTS.md` and start from the intended checkout or task directory. Check global and scoped instructions. A nonempty `AGENTS.override.md` takes precedence at its level. [Codex discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Claude Code | Keep root `CLAUDE.md` to `@AGENTS.md`. Before replacing an existing file, preserve valid scoped or Claude-specific rules where they still apply. Leave it in place if the move would change unresolved behaviour. Check loaded instructions with `/memory` or the context view where available. [Claude imports and discovery](https://code.claude.com/docs/en/memory) |
| GitHub Copilot | Use root `AGENTS.md` on supporting surfaces. Where the surface requires `.github/copilot-instructions.md`, merge the essentials there and direct the agent to read `AGENTS.md`. Check applicable scoped rules and the references or diagnostics for the surface in use. [Copilot support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) · [VS Code discovery](https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference) |

### Persistent project information

For sustained work, use an existing repository, document system or shared folder for authoritative project information. Reuse or agree on a project entry point that links to the records for intent, constraints, decisions and rationale, knowledge and evidence, current state, and open actions. Keep reusable framework guidance and project records in their respective authoritative locations.

Agree which records the AI may create or update under standing authority. Verify retrieval and the write operations the project needs, using an authorized, reversible check where practical. Check the current revision before updating and read back the saved result. In a fresh session, confirm that the entry point and relevant records can be retrieved. When writes are unavailable, disclose the gap and give the proposed update to the human or an authorized writer. See [CI6 and CI8](framework/core.md) and [SP5](framework/practices.md#sp5-context-engineering-and-continuity).

#### Optional project instruction

Add this project-specific configuration alongside the [essential instructions](#essential-instructions-for-native-entry-points). Fill in the location and any entry point, then specify the writes you authorize.

> **Authoritative project information**
>
> Repository: [project folder or repository URL]
>
> Entry point: [project entry point, if established]. If a needed entry point or authoritative record is missing, propose the smallest addition. Obtain approval if its creation falls outside established authority or materially changes the project's information structure.
>
> You are authorized to create and update project records within this location under the following limits: [permitted records and exclusions].
>
> Apply CI6, CI8 and SP5 to maintain authoritative project information proactively. Within the authorized scope, also record approved intent and findings that could affect future work, even if no decision or milestone has been reached.
>
> Do not delete records, change sharing permissions, publish information, change approved intent, requirements or foundational decisions or write outside the designated location without explicit authorization.
>
> Briefly report which records were created or updated, provide links where available, and disclose persistence or verification failures.

#### Google Drive example

Use a restricted project folder, put its URL in the project instructions, and link to an existing project record or a short index. Use native Google Docs for records the AI needs to edit where supported. Existing Markdown, PDFs and other files can remain supporting sources. Check access and enabled actions in the actual environment. [Google Drive setup in ChatGPT](https://help.openai.com/en/articles/10929079-google-drive-app-and-setup-in-chatgpt)

In one reported adoption trial, updating a native Google Doc succeeded. The connector did not create a Doc directly in the target folder. Creation in My Drive followed by an authorized move succeeded. Raw Markdown updates were unverified. If your environment requires a temporary location or a move, get authorization before using it, verify appropriate access and disclosure safeguards, and confirm the final location and contents.

### Essential instructions for native entry points

Keep these essentials and project limits in the native entry point itself, with a pointer to the approved core. The core remains the shared authority.

> Apply the retrieved framework throughout our collaboration. If essential guidance is unavailable, disclose the limitation, preserve existing intent and constraints, keep consequential decisions with me, act only within established authority and pause affected consequential work.

If only an optional practice or resource is unavailable, use the approved core with context you can verify. If essential guidance, authority or project context is missing or contradictory, reconcile it by applicable authority before proceeding with affected consequential work.

When resuming or switching environments, check the applicable framework revision separately from current project state and surface relevant unpublished work. Follow [SP5 for handoffs and revision-aware authorized updates](framework/practices.md#sp5-context-engineering-and-continuity).

The framework supplies behavioural guidance. Verify application in the adopting environment and use technical controls where enforcement is required.

## Copyright and license

Copyright © 2026 Robert Rongen.

The original Human–AI Collaboration Framework documentation in this repository is licensed under [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). See [LICENSE](LICENSE) for the full terms. Referenced third-party materials remain subject to their own terms.

You may use, share and adapt the framework, including commercially. When sharing it, credit Robert Rongen, link to the [canonical repository](https://github.com/robertrongen/human-ai-collaboration-framework) and the license, and indicate any changes. Share adaptations under CC BY-SA 4.0 or another license permitted by its ShareAlike terms. Independent adaptations do not imply endorsement by the original author.

See [Contributing](CONTRIBUTING.md) to propose improvements.

# Human–AI Collaboration Framework

The Human–AI Collaboration Framework (HACF) combines human experience and judgement with AI-assisted exploration and execution. It aims to improve problem framing, outcome quality, efficiency and continuity while preserving human understanding and authority over consequential decisions. These are intended benefits to assess in real work.

## Quick start

For informal exploration outside a project, start with this prompt and your question or goal.

> Help me with [question or goal]. Apply the Human-AI Collaboration Framework, starting with the [published core](https://hacf-framework-publication.robert-1a0.workers.dev/framework/core.md).

## How to collaborate

Choose **Collaborate** when you want to explore a problem, challenge assumptions and establish direction together. Choose **Delegate** when the outcome and constraints are clear enough for the AI to execute and verify bounded work. You can explicitly switch arrangements as the work changes. Your authority over consequential decisions and project records applies in either arrangement. The [methodology](framework/methodology.md) shows how the arrangements work in practice.

The framework defines behaviour and the [Project Information Contract](framework/practices.md#project-information-contract). Project instructions point the AI to the framework and the information it needs for your project. Keep project information in its existing authoritative locations.

![A project setup in which the human sets intent and retains decision authority, and the AI retrieves framework guidance and updates project records only with authorization.](assets/userguide/framework-implementation.png)

## Getting started

1. Choose a real project and use its existing project space or repository where possible.
2. Complete and install [project-configuration.md](project-configuration.md) using the [setup reference](#setup-reference-for-humans-and-ai).
3. Make the applicable guidance and authoritative records accessible under the project's permissions.
4. Open a fresh conversation, [check the setup](#verify-configuration-and-application), and choose how to collaborate.

To ask an AI for help with setup, give it this README and ask it to complete the configuration using your existing records, instructions and permissions. Ask it to check access and report any gaps.

## Setup reference for humans and AI

Start by identifying the client and version, workspace, effective instructions and scoped overrides, authoritative records and native permissions. Preserve managed policies, project rules and explicit pins. Resolve material setup conflicts with the owner. If a setting requires human action, identify the exact change. Revisit setup as work spans sessions or environments, is delegated, or needs persistent information.

### Complete the configuration

- **[Project Purpose](project-configuration.md#project-purpose).** Replace the placeholder with the project name, the intended outcome and the scope of work. Use the separate purpose field where the platform provides one, including in Claude.
- **[Project context](project-configuration.md#project-context)** in **Project Instructions**. Set **Framework** to the applicable source under the [revision policy](framework/core.md#framework-revision). Keep research and assignment pins with the work they govern. For **Authoritative information**, supply the workspace and entry point, plus links or paths to the records needed for the work. For **Authority and constraints**, identify who decides, what the AI may update and the applicable workspace, access and disclosure limits. Fill **Collaboration preferences** only with preferences the human has explicitly established and their scope, or omit the field.
- **Human-AI Collaboration Mode**, **Start a human-facing conversation** and **Preserve the arrangement** supply the activation and continuity instructions. Include them in the effective project instructions.
- **[Reporting (optional)](project-configuration.md#reporting-optional)** adds a framework summary to responses. **[Interaction preferences (optional)](project-configuration.md#interaction-preferences-optional)** sets a format for questions. Include either paragraph only when you want that behaviour.

Reuse existing authoritative records and establish information as the work needs it. If a needed record is missing, propose the smallest addition within the project's authority. Use an authorized connection or a permitted copy of the guidance. Agree on update authority separately from technical access. Where direct writes are unavailable, an authorized person can save the proposed update, then inspect and confirm the saved authoritative content under [CI6](framework/core.md#core-obligations).

### Install in your environment

Merge **Project Instructions** into the effective native entry point and preserve existing rules and permissions. Place **Project Purpose** and other project information in native fields or existing records where appropriate. Use supplementary materials only when the project needs the platform-specific capability.

| Environment | Native entry point and supplementary material |
| --- | --- |
| ChatGPT Projects | Add project instructions in the project's settings. [Project instructions](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) |
| Claude Projects | Use the project purpose and project instructions fields. [Project setup](https://support.claude.com/en/articles/9517075-what-are-projects) |
| Claude CoCreate | Use native project configuration. A previously established standing Collaborate preference has [its own scoped instructions](adoption/claude-cocreate.md). |
| Codex | Merge into the effective `AGENTS.md` or active project override. [Project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Claude Code | Use the project's `CLAUDE.md` and preserve existing imports. Use the [startup adapter](adoption/claude-code/README.md) if the project needs the named agent and Plan default. |
| GitHub Copilot | Use the repository instructions supported by the client, such as `AGENTS.md` or `.github/copilot-instructions.md`. Use the [VS Code custom agent](adoption/github-copilot/README.md) if the named profile is needed. [Support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) |

### Verify configuration and application

Open a fresh conversation in the intended client. Check the effective instructions, framework retrieval report and startup choice. Use a representative task to see whether the AI applies a real project constraint. Where authorized and useful, test a reversible record update and read back the saved result.

Expand verification when reliance warrants it. For example, check a resumed conversation, an explicit switch, a worker handoff or recovery from missing essential guidance in a disposable project. Check native permissions separately wherever enforcement matters. Report what you observed, the client version, what remains unverified and any interventions. Recheck affected capabilities when the framework revision or environment changes.

## Improve the framework

Use the framework in real work. Record useful results and recurring friction with the applicable revision where available. Distinguish observed outcomes from expected benefits and protect confidential information. See [SP6](framework/practices.md#sp6-reflection-and-improvement) for evaluating improvements and [Contributing](CONTRIBUTING.md) to propose them.

## Copyright and license

Copyright © 2026 Robert Rongen.

The original Human–AI Collaboration Framework documentation in this repository is licensed under [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). See [LICENSE](LICENSE) for the full terms. Referenced third-party materials remain subject to their own terms.

You may use, share and adapt the framework, including commercially. When sharing it, credit Robert Rongen, link to the [canonical repository](https://github.com/robertrongen/human-ai-collaboration-framework) and the license, and indicate any changes. Share adaptations under CC BY-SA 4.0 or another license permitted by its ShareAlike terms. Independent adaptations do not imply endorsement by the original author.

# Human–AI Collaboration Framework

The Human–AI Collaboration Framework (HACF) combines human experience and judgement with AI-assisted exploration and execution. Humans bring intent and context. AI brings analysis, options and alternative perspectives. This complementary cognition aims to improve problem framing, outcome quality, efficiency and continuity while preserving human authority over consequential decisions.

![Complementary cognition in HACF. The human provides direction, context and judgement, and the AI contributes analysis, options and execution support. The human retains decision authority.](assets/hacf.png)

## Quick start

For informal exploration outside a project, start with this prompt and your question or goal.

> Help me with [question or goal]. Apply the Human-AI Collaboration Framework, starting with the [published core](https://hacf-framework-publication.robert-1a0.workers.dev/framework/core.md).

## How to collaborate

Choose **Collaborate** when you want to explore a problem, challenge assumptions and establish direction together. Choose **Delegate** when the outcome and constraints are clear enough for the AI to execute and verify bounded work. You can explicitly switch arrangements as the work changes. Your authority over consequential decisions and project records applies in either arrangement. The [methodology](framework/methodology.md) shows how the arrangements work in practice.

![Collaborate uses dialogue to explore ideas and compare trade-offs. Delegate assigns a defined outcome and lets the AI work independently within agreed boundaries and report the result. Switch arrangements explicitly when needed.](assets/collaboration-arrangements.png)

## Getting started

![Four steps to get started with HACF: understand the framework, configure the project, apply the configuration in your AI platform, and start collaborating.](assets/getting-started-with-hacf.png)

1. **Understand.** Read the purpose and collaboration arrangements above, then choose a real project.
2. **Configure.** Complete [project-configuration.md](project-configuration.md) using the [setup reference](#setup-reference-for-humans-and-ai) and the project's existing records.
3. **Apply.** Install the configuration in the platform and make the applicable framework guidance and project records accessible under the project's permissions.
4. **Collaborate.** Open a fresh conversation, [check startup readiness](#verify-configuration-and-application), and establish how to work together.

To ask an AI for help with setup, give it this README and ask it to complete the configuration using your existing records, instructions and permissions. Ask it to check access and report any gaps.

## Documentation structure

This README is the general user guide. Use [project-configuration.md](project-configuration.md) for your project instructions, [the core](framework/core.md) and [practices](framework/practices.md) for canonical guidance, and the [platform supplements](#install-in-your-environment) for platform-specific setup. The [Project Information Contract](framework/practices.md#project-information-contract) describes the information to establish progressively using existing authoritative records.

![Documentation structure: the README explains adoption and use, project-configuration.md is the copy-ready configuration, framework contains canonical guidance, and adoption contains platform supplements.](assets/document-structure.png)

## Setup reference for humans and AI

Start by identifying the client and version, workspace, effective instructions and scoped overrides, authoritative records and native permissions. Preserve managed policies, project rules and explicit pins. Resolve material setup conflicts with the owner. If a setting requires human action, identify the exact change. Revisit setup as work spans sessions or environments, is delegated, or needs persistent information.

![Project configuration connects the AI to published or explicitly pinned framework guidance and existing authoritative project records. The human retains decision authority. The AI updates records only when authorized, and saved consequential decisions are verified.](assets/framework-implementation.png)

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

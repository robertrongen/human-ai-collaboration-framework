# Human–AI Collaboration Framework

The Human–AI Collaboration Framework (HACF) combines human experience and judgement with AI-assisted exploration and execution. Humans bring intent and context. AI brings analysis, options and alternative perspectives. This complementary cognition aims to improve problem framing, outcome quality, efficiency and continuity while preserving human authority over consequential decisions.

![Complementary cognition in HACF. The human provides direction, context and judgement, and the AI contributes analysis, options and execution support. The human retains decision authority.](assets/hacf.png)

## Quick start

Paste this prompt into the AI environment in which you want to establish or configure your project.

> Help me establish a project using the Human-AI Collaboration Framework (HACF).
>
> Start with the published core at <https://hacf-framework-publication.robert-1a0.workers.dev/framework/core.md>.
>
> Retrieve the [framework README](https://hacf-framework-publication.robert-1a0.workers.dev/README.html) and project configuration template. Identify your current collaboration environment and retrieve the applicable platform-specific adoption guidance linked from the README.
>
> Follow the project initialization procedure using the native capabilities of this environment. Preserve existing project information, instructions and permissions. Ask only for essential missing information and complete essential setup before starting substantive project work.

If web access is restricted, provide the applicable core, this README, [project-configuration.md](project-configuration.md) and any needed platform-specific adoption guidance through an authorized existing source or as supplied files.

## How to collaborate

Choose **Collaborate** when you want to explore a problem, challenge assumptions and establish direction together. Choose **Delegate** when the outcome and constraints are clear enough for the AI to execute and verify bounded work. You can explicitly choose an arrangement in your opening message or establish a standing preference with a defined scope. Otherwise the AI asks you to choose. You can explicitly switch arrangements as the work changes. Your authority over consequential decisions and project records applies in either arrangement. The agent applies [the core](framework/core.md#human-ai-collaboration-mode) and [method and resource selection guidance](framework/practices.md#choosing-optional-resources) within either arrangement.

![Collaborate uses dialogue to explore ideas and compare trade-offs. Delegate assigns a defined outcome and lets the AI work independently within agreed boundaries and report the result. Switch arrangements explicitly when needed.](assets/collaboration-arrangements.png)

## Getting started

![Four steps to get started with HACF: understand the framework, configure the project, apply the configuration in your AI platform, and start collaborating.](assets/getting-started-with-hacf.png)

1. **Understand.** Read the purpose and collaboration arrangements above, then choose a real project.
2. **Configure.** Complete [project-configuration.md](project-configuration.md) using the [setup reference](#setup-reference-for-humans-and-ai) and the project's existing records.
3. **Apply.** Install the configuration in the platform and make the applicable framework guidance and project records accessible under the project's permissions.
4. **Collaborate.** Open a fresh conversation, [check startup readiness](#verify-configuration-and-application), and establish how to work together.

Use [Quick start](#quick-start) for AI-assisted setup.

## Documentation structure

This README is the general user guide. Use [project-configuration.md](project-configuration.md) for your project instructions, [the core](framework/core.md) and [practices](framework/practices.md) for canonical guidance, and the [platform supplements](#install-in-your-environment) for platform-specific setup. The [Project Information Contract](framework/practices.md#project-information-contract) describes the information to establish progressively using existing authoritative records.

![Documentation structure: the README explains adoption and use, project-configuration.md is the copy-ready configuration, framework contains canonical guidance, and adoption contains platform supplements.](assets/document-structure.png)

## Setup reference for humans and AI

Start by identifying the client and version, workspace, effective instructions and scoped overrides, authoritative records and native permissions. Preserve managed policies, project rules and explicit pins. Resolve material setup conflicts with the owner. If a setting requires human action, identify the exact change. Revisit setup as work spans sessions or environments, is delegated, or needs persistent information.

![Project configuration connects the AI to published or explicitly pinned framework guidance and existing authoritative project records. The human retains decision authority. The AI updates records only when authorized, and saved consequential decisions are verified.](assets/framework-implementation.png)

### AI-assisted project initialization

When asked to establish a project using HACF:

1. **Retrieve the setup material.** Get the applicable core, this README and [project-configuration.md](project-configuration.md). Follow the [revision policy](framework/core.md#framework-revision). Identify the actual environment and available capabilities, then retrieve relevant adoption guidance linked in [Install in your environment](#install-in-your-environment) from the applicable revision. Distinguish general platform setup from optional adapters. Where no supplement covers the environment, use this common procedure and relevant native documentation; do not assume unavailable capabilities. If web retrieval is unavailable, use an authorized existing source or ask for the necessary files. Report the retrieved source, known revision and any gaps briefly.
2. **Collect the setup inputs.** Reuse known information and gather the remaining inputs in one compact interactive form where supported, or one short set of questions otherwise.

   - Project name and a short description of its purpose.
   - Preferred location for authoritative project records and an existing workspace reference, if applicable.
   - Whether to include optional framework reporting.
   - Standard or customized interaction preferences.

   Leave optional inputs blank when unspecified. Defer detailed requirements, scope, arrangement selection and update permissions unless essential to setup. A storage preference grants no authority to create or update records.
3. **Prepare the configuration.** Produce ready-to-copy content from [project-configuration.md](project-configuration.md). Preserve its bootstrap instructions, adapt the project-specific and optional sections, and map the output to the [native fields](#install-in-your-environment). Make the purpose available to the AI through instructions or accessible project knowledge when a native description is outside its context.
4. **Install or guide installation.** Carry out native setup actions only where capabilities and authorization are established; otherwise give the human exact steps. Preserve existing instructions, information and permissions. Reuse existing records and native capabilities. Keep setup guidance separate from the installed runtime configuration unless needed by a runtime adapter or for recovery. Leave unneeded records, tools and infrastructure out of the setup.
5. **Hand off to project startup.** Ask the human to open a fresh project conversation to verify activation and establish the collaboration arrangement through the applicable core's startup instructions. Apply the framework's existing safeguards to unresolved context, permissions and consequential decisions during the subsequent collaboration.

### Complete the configuration

- **[Project Purpose](project-configuration.md#project-purpose).** Fill in the project name and intended outcome. Include scope already established. Use a separate native purpose field where available and ensure the AI can retrieve the purpose.
- **[Project context](project-configuration.md#project-context)** in **Project Instructions**. Set **Framework** to the applicable source under the [revision policy](framework/core.md#framework-revision). Keep research and assignment pins with the work they govern. For **Authoritative information**, use known workspace and record locations. For **Authority and constraints**, retain established decision and update authority and applicable workspace, access and disclosure limits. Leave missing details for collaboration when they are not needed for setup. Include **Collaboration preferences** only within their explicitly established scope.
- **Bootstrap** retrieves and applies the applicable core, including its [startup and continuity rules](framework/core.md#human-ai-collaboration-mode). Use the reduced configuration only with a revision containing those rules. For older explicit pins, retain the matching configuration. Reconcile existing installed instructions with the applicable revision and preserve permissions and project-specific constraints; do not migrate pins or replace installed instructions automatically.
- **[Reporting (optional)](project-configuration.md#reporting-optional)** adds a framework summary to responses. **[Interaction preferences (optional)](project-configuration.md#interaction-preferences-optional)** sets a format for questions. Include either paragraph only when you want that behaviour.

Reuse existing authoritative records and establish information as the work needs it. If a needed record is missing, propose the smallest addition within the project's authority. Use an authorized connection or a permitted copy of the guidance. Agree on update authority separately from technical access. Where direct writes are unavailable, an authorized person can save the proposed update, then inspect and confirm the saved authoritative content under [CI6](framework/core.md#core-obligations).

### Install in your environment

Merge **Project Instructions** into the effective native entry point and preserve existing rules and permissions. Place **Project Purpose** and other project information in native fields or existing records where appropriate. Use supplementary materials only when the project needs the platform-specific capability.

| Environment | Native entry point and supplementary material |
| --- | --- |
| ChatGPT Projects | Use the project name, **Project settings → Instructions** and authorized project sources. [ChatGPT Projects adoption guide](adoption/chatgpt-projects.md) · [Projects in ChatGPT](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) |
| Claude Projects | Prepare separate content for the project name, description and instructions, and use project knowledge for authorized sources. In classic Projects, Claude cannot read the name or description in conversation, so include the purpose in the instructions or accessible project knowledge. [Claude project setup](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects) |
| Claude CoCreate | Use native project configuration. A previously established standing Collaborate preference has [its own scoped instructions](adoption/claude-cocreate.md). |
| Microsoft 365 Copilot | Use a Notebook's custom instructions and authorized references where available. For an applicable declarative agent, use its instructions and knowledge sources. With web access restricted, use supported files or an authorized OneDrive or SharePoint source where permitted. [Copilot Notebooks](https://support.microsoft.com/en-us/microsoft-365-copilot/get-started-with-microsoft-365-copilot-notebooks) · [Agent Builder](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-build-agents) |
| Codex | Merge into the effective `AGENTS.md` or active project override. [Project instructions](https://learn.chatgpt.com/docs/agent-configuration/agents-md) |
| Claude Code | Use the project's `CLAUDE.md` and preserve existing imports. Use the [startup adapter](adoption/claude-code/README.md) if the project needs the named agent and Plan default. |
| GitHub Copilot | Use the repository instructions supported by the client, such as `AGENTS.md` or `.github/copilot-instructions.md`. Use the [VS Code custom agent](adoption/github-copilot/README.md) if the named profile is needed. [Support matrix](https://docs.github.com/en/copilot/reference/custom-instructions-support) |

### Verify configuration and application

Open a fresh conversation in the intended client. Check that the AI can retrieve the project purpose and effective instructions, then check its framework retrieval report and that it recognizes an applicable explicit arrangement choice or asks for one when needed. Use a representative task to see whether the AI applies a real project constraint. Where authorized and useful, test a reversible record update and read back the saved result.

Expand verification when reliance warrants it. For example, check a resumed conversation, an explicit switch, a worker handoff or recovery from missing essential guidance in a disposable project. Check native permissions separately wherever enforcement matters. Report what you observed, the client version, what remains unverified and any interventions. Recheck affected capabilities when the framework revision or environment changes.

## Improve the framework

Use the framework in real work. Record useful results and recurring friction with the applicable revision where available. Distinguish observed outcomes from expected benefits and protect confidential information. See [SP6](framework/practices.md#sp6-reflection-and-improvement) for evaluating improvements and [Contributing](CONTRIBUTING.md) to propose them.

## Copyright and license

Copyright © 2026 Robert Rongen.

The original Human–AI Collaboration Framework documentation in this repository is licensed under [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). See [LICENSE](LICENSE) for the full terms. Referenced third-party materials remain subject to their own terms.

You may use, share and adapt the framework, including commercially. When sharing it, credit Robert Rongen, link to the [canonical repository](https://github.com/robertrongen/human-ai-collaboration-framework) and the license, and indicate any changes. Share adaptations under CC BY-SA 4.0 or another license permitted by its ShareAlike terms. Independent adaptations do not imply endorsement by the original author.

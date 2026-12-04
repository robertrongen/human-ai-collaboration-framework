# Human-AI Collaboration Framework

*Introduction and Getting Started*

Early adopter programme participant guide

## 1. Purpose

The Human-AI Collaboration Framework provides behavioural instructions for AI-assisted work. It combines human experience and judgement with AI knowledge, creativity and execution capability.

It aims to improve problem framing, outcome quality, efficiency, human understanding and decision authority, project continuity and learning. These benefits are intended, not established. The early adopter programme tests the framework in real projects.

## 2. How the framework works

Project instructions tell the AI where to retrieve the framework and which project rules apply. The framework remains separate from project information, which can be maintained across conversations in an authorized folder or repository.

![The human sets intent and retains decision authority. Project instructions guide the AI, which retrieves the framework and updates project records only when authorized.](assets/userguide/framework-implementation.png)

*Figure 1. Framework implementation structure.* [View full-size structure diagram](assets/userguide/framework-implementation.png)

Choose the collaboration arrangement at startup using the [project instructions](adoption/custom-collaboration-mode/project-configuration.md#start-a-human-facing-conversation).

- **Collaborate.** Explore the problem, challenge assumptions and establish direction together.
- **Delegate.** Assign understood work within agreed constraints and permissions. The AI executes and verifies, escalating consequential decisions.

You can explicitly switch arrangements. You retain consequential decisions and authority over project information. The AI maintains authorized project records where supported.

## 3. Getting started

Select a real project in your preferred AI environment. For the early adopter programme, full adoption is preferred and partial adoption is accepted.

![Five steps: choose a project, set up a project space, add instructions, connect project information and start collaborating.](assets/userguide/getting-started.png)

*Figure 2. Getting started: five steps.* [View full-size five-step diagram](assets/userguide/getting-started.png)

Use the [framework revision policy](framework/core.md#framework-revision). The platforms in the chart are examples. Platform-specific addenda are deferred. Use the [setup-help prompt](#4-need-help-with-setup) if needed.

- **Steps 1–2.** Choose a meaningful project and create or select a workspace.
- **Step 3.** Fill in and install the [project configuration](adoption/custom-collaboration-mode/project-configuration.md) using the [README setup reference](README.md#setup-reference-for-the-ai). Preserve existing project rules. See the [worked example](example_project_instruction.md) for sample project details.
- **Step 4.** Make the existing authoritative project records accessible. Specify permitted updates and restrictions. Verify access and, where authorized, test writing and reading back a record.

  When direct writes are unavailable, an authorized person can save the proposed update, then inspect and confirm the saved authoritative content. If persistence is unavailable, test the collaboration methodology on work that can proceed independently. Record these limitations.
- **Step 5.** Open a fresh conversation. Check the retrieval report and selection against the [startup instructions](adoption/custom-collaboration-mode/project-configuration.md#start-a-human-facing-conversation). Resolve essential retrieval or startup failures before relying on the framework.

## 4. Need help with setup?

If you need help with configuration, use this prompt:

> Help me configure a project using the [Human-AI Collaboration Framework README](https://github.com/robertrongen/human-ai-collaboration-framework). Read the published core linked there and follow the README setup reference. Help me fill in and install the project configuration using our authoritative records, rules and permissions. Check available capabilities and report any access gaps.

The framework provides behavioural guidance, not a substitute for technical access controls.

## 5. Help improve the framework

Use the framework in your normal project work. Note useful or problematic interactions and the reported framework revision where convenient. Do not retain or disclose confidential material without authorization. A short interview will collect feedback on the experience.

## Further information

[Human-AI Collaboration Framework on GitHub](https://github.com/robertrongen/human-ai-collaboration-framework). Developed by Robert Rongen.

Framework documentation licensed under [Creative Commons Attribution-ShareAlike 4.0 International](LICENSE).

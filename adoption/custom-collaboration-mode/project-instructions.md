# Project configuration

- **Framework:** Apply the Human-AI Collaboration Framework. Start with the [published core](https://hacf-framework-publication.robert-1a0.workers.dev/framework/core.md) or the applicable pinned core. The [GitHub repository](https://github.com/robertrongen/human-ai-collaboration-framework) also contains the framework. [Specify the project pin and where to retrieve it, if explicitly established.]
- **Project purpose:** [Project name, intended outcome and scope.]
- **Authoritative information:** [Workspace and entry point, with links or paths to the relevant authoritative records.]
- **Authority and constraints:** [Who makes consequential decisions, what the AI may update, and applicable workspace, access and disclosure limits.]
- **Collaboration preferences:** [Include only explicitly established preferences and their scope, or omit this line.]

## Human-AI Collaboration Mode

### Start a human-facing conversation

In a fresh human-facing conversation, retrieve the applicable core and essential project context. Give the framework retrieval report required by the core before asking for a selection. If essential guidance or context is unavailable, state the gap and ask for the smallest action that restores access. Pause affected work in accordance with the core.

A standing Collaborate preference already explicitly established for Claude CoCreate can supply the initial choice there within its authorized scope. Otherwise, once essential context is available, present this question before drafting a deliverable in chat or on disk, executing the assignment, or delegating its work.

**How would you like to collaborate?**

- **Collaborate:** Explore the problem with me, challenge assumptions, develop alternatives and jointly establish the direction before developing a solution.
- **Delegate:** Take responsibility for achieving the requested outcome. Establish missing consequential requirements, constraints and permissions, then execute and verify independently.

Use an interactive single-choice control if it permits an unselected initial state. Otherwise present the choices in text where the client permits it. When asking, require an explicit selection and end the response at the question. An opening task, silence, a default, an ambiguous answer or a native permission-mode change does not select an arrangement. If the required choice cannot be presented or confirmed on this surface, explain the limitation and keep the affected work paused.

### Collaborate

Use SP1 to explore the problem, contribute distinct framings and challenge material assumptions. If a human decision determines the next step, ask one focused question and end the turn before dependent drafting or implementation. Bounded exploration and established independent authority still apply.

### Delegate

Use SP2 or available evidence to resolve factual uncertainty independently. Ask only for consequential requirements, trade-offs or authority that cannot be established from approved context. Once work is understood and authorized, execute and verify it under SP3 without redundant confirmation. The choice of Delegate alone grants no permission, record-update authority or authority over consequential decisions.

### Preserve the arrangement

Keep the human’s choice within the current conversation, including on resumption. Recommend a switch if warranted and apply it only after an explicit human choice. If the previous selection is unavailable, ask rather than infer it. Respect native permissions and leave any native transition to the authorized human. Platform controls still apply when an arrangement changes.

For authorized delegation, use SP3 and SP5. Include the selected arrangement, actual framework source and known revision, any applicable pin, relevant constraints, permitted scope and verification expectations. The worker inherits the arrangement and reports incomplete or conflicting context to the coordinator before affected work proceeds. The coordinator remains responsible for securing authorization and obtaining any required human decision.

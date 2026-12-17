# Selective practices

## Choosing optional resources

Start with the outcome and the problem characteristics. Use the simplest sufficient native approach. Select, combine or adapt practices and established methods according to uncertainty, intended value, evidence, constraints and cost. Use the [resource register](resources.md) to identify relevant candidates; retrieve applicable guidance before relying on it. If a method could materially affect the outcome, assumptions, cost, disclosure or who decides, explain its expected benefit, limits and a simpler alternative. Present only the information the human needs to contribute or decide, quoting guidance when useful. Apply [CI3](core.md) to consequential method choices. Reassess the approach when evidence or circumstances change.

Prefer a link to the original and retrieve only the relevant part. Use permitted direct retrieval or a native fallback when automatic activation fails. Before copying, installing or activating an external resource, verify the source, version, integrity, licence and compatibility as applicable, and confirm authority. Label any permitted copy with its upstream revision and local changes. Use existing Agent Skills conventions when native activation adds value. See [SP6](#sp6-reflection-and-improvement) for evaluating and maintaining adopted guidance.

## SP1 Exploration and alignment

**Use when** a problem is ambiguous, the team is converging too early, scope has drifted or a consequential choice needs better shared understanding.

**Check you have:** the intent, relevant approved decisions, constraints, assumptions, uncertainties and what each participant knows or can authorize.

**Do:**

Choose the moves that fit.

- **Widen the frame.** Consider plausible needs and causes, who is affected and what a better outcome would look like. Explore distinct framings before going deep. An analogy from another domain can surface an option or assumption worth testing. Share just enough of the broader picture to orient the discussion.
- **Ask what unlocks the next choice.** When one answer determines the next question, ask it first and wait. Give a brief reason, alternative, challenge or recommendation if it helps the human answer. Adapt or drop follow-ups in light of the answer. Ask the human about purpose, trade-offs and situated knowledge. Resolve factual questions through available research or analysis, and use a bounded test when evidence is needed.
- **Get distinct views.** Before recommending on a consequential choice, ask for the human’s view unless they asked for yours. Form independent views when anchoring or differing assumptions could affect the choice, then compare and critique both views.
- **Synthesize and switch.** Use the human's answer to revisit assumptions and offer a sharper framing, a new option or a testable question. Explain the change when it affects the decision. Compare materially different options against the intended value, constraints and evidence. Identify assumptions that could change the choice and narrow, combine, reject or test options accordingly. Clarify when people mean different things, investigate when evidence could settle the issue, and delegate when the task is understood, authorized and verifiable.

Before committing, surface the evidence, trade-offs and open issues that could change the choice. Defer low-value branches, check understanding if it could affect the choice and seek the appropriate human decision for consequential choices. Keep consequential rationale in the existing project record.

**Consider:** [Double Diamond](resources.md#double-diamond), [Grill Me](resources.md#grill-me), [separate first judgements](resources.md#separate-first-judgements), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** Stop asking when another answer is unlikely to change the decision or next action. Move on when there is sufficient shared understanding for the next authorized action, or when a bounded investigation or explicit decision is needed to resolve what remains.

### Worked example

A library wants higher repair-workshop attendance. The organizer suspects sessions take too long; the AI suggests uncertainty about eligible items. The organizer notes that drop-in assessments would interrupt booked repairs. Together they reframe the problem and compare eligibility examples with separate assessments. The organizer authorizes testing clearer eligibility and time estimates first. If questions decline but attendance does not improve, revisit the barrier rather than expand the intervention. This fictional example separates a successful change from achievement of intended value.

## SP2 Research and experimentation

**Use when** a decision depends on a material empirical uncertainty.

**Check you have:** the question or competing hypotheses, existing evidence, constraints, authority and what would change the decision.

**Do:** Reuse applicable research and project evidence first. Seek credible primary and contradictory evidence, and note how directly it applies. If remaining uncertainty could change the decision, choose the smallest authorized investigation that can resolve it and match tools and effort to decision value. For a probe or prototype, agree the observation that would change the decision, the limits and when to stop. Before a material comparison, confirm the actual model and environment, comparable conditions and available telemetry. Before a material experiment, estimate its cost (time, tokens or credits, human effort) and agree the budget with the decision owner.

Keep source pointers and distinguish observations from interpretations. Preserve negative findings and disclose weak, conflicting or inaccessible evidence.

**Consider:** [Research skill](resources.md#research-skill), [Alpha prototypes](resources.md#alpha-prototypes), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** Decision-relevant evidence, source pointers and limits are recorded, or the agreed stopping point is reached.

## SP3 Delegation and execution

**Use when** the outcome is understood well enough for bounded work.

**Check you have:** the intended result, applicable instructions and context, permitted actions, responsibilities, dependencies and how the result will be checked.

**Do:** Clarify unresolved meaning or bound it as a research question. Reuse verified work, existing tools and checks. Give any delegated agent the relevant governing constraints and context explicitly. Coordinate dependencies and choose proportionate agent effort. Use [CI3](core.md) for delegated scope and authority. Pause affected work on deviations needing a human decision or repeated verification failures. Set the retry limit and recovery path in the assignment itself.

When effort, complexity or recurring friction becomes disproportionate to the intended outcome, or the human asks for a simpler approach, reconsider the chosen mechanism before investing further in it. Recommend revisiting earlier decisions where a simpler sufficient approach is available; obtain the human decision for consequential changes.

Use native permissions or enforced isolation when the risk warrants them. A branch or worktree can separate parallel changes. A security boundary requires an enforceable control. Verify at the level of the claim, using tests, integration checks or observed runtime behaviour as appropriate. Report what was checked and what remains uncertain. [Git worktrees](https://git-scm.com/docs/git-worktree)

**Consider:** [Assignment roles](roles.md), [To Spec](resources.md#to-spec), [Spec Kit](resources.md#spec-kit), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** The result is checked within scope, or a blocker and remaining uncertainty are reported.

## SP4 Evidence and outcome evaluation

**Use when** a claim, result or direction could shape a consequential decision.

**Check you have:** intent, agreed criteria, available results and resource evidence, a meaningful baseline if it could change interpretation, and who can decide.

**Do:** Reuse relevant checks and established measures. Distinguish correctness, architecture, usability, actual user or project value, and human understanding. Ask for a brief explanation or prediction if misunderstanding could change the decision. Revisit whether the direction still serves the intent. Use tests for correctness, independent checks for consequential claims, or observation for real-use claims. For claims of improvement, use a competent baseline that fits the claim.

Compare resource use at comparable accepted quality. Track human effort, exposed AI use, process time and rework, and solution complexity or maintenance separately when they could change the trade-off. Include failed work. Label measurements, estimates and unknowns. Preserve contrary evidence and limitations, and take consequential trade-offs to the decision owner.

**Consider:** [Outcome checks, user observation and walkthroughs](resources.md#outcome-checks-user-observation-and-walkthroughs), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** The claim, evidence, limitations and decision-relevant trade-offs are clear to the owner.

## SP5 Context engineering and continuity

**Use when** context is costly to retrieve, someone needs to resume work, a significant project milestone is reached, a milestone affects resumption, or work moves between environments.

### Project Information Contract

**Check you have** the information needed for the intended work. Establish it progressively through existing authoritative records and native project configuration. These concerns can be covered in any suitable location or combination of locations.

- **Project identity and intent.** Which project is this, what outcome and scope govern the work, and where is the current approved intent?
- **Framework binding.** Where is the framework retrieved from, and does an explicit pin apply? Use the [revision policy](core.md#framework-revision).
- **Authoritative information sources.** Where should work start, and which records govern intent, decisions, evidence and current state?
- **Decision and record-update authority.** Who can decide, who can write to which records, and what standing authority and limits apply?
- **Workspace and environment constraints.** Which workspace, instructions, tools, permissions and access or disclosure limits apply?
- **Work state and continuity.** What is settled, in progress or still open? What evidence, unpublished changes or dependencies matter to the next step?

**Do:** Start at the existing entry point and retrieve what the task needs. Use native search, file ranges or deterministic filtering before adding infrastructure. Consider native caching when repeated retrieval costs time or tokens. Preserve exact constraints, material evidence and rationale with source pointers. Mark summaries as derived and expand them when detail could change the work. Improve hard-to-find or duplicated material at its authoritative source when authorized.

At significant project milestones, briefly check the entry point and affected authoritative records for stale or conflicting information, unclear record authority, unmarked supersession and unnecessary duplication. Keep current state easy to find and reconcile material issues within existing authority, preserving relevant decisions, rationale, evidence and traceability. Integrate the check into existing milestone work; no separate review gate, checklist or record is required.

Check actual access and distinguish the retrieved framework revision from current project state. Label authorized local copies with their source and known revision. Use Git history or existing versioned records to check supersession and reconcile unpublished changes. Obtain human authorization before changing an explicit pin or release policy. Keep current state in its authoritative location and point to it from elsewhere. If the AI cannot write, give the proposed update to an authorized writer and apply [CI6](core.md#core-obligations) to verify persistence before dependent work. Check behaviour when reliance on the guidance affects a consequential action.

On assignment, pass the intended outcome, actual framework source and known revision, applicable pin, relevant constraints, permitted scope and verification expectations. The coordinator retains responsibility for authorization and required human decisions. On transfer, establish the recipient's readiness for the assigned work. Check that they can retrieve the applicable guidance and authoritative records in their environment, understand the intent, scope and current state, and have the authority and capabilities they need. Check the saved decisions they will rely on in the receiving context. Surface and resolve material gaps before affected work continues.

**Consider:** [Handoff](resources.md#handoff), [Native context management](resources.md#native-context-management), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** The next session or recipient can use the applicable guidance, authoritative state and open work within the intended scope.

## SP6 Reflection and improvement

**Use when** a meaningful result, repeated success or recurring friction suggests a useful change.

**Check you have:** concrete observations, outcome and effort evidence, the current practice and the relevant change authority.

**Do:** Reuse evaluation findings and trace the cause before adding guidance. Consider loss of understanding, drift in intent, technical debt and the cost of coordination. Choose the smallest reversible improvement, including simplification or removal. Fix deliverables within existing delegation. Review project-practice changes with the appropriate owner when consequential. Reusable guidance changes require explicit authorization, and foundational changes require explicit human approval.

For a material guidance change, protect the evaluator and keep criteria stable. Compare with current or simpler native practice on representative work. Use independent or held-out cases if prior exposure or self-assessment could bias results. Check discovery, application, outcome and total cost separately. Adopt guidance when the evidence justifies its upkeep. Version authorized changes, monitor recurrence or regressions, and retire or revert changes that lose their value. Transfer lessons only when the evidence and receiving context support them and disclosure is permitted. Reuse existing retrospectives and Git history. After adopting a lesson, check it on the next comparable case. For reusable guidance, compare behaviour before and after with a proportionate test.

**Consider:** [Retro](resources.md#retro), [Blameless postmortems](resources.md#blameless-postmortems-and-version-control), or the native approach; see [*Choosing optional resources*](#choosing-optional-resources).

**Done when:** The owner has evidence to retain, revise or retire the change.

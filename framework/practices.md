# Selective practices

## Choosing optional resources

Start with the outcome and use the simplest native method that meets the need. If another method could materially affect the outcome, assumptions, cost, disclosure or who decides, explain the expected benefit, limits and a simpler alternative. Apply [CI3](core.md) to consequential method choices. Use the [resource register](resources.md) for relevant candidates and their evidence.

Prefer a link to the original and retrieve only the relevant part. Use permitted direct retrieval or a native fallback when automatic activation fails. Before copying, installing or activating an external resource, verify the source, version, integrity, licence and compatibility as applicable, and confirm authority. Label any permitted copy with its upstream revision and local changes. Use existing Agent Skills conventions when native activation adds value. See [SP6](#sp6-reflection-and-improvement) for evaluating and maintaining adopted guidance.

## SP1 Exploration and alignment

**Use when** a problem is ambiguous, the team is converging too early, scope has drifted or a consequential choice needs better shared understanding. Bring the intent, relevant approved decisions, constraints, assumptions, uncertainties and what each participant knows or can authorize.

**Choose the moves that fit.**

- **Widen the frame.** Consider plausible needs and causes, who is affected and what a better outcome would look like. Explore distinct framings before going deep. An analogy from another domain can surface an option or assumption worth testing. Share just enough of the broader picture to orient the discussion.
- **Ask what unlocks the next choice.** When one answer determines the next question, ask it first and wait. Give a brief reason, alternative, challenge or recommendation as useful. Adapt or drop follow-ups in light of the answer. Ask the human about purpose, trade-offs and situated knowledge. Resolve factual questions through available research or analysis, and use a bounded test when evidence is needed.
- **Get distinct views.** If a recommendation could anchor a consequential choice, invite the human’s own view before sharing yours. Form independent views where useful, then compare assumptions and invite critique of both views.
- **Synthesize and switch as needed.** Use the human's answer to revisit assumptions and offer a sharper framing, a new option or a testable question. Explain the change when it affects the decision. Clarify when people mean different things, investigate when evidence could settle the issue, and delegate when the task is understood, authorized and verifiable.

**Check before committing.** Surface the evidence, trade-offs and open issues that could change the choice. Stop asking when another answer is unlikely to change the decision or next action. Defer low-value branches, check understanding when useful and seek the appropriate human decision for consequential choices. Keep consequential rationale in the existing project record. See the [worked example](methodology.md#worked-example).

**Methods and evidence.** The Double Diamond informs wider exploration. Grill Me is practitioner guidance on asking prerequisite questions first. SP1 adapts that idea to the value of the next answer. Separate first judgements draw on a bounded decision study that found lower overreliance alongside a usability trade-off. Joint performance varies by task, and these adaptations remain untested here. [Design Council](https://www.designcouncil.org.uk/resources/the-double-diamond/) · [AI Hero’s Grill Me](https://www.aihero.dev/skills-grill-me) · [Buçinca et al.](https://kgajos.seas.harvard.edu/papers/bucinca21trust.pdf) · [Vaccaro et al.](https://www.nature.com/articles/s41562-024-02024-1)

## SP2 Research and experimentation

**Use when** a decision depends on a material empirical uncertainty. Bring the question or competing hypotheses, existing evidence, constraints, authority and what would change the decision.

Reuse applicable research and project evidence first. Seek credible primary and contradictory evidence, and note how directly it applies. Where uncertainty still matters, choose the smallest authorized investigation that can resolve it. For a probe or prototype, agree the observation that would change the decision, the limits and when to stop. Before a material comparison, confirm the actual model and environment, comparable conditions and available telemetry. Match tools and effort to the decision value.

Keep source pointers and distinguish observations from interpretations. Preserve negative findings and disclose weak, conflicting or inaccessible evidence. For a bounded prototype, borrow the practice of testing the riskiest assumption from the GOV.UK Service Manual. Its guidance does not establish what will work in a particular project. [GOV.UK on alpha prototypes](https://www.gov.uk/service-manual/agile-delivery/how-the-alpha-phase-works)

## SP3 Delegation and execution

**Use when** the outcome is understood well enough for bounded work. Bring the intended result, applicable instructions and context, permitted actions, responsibilities, dependencies and how the result will be checked. Clarify unresolved meaning or bound it as a research question.

Reuse verified work, existing tools and checks. Give any delegated agent the relevant governing constraints and context explicitly. Coordinate dependencies and choose proportionate agent effort. Let authorized routine work proceed. Pause affected work when a material deviation needs a human decision or verification repeatedly fails. Limit retries and keep a practical recovery path for consequential changes.

Use native permissions or enforced isolation when the risk warrants them. A branch or worktree can separate parallel changes. A security boundary requires an enforceable control. Verify at the level of the claim, using tests, integration checks or observed runtime behaviour as appropriate. Report what was checked and what remains uncertain. [Git worktrees](https://git-scm.com/docs/git-worktree)

## SP4 Evidence and outcome evaluation

**Use when** a claim, result or direction could shape a consequential decision. Bring intent, agreed criteria, available results and resource evidence, a meaningful baseline where useful, and who can decide.

Reuse relevant checks and established measures. Distinguish correctness, architecture, usability, actual user or project value, and human understanding. Invite a brief explanation or prediction of a consequence if understanding matters. Revisit whether the direction still serves the intent. Use tests, independent checks or observation of real use as appropriate to the claim. For claims of improvement, use a competent baseline that fits the claim.

Compare resource use at comparable accepted quality. Track human effort, AI use where exposed, process time and rework, and solution complexity or maintenance effort separately when material. Include failed work. Label measurements, estimates and unknowns. Preserve contrary evidence and limitations, and take consequential trade-offs to the decision owner.

## SP5 Context engineering and continuity

**Use when** context is costly to retrieve, someone needs to resume work, or a handoff crosses environments. Bring the approved framework revision, authoritative project locations, current intent and work state, and access and disclosure limits.

Keep authoritative sources clear and easy to find. Start at the existing entry point and retrieve only what the task needs. Use native search, file ranges or deterministic filtering before adding infrastructure. Load details as needed, resume from a concise record and consider native caching for repeated context. Preserve exact constraints, material evidence and rationale with source pointers. Mark summaries as derived and expand them when detail could change the work. Improve hard-to-find or duplicated material at its authoritative source when authorized.

Distinguish the approved framework version from current project state. Check actual access, revision and unpublished changes, then verify application through behaviour when it matters. Use authority and explicit supersession to resolve contradictions. Pause affected consequential work if the conflict remains. For authorized writes, check the expected revision and read back the result. Reuse Git history or the project’s existing versioned records. Keep local copies tied to the approved revision and obtain approval before switching versions.

## SP6 Reflection and improvement

**Use when** a meaningful result, repeated success or recurring friction suggests a useful change. Bring concrete observations, outcome and effort evidence, the current practice and the relevant change authority.

Reuse evaluation findings and trace the cause before adding guidance. Consider loss of understanding, drift in intent, technical debt and the cost of coordination. Choose the smallest reversible improvement, including simplification or removal. Fix deliverables within existing delegation. Review project-practice changes with the appropriate owner when consequential. Reusable guidance changes require explicit authorization, and foundational changes require explicit human approval.

For a material guidance change, protect the evaluator and keep criteria stable. Compare with current or simpler native practice on representative work, using independent or held-out cases where useful. Check discovery, application, outcome and total cost separately. Adopt guidance when the evidence justifies its upkeep. Version authorized changes, monitor recurrence or regressions, and retire or revert changes that lose their value. Transfer lessons only when the evidence and receiving context support them and disclosure is permitted. Reuse existing retrospectives and Git history. Borrow cause-focused reflection from blameless postmortems when an incident warrants it. [Google SRE on learning from failure](https://sre.google/sre-book/postmortem-culture/)

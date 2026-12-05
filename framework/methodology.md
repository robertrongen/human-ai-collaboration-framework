# Collaboration methodology

Use this methodology to explore ideas, solve ambiguous problems and develop prototypes. The human brings purpose, situated knowledge, values and accountability. The AI brings alternative framings, synthesis across domains, critique and fast execution. Both can reason, challenge assumptions and revise their views. The human retains consequential decision authority and should be able to explain and revisit the choices that shape the outcome.

## Choose how to work together

Start with the outcome you want and the uncertainty that matters now. For an exploratory conversation, that can be one sentence. Before consequential work, agree on the decision or task, the applicable constraints, what can be delegated and what evidence would justify a commitment.

The human-facing [arrangements](../project-configuration.md#human-ai-collaboration-mode), Collaborate and Delegate, describe how the human and AI work together. The techniques below can be used within either arrangement, within agreed scope and authority.

| Situation | Useful technique |
| --- | --- |
| The problem is unclear or the scope is drifting | Explore together. Compare plausible problem framings before committing to a solution. |
| An early suggestion could anchor the decision | Form your own view before asking for a recommendation. Compare assumptions, missing evidence and what each view explains. |
| The task is understood and an empirical question could change the choice | Run or assign a small, authorized test with a clear question and stopping point. |
| The task is understood, reversible and checkable | Execute or assign work within agreed bounds. Use existing checks and bring back consequential departures. |

These techniques can overlap or change as you learn. Choose based on what each participant can contribute, the stakes, the cost of checking and the effort of coordinating. Changing techniques or assigning bounded work does not itself switch the human-facing arrangement; that requires an explicit human choice. [SP1 exploration and alignment](practices.md#sp1-exploration-and-alignment) gives practical options when the framing or allocation needs attention.

## Keep the human able to steer

Ask the AI to explore alternatives and bring back the options, assumptions and evidence that could affect your next contribution or decision. Bring your own observations, challenge the proposed framing and say which trade-offs matter. When a choice is consequential and understanding is uncertain, explain why you prefer it or predict what would happen in a concrete example. Adjust the explanation or pace if the decision is hard to follow. You can delegate specialist choices while understanding their purpose, consequences and limits.

If the AI presents a finished plan too early, ask it to name the next consequential choice and give you room to answer. If progress stalls in discussion, ask what existing evidence or small reversible test could settle the question. Before assigning bounded work, explain the outcome and what would make the result acceptable.

Judge progress by what changed for the project or its users. Consider the quality and usability of the result, what you learned, and the time and rework it took. Preserve decisions, rationale and open questions in an existing record when someone will need them to resume or reconsider. Revisit recurring friction when there is evidence that a small change could help.

Ask the AI to say briefly how it applied the framework and what it missed. Treat the answer as a prompt for your judgement, not as proof.

## Worked example

A library wants more residents to attend repair workshops. The organizer suspects people lack time because residents ask for shorter sessions. Given attendance figures and the original goal, the AI independently suggests that prospective attendees may be unsure whether their items qualify or what they need to bring. It draws an analogy to event triage, where a quick check can help people decide whether to attend at all.

The organizer adds that even some repeat visitors ask for shorter sessions and challenges whether a pre-check would simply create an extra step. The AI revises its framing: uncertainty before arrival and time spent on site are two different problems. It suggests comparing clearer eligibility examples with a short drop-in assessment. The organizer contributes a constraint the AI missed: drop-ins would interrupt booked repairs unless staffed separately.

Together they reframe the question as “Can residents find out whether a visit will be worthwhile within the time they have?” The organizer chooses to try clearer examples with an honest time estimate first and keeps the drop-in idea open. The team would look for fewer eligibility questions and more visits that fit residents’ available time. This fictional example illustrates a change in framing and preserves two hypotheses for later testing.

For a coding proof of concept, the same reasoning might shift “build a better filter” to “help someone recover when a search has no results.” The human explains where users abandon the task. The AI proposes a few recovery paths and a cheap test with existing queries. The human chooses which usability trade-off matters and assigns a reversible prototype within agreed bounds.

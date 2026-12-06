# Microsoft 365 Copilot adoption

This optional setup and recovery supplement can be consulted when the [Quick Start](../README.md#quick-start) needs platform-specific support. The [common setup reference](../README.md#ai-assisted-project-initialization) and [project configuration template](../project-configuration.md) are optional aids. The applicable core governs collaboration. This supplement covers Microsoft 365 Copilot Notebooks and, where needed, declarative agents in Agent Builder. It does not require Copilot Studio or a new integration.

## Identify and configure the environment

Check the actual account, license, tenant, client, available features, information-access permissions and organizational policies. Prefer an existing Copilot Notebook when its instructions and references meet the project's needs. Do not assume that features available in Copilot Chat also apply in Notebooks or agents.

In the intended Notebook, open Instructions from the more-options menu (or Copilot instructions in OneNote). Merge the completed HACF configuration into existing instructions and save. Preserve existing rules, explicit revision pins and permissions. If the AI cannot inspect or save the settings, give the human the reconciled copy-ready text and ask them to verify the saved configuration. See [Notebook instructions](https://support.microsoft.com/en-us/microsoft-365-copilot/provide-custom-instructions-for-your-microsoft-365-copilot-notebook).

## Provide applicable framework guidance

Follow the [revision policy](../framework/core.md#framework-revision). Notebook answers are grounded in added references, not unrestricted web search or automatic access to all organizational content. Use a supported public URL reference where available, or a permitted revision-labelled copy of the core and needed practices in an approved file format and location. Add the README and setup guidance when needed for initialization or recovery. Verify retrieved contents and applicable revision; do not treat an added reference as proof of activation or freshness.

If external retrieval is restricted, use the authorized fallback where available or ask the human to supply the applicable guidance through an approved source. Do not bypass tenant restrictions. Follow the core fallback when essential guidance is missing or incompatible. See [Notebook grounding](https://support.microsoft.com/en-us/microsoft-365-copilot/how-microsoft-365-copilot-notebooks-works).

## Connect authoritative information

Reuse the existing authorized records in SharePoint, OneDrive or another supported location. Add the authoritative entry point directly as a reference where possible. Add only relevant, permitted sources. Supported formats, reference limits and grounding capabilities vary by license and client. Check source content and revision rather than assuming all files in a referenced folder were retrieved. See [Notebook references](https://support.microsoft.com/en-us/microsoft-365-copilot/add-references-to-your-microsoft-365-copilot-notebook).

Keep private information within its approved location. Do not share a Notebook, agent or linked file without authority; Notebook sharing can also invite recipients to linked files. Verify the actual access and sharing effects under tenant policy.

Distinguish reading records, drafting text, creating a document and updating an existing authoritative record. Verify the specific available action and write authority before relying on direct updates. A generated answer or Copilot Page is not proof of persistence in an existing record. Where direct editing is unavailable, supply the proposed update to an authorized human writer and verify the saved authoritative content under [CI6](../framework/core.md#core-obligations).

## Optional declarative agent

If the project needs a reusable agent rather than a Notebook, use Agent Builder where authorized. Reconcile the agent's instructions and knowledge sources with the common configuration. Check enabled capabilities, licensing and actual grounding; test before use or sharing. Do not assume that configuring knowledge grants write access or that Agent Builder can author external-service actions. Do not introduce additional actions or infrastructure unless the project requires them and the human approves. See [Agent Builder](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/agent-builder-build-agents) and [knowledge sources](https://learn.microsoft.com/microsoft-365/copilot/extensibility/knowledge-sources).

## Verify activation and continuity

Follow the [common verification guidance](../README.md#verify-configuration-and-application). Use a fresh conversation in the intended environment with a representative read-only planning request. Check the actual framework source and revision, retrieved authoritative context, a real project constraint and focused human input before consequential dependent work. Test an authorized record update only when needed. On resumption or transfer, retrieve the current authoritative entry point and any necessary handoff under [SP5](../framework/practices.md#sp5-context-engineering-and-continuity). Preserve permissions and decisions. Report observed behaviour, interventions and unverified capabilities. Keep this guide as setup and recovery material.

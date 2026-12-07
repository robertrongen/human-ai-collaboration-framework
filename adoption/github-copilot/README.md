# GitHub Copilot optional named agent

Ordinary HACF adoption uses native instructions and the [Quick Start](../../README.md#quick-start). This adapter is optional; use it only when a named startup entry point is useful in the actual VS Code Copilot harness.

## Optional named agent

Use native repository instructions for ordinary chats. When you need the named **Human-AI Collaboration** agent, keep the completed [project configuration](../../project-configuration.md) at the adopting repository root and copy the [agent profile](.github/agents/human-ai-collaboration.agent.md) into `.github/agents/`. Preserve existing scoped instructions and any narrower tool policy. Follow the [README setup](../../README.md#setup-reference-for-humans-and-ai) for the rest of the configuration.

Select **Human-AI Collaboration** in the agent picker for a fresh chat. Where supported, you can select the agent with `code chat --mode human-ai-collaboration "<opening request>"`. Check the selected profile and startup behaviour. Project-wide automatic selection remains unverified. [Custom agent reference](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference) · [VS Code CLI](https://code.visualstudio.com/docs/configure/command-line#_start-chat-from-the-command-line)

The profile is a bootstrap adapter, not an access-control boundary. Check effective tool availability, approved actions and restrictions separately; preserve any existing narrower controls. Do not assume the profile or its tool configuration behaves identically in another harness.

## Verify activation

Follow the [common verification guidance](../../README.md#verify-configuration-and-application). Check the selected profile, effective instructions, applicable framework revision and native permissions in a fresh session. The named profile is not proof of automatic activation or sustained compliance.

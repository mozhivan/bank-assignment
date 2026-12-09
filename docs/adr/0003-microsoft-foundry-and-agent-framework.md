# Microsoft Foundry and Microsoft Agent Framework, with a mock chat client in the prototype

The assistant's agents and workflows are built on Microsoft Agent Framework (MAF, Python), and models are reached through Microsoft Foundry. The prototype uses the same MAF agents, tools and workflows as production would. The only difference is that a mock chat client stands in for the Foundry model client and returns scripted responses, so swapping in a real model is a configuration change, not a rewrite.

## Considered Options

- **Plain Python pipelines with no framework**: least machinery and easiest to trace, but the prototype would then differ from what we'd propose for production, and we'd have to build human-in-the-loop pauses, saved state and telemetry ourselves.
- **LangGraph**: mature graph orchestration with human-in-the-loop support, but it lives outside the Microsoft platform that the model hosting, identity (Entra ID) and monitoring would sit on.

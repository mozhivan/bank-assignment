# Models run in the UAE on reserved Foundry capacity

CBUAE's Outsourcing Regulation (Circular 14/2021, Art. 6.1 and 6.3) requires confidential customer data to stay in the UAE. Sending it abroad needs CBUAE approval and each customer's written consent. In Azure UAE North, GPT models process in-region only on Regional Provisioned (reserved) deployments, so production uses Microsoft Foundry in UAE North on Regional Provisioned capacity for generation and in-region pay-as-you-go for embeddings. The specific model is chosen through an evaluation gate rather than fixed upfront. See `docs/research/uae-context.md` for sources.

## Considered Options

- **Azure "Global" pay-as-you-go deployments**: cheapest and widest choice of models, but traffic may be processed outside the UAE, which breaks Art. 6.3. Rejected.
- **Core42 sovereign cloud / CBUAE Sovereign Financial Cloud with Jais or another open model**: the strongest sovereignty story, but it leaves the Foundry and MAF platform (ADR-0003). Kept under watch, because CBUAE's stance on that cloud may change.
- **On-premise open models (Jais 2, Qwen3; bge-m3 for embeddings)**: full control, but CBD would have to run its own GPUs and model serving. This is the documented exit plan and the fallback for Arabic-specialist work.

## Consequences

- The pilot carries a fixed monthly cost for reserved capacity even at low usage. The business case has to budget for it.
- Only models offered as Regional Provisioned in UAE North are eligible. Recheck the list before each model change.
- All model access goes through MAF's chat-client interface, so moving to one of the other options means changing configuration and passing evaluation, not rewriting agents.
- The prototype calls no external service. It uses the mock chat client, and local stand-ins for the databases and embeddings.

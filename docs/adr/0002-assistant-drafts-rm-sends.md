# The assistant drafts, the Relationship Manager sends

The assistant never writes to a system of record or contacts a **Customer** by itself. Every **Call Report**, **Follow-up Task** and email it produces is a **Draft**, and only the **Relationship Manager**'s explicit approval saves it to CRM. An approved email goes to the RM's outbox as a draft, and the RM sends it from their own mailbox. This holds in the production design too, not just the prototype. It keeps accountability for anything said to a Customer with a named banker, which keeps conduct risk and complaints handling inside CBD's existing controls.

## Consequences

- Agent tools that change data come in pairs: a `propose_*` tool that the agent may call, and a `commit_*` action that only the approval endpoint, acting for the signed-in RM, can call.
- Moving to automatic sending later, even for low-risk messages, needs a new ADR and sign-off from Compliance.

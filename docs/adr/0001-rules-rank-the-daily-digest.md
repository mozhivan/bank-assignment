# Rules, not the LLM, detect and rank Alerts in the Daily Digest

Deterministic rules detect each **Alert** and score it on severity, exposure (AED) and urgency, and the **Daily Digest** is ordered by that score. The LLM only writes the "why call today" reason and suggested talking points for Customers the rules have already selected. We chose this so the ranking is explainable and auditable for Risk and Compliance, and so a model can never silently drop or demote an Overdraft Limit Breach.

## Considered Options

- **LLM reads raw signals and decides what matters and in what order**: more flexible, and catches patterns the rules miss, but it isn't reproducible, can't be explained to an auditor, and fails silently. Rejected for v1. A later phase may let a model *suggest* new rules, which a human reviews before they go live.

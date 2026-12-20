# Free-only operating policy

**Status: binding project requirement.** Jarvis must be designed, developed, tested, and operated with a total cash cost of **$0**. This is not a preference or a temporary optimization target.

## Hard rules

- Do not create, enable, deploy, or provision any resource that can incur a charge.
- No paid hosting, compute, databases, storage, domains, bandwidth overages, AI APIs, model subscriptions, credits, or paid developer tools.
- No paid trials, introductory credits, or free tiers that silently convert to paid usage.
- Do not attach a payment method, accept a paid plan, or raise a quota.
- Do not assume that a product is free because it has a free signup, a trial, a credit grant, or a usage allowance.
- Never trigger an autonomous agent swarm or model workload against a metered provider.
- If a free tier has limits, verify the current terms and hard spending controls before relying on it. If zero-dollar operation cannot be guaranteed, do not use it.
- Do not ask the user to disclose passwords, API keys, payment details, or other secrets in chat.

## Allowed approaches

- Public GitHub repository features and GitHub Actions only within verified no-cost allowances, with no paid add-ons or overages.
- Local development using free, open-source software, including Ollama when run on already-owned hardware. Local compute is not cloud compute; do not represent it as cloud-hosted.
- Free public resources only after checking that the specific feature and expected usage remain $0 and cannot create charges.
- Cloud deployment only if a provider offers a genuinely no-cost plan for the required always-on app, database, storage, bandwidth, and inference, with no payment method or automatic billing exposure. If no such verified option exists, cloud deployment and live inference remain blocked.

## Approval and safety gate

Before any action that could create a bill, change a plan, attach billing, provision a resource, or consume metered inference, stop. Do not proceed on implied consent. The user is a minor, so any account/billing decision must be handled by a parent or guardian; however, this project requirement remains $0 even with adult involvement unless the user explicitly changes the requirement later.

## Reporting

- State the actual cost status and evidence.
- Distinguish free source code, free CI allowances, local execution, and genuinely free cloud execution.
- Never claim "free" when the service is only free temporarily, has an unverified quota, requires a payment method with possible overages, or can bill automatically.
- If a capability cannot be delivered within $0, mark it blocked and find a free alternative rather than quietly weakening the rule.

## Current deployment decision

The Railway project may remain empty for inspection only. Do not add a service, database, volume, bucket, domain, or deployment. No paid or metered AI provider may be configured. The hosted runtime is not live. Reassess hosting only when a verifiably $0 option meets the requirements above.

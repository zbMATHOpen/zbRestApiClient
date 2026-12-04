---
disclosure-default: ai-assisted
models-used:
  - GPT-5-6-Terra
  - GPT-6-1-Sol
providers:
  - OpenAI
scope: |
  Application code is AI-assisted with manual review.
  Tests are typically ai-generated.
  The code under `src/zbmath_client/generated` is generated using the
  [OpenAPI Python generator](https://openapi-generator.tech/docs/generators/python)
last-updated: 2026-10-08
---

# AI Disclosure

This repository follows the [ai-disclosure convention](https://github.com/ggfevans/ai-disclosure).

AI was mainly used for generating tests and reviewing the code.
All AI-generated code and changes made by AI were carefully reviewed and tested by humans.

## Non-AI Code Generation

The code under `src/zbmath_client/generated` is generated using the
[OpenAPI Python generator](https://openapi-generator.tech/docs/generators/python),
which is a tool that automates the generation of client libraries from OpenAPI specifications.
It is a template-based algorithm and does not use LLMs.

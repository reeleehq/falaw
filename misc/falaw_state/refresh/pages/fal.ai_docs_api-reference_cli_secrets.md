---
agent:
  instructions: Use this search API to find relevant content across this site with keywords or natural-language queries, instead of crawling individual pages. Results are returned in Markdown.
  endpoint: https://fal.ai/docs/.well-known/search?q={query}
  method: GET
  documentation: https://developers.cloudflare.com/ai-search/how-to/search-for-agents/
---

> ## Documentation Index
> Fetch the complete documentation index at: https://fal.ai/docs/llms.txt
> Use this file to discover all available pages before exploring further.

> ## Agent Instructions
> fal has two developer products. Model APIs run hosted models through an API key. fal Serverless deploys your own Python apps and models on fal GPUs.
> To call a hosted model, start with the [Quick Start](https://fal.ai/docs/documentation/quickstart.md) and the [Model APIs overview](https://fal.ai/docs/documentation/model-apis/overview.md).
> To deploy your own model with fal Serverless, start with these pages:
> - [Introduction to Serverless](https://fal.ai/docs/documentation/serverless/index.md): What fal Serverless is and the three ways to deploy on it.
> - [Installation & Setup](https://fal.ai/docs/documentation/development/getting-started/installation.md): Install the fal CLI with `pip install fal` and authenticate.
> - [Quick Start](https://fal.ai/docs/documentation/development/getting-started/quick-start.md): Build a Hello World app, test it with `fal run`, and ship it with `fal deploy`.
> - [App Lifecycle](https://fal.ai/docs/documentation/development/app-lifecycle.md): How a `fal.App` goes from code to running runners.
> - [Define Your Endpoints](https://fal.ai/docs/documentation/development/endpoints-overview.md): Structure the API endpoints that your app exposes.
> - [Deploy to Production](https://fal.ai/docs/documentation/deployment/deploy-to-production.md): Persistent URLs, authentication modes, and automatic scaling.
> - [Machine Types](https://fal.ai/docs/documentation/deployment/machine-types.md): Available GPU and CPU machine types and how to choose one.
> - [Pricing](https://fal.ai/docs/documentation/serverless/pricing.md): Per-second billing and the runner states that are billed.
> - [Scaling Parameter Reference](https://fal.ai/docs/documentation/deployment/scale-your-application.md): Parameters that control runners, concurrency, and scale to zero.
> - [Optimizing Cold Starts](https://fal.ai/docs/documentation/serverless/optimizations/optimize-cold-starts.md): Causes of cold starts and ways to make them shorter.
> - [Examples](https://fal.ai/docs/examples/index.md): Complete Serverless apps for image, video, audio, 3D, real-time, multi-GPU, and LLM workloads, and for open-source models from Hugging Face.
> - [Migrating to fal](https://fal.ai/docs/documentation/development/migrating-to-fal.md): Guides to move an existing Docker server or an app from another platform to fal.
> fal Serverless deploys need access that the fal team approves for each account. Request access at https://fal.ai/dashboard/serverless-get-started.

# fal secrets

> Set, list, and unset secrets for your fal apps with fal secrets. Store values such as HF_TOKEN as NAME=VALUE pairs, and scope each secret to an environment.

```bash theme={null}
Usage: fal secrets [-h] [--debug] [--pdb] [--cprofile] command ...

Manage fal secrets.

Options:
  -h, --help  show this help message and exit
Commands:
  command
    set       Set a secret.
    list      List secrets.
    unset     Unset a secret.
```

## Set

```bash theme={null}
Usage: fal secrets set [-h] [--debug] [--pdb] [--cprofile] [--env ENV]
                       NAME=VALUE [NAME=VALUE ...]

Set a secret.

Positional Arguments:
  NAME=VALUE  Secret NAME=VALUE pairs.

Options:
  -h, --help  show this help message and exit
  --env ENV   Target environment (defaults to main).

Examples:
  fal secrets set HF_TOKEN=hf_***
  fal secrets set API_KEY=key123 --env staging
```

## List

```bash theme={null}
Usage: fal secrets list [-h] [--debug] [--pdb] [--cprofile] [--env ENV]

List secrets.

Options:
  -h, --help  show this help message and exit
  --env ENV   Target environment (defaults to main).

Examples:
  fal secrets list
  fal secrets list --env staging
```

## Unset

```bash theme={null}
Usage: fal secrets unset [-h] [--debug] [--pdb] [--cprofile] [--env ENV] NAME

Unset a secret.

Positional Arguments:
  NAME        Secret's name.

Options:
  -h, --help  show this help message and exit
  --env ENV   Target environment (defaults to main).

Debug:
  --debug     Show verbose errors.
  --pdb       Start pdb on error.
  --cprofile  Show cProfile report.

Examples:
  fal secrets unset HF_TOKEN
  fal secrets unset API_KEY --env staging
```

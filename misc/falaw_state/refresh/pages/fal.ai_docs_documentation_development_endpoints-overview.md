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

# Define Your Endpoints

> How to define, structure, and configure the API endpoints your fal App exposes to callers.

Every [fal App](https://fal.ai/docs/documentation/getting-started/apps-and-execution) exposes one or more endpoints that callers interact with through the fal client SDKs or REST API. An endpoint is a Python method decorated with `@fal.endpoint("/path")` that receives input, runs your model or logic, and returns output. The simplest app has a single root endpoint at `/`, but you can define as many endpoints as you need at different paths, including specialized [streaming](https://fal.ai/docs/documentation/development/streaming.md) and [real-time](https://fal.ai/docs/documentation/development/realtime.md) endpoints for progressive and bidirectional communication.

This section covers everything involved in building endpoints, from defining input and output schemas to handling files, cancellations, and observability. If you have already set up your [application environment](https://fal.ai/docs/documentation/development/app-setup.md) and [loaded your model](https://fal.ai/docs/documentation/development/download-model-weights-and-files.md), this is where you define how users interact with it. Each page below focuses on a specific aspect of endpoint development. Start with a basic endpoint, then layer on the capabilities you need.

## A Basic Endpoint

At minimum, an endpoint is a method on your `fal.App` class decorated with `@fal.endpoint`. It receives typed input and returns typed output. The types you use determine both the API schema and how the [Playground](https://fal.ai/docs/documentation/model-apis/playground.md) renders the input form and output preview.

```python theme={null}
import fal
from pydantic import BaseModel

class Input(BaseModel):
    prompt: str

class Output(BaseModel):
    text: str

class MyApp(fal.App):
    machine_type = "GPU-A100"

    def setup(self):
        self.model = load_model()

    @fal.endpoint("/")
    def generate(self, input: Input) -> Output:
        result = self.model(input.prompt)
        return Output(text=result)
```

You can define multiple endpoints on the same app at different paths. Callers reach non-root endpoints by appending the path to the endpoint URL (e.g., `https://fal.run/your-username/your-app/enhance`).

```python theme={null}
class MyApp(fal.App):
    @fal.endpoint("/")
    def generate(self, input: GenerateInput) -> GenerateOutput:
        ...

    @fal.endpoint("/enhance")
    def enhance(self, input: EnhanceInput) -> EnhanceOutput:
        ...
```

## What's in This Section

The pages below cover each aspect of endpoint development. [Handle Inputs and Outputs](https://fal.ai/docs/documentation/development/handle-inputs-and-outputs.md) explains how to define Pydantic schemas that control both API validation and how the Playground renders your input form and output preview. [Working with Files](https://fal.ai/docs/documentation/development/working-with-files.md) covers downloading input files and uploading generated outputs to the CDN at runtime.

To choose between HTTP, WebSocket, and WebRTC endpoints for your latency needs, see [Choose a Latency Path](https://fal.ai/docs/documentation/serverless/latency-paths.md). For progressive output, [Streaming](https://fal.ai/docs/documentation/development/streaming.md) shows how to send partial results to clients via Server-Sent Events. For bidirectional communication with persistent connections, see [Realtime](https://fal.ai/docs/documentation/development/realtime.md). [Testing](https://fal.ai/docs/documentation/development/test-models-and-endpoints.md) covers automated endpoint testing and CI setup, [Health Checks](https://fal.ai/docs/documentation/development/add-health-check-endpoint.md) let fal detect and replace unhealthy runners, and [Cancellations](https://fal.ai/docs/documentation/development/handle-cancellations.md) show how to free GPU resources when callers cancel in-flight requests.

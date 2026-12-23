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

# Real-Time Inference over WebSockets

> Stream inputs to realtime models over a WebSocket with fal.realtime.connect() or fal_client.realtime(), with no queue. Lists the current realtime models for image, video, and speech.

Real-time inference uses WebSockets for persistent connections. The client opens one connection and sends many inputs on it. This is ideal for interactive applications like live image editing, camera-based inputs, and voice agents.

Unlike [queue-based inference](https://fal.ai/docs/documentation/model-apis/inference.md), real-time connections bypass the queue and route inputs directly to a runner. This eliminates queue wait time. Because the WebSocket keeps a persistent connection, the runner stays warm for all messages after the initial connection. The first connection can still have a cold start if no runner is available. Only models with an explicit real-time endpoint are supported.

> [!WARNING]
>
> Only models that explicitly support real-time inference can be used with the realtime client. Standard queue-based models do not have a realtime endpoint.

To compare WebSockets with HTTP requests and WebRTC, see [Choose a Latency Path](https://fal.ai/docs/documentation/serverless/latency-paths.md).

## Supported Models

These models have a realtime endpoint on fal. Each model page has a playground and the full input schema.

### WebSocket models

These models accept inputs over a WebSocket at `wss://fal.run/<model-id>`.

| Model | Model ID | Input and output |
| - | - | - |
| [FLUX.2 \[klein\] Realtime](https://fal.ai/models/fal-ai/flux-2/klein/realtime) | `fal-ai/flux-2/klein/realtime` | Edits each input image with a text prompt |
| [Bria VRMBG 3.0 Realtime](https://fal.ai/models/bria/video/background-removal/realtime) | `bria/video/background-removal/realtime` | Removes the background from live video |
| [Grok Voice](https://fal.ai/models/xai/grok-voice/realtime) | `xai/grok-voice/realtime` | Speech-to-speech voice agent. The connection relays the xAI realtime events. |
| [Kotoba Realtime Speech Translation](https://fal.ai/models/kotoba-technologies/kotoba-sts/v1/realtime_voice) | `kotoba-technologies/kotoba-sts/v1/realtime_voice` | Translates live speech into speech and text |
| [Kotoba Realtime Speech-to-Text](https://fal.ai/models/kotoba-technologies/kotoba-streaming-stt/v1/realtime) | `kotoba-technologies/kotoba-streaming-stt/v1/realtime` | Transcribes live speech |

The Grok Voice and Kotoba models use JSON event messages, not the default msgpack format. Read the model page for the message format.

### WebRTC video models

These models use the WebSocket for signaling only. After the handshake, video flows over WebRTC between the browser and the model provider.

| Model | Model ID | Input and output |
| - | - | - |
| [Lucy 2.6](https://fal.ai/models/decart/lucy-2-6/realtime) | `decart/lucy-2-6/realtime` | Edits a live camera feed with a text prompt |
| [Lucy 2.5](https://fal.ai/models/decart/lucy-2-5/realtime) | `decart/lucy-2-5/realtime` | Edits a live camera feed with a text prompt |
| [Lucy 2.1 VTON Realtime](https://fal.ai/models/decart/lucy2-vton/realtime) | `decart/lucy2-vton/realtime` | Virtual try-on on a live camera feed |

### Realtime session models

These models run an interactive session. Open the model page for the connection details.

| Model | Model ID | Input and output |
| - | - | - |
| [Krea 3 Realtime](https://fal.ai/models/krea/v3/realtime) | `krea/v3/realtime` | Edits an input image with text prompts in a realtime session |
| [H3 Max Reference Director](https://fal.ai/models/minimax/h3-max/reference-director) | `minimax/h3-max/reference-director` | Directs a continuous world with image references and text prompts |
| [Lingbot World 2](https://fal.ai/models/robbyant/lingbot-world-2) | `robbyant/lingbot-world-2` | Explorable world with movement and camera controls |
| [Abot World 0](https://fal.ai/models/alibaba/abot-world-0) | `alibaba/abot-world-0` | Explorable world with movement and camera controls |

To serve your own model in real time, see [Realtime Endpoints](https://fal.ai/docs/documentation/development/realtime.md) for WebSockets or [fal WMA](https://fal.ai/docs/documentation/development/wma.md) for WebRTC.

***

## Quick Start

This example sends one camera frame to FLUX.2 \[klein] Realtime and reads the edited image. Pass the app ID `fal-ai/flux-2/klein`. The client adds the `/realtime` path, so it connects to `wss://fal.run/fal-ai/flux-2/klein/realtime`.

```javascript JavaScript theme={null}
import { fal } from "@fal-ai/client";

const connection = fal.realtime.connect("fal-ai/flux-2/klein", {
  onResult: (result) => {
    console.log(result);
  },
  onError: (error) => {
    console.error(error);
  },
});

connection.send({
  prompt: "Turn this into a watercolor painting",
  image_url: "data:image/jpeg;base64,..."
});
```

```python Python theme={null}
import fal_client

with fal_client.realtime("fal-ai/flux-2/klein") as connection:
    connection.send(
        {
            "prompt": "Turn this into a watercolor painting",
            "image_url": "data:image/jpeg;base64,...",
        }
    )
    result = connection.recv()
    print(result)
```

```python Python (async) theme={null}
import asyncio
import fal_client


async def realtime():
    async with fal_client.realtime_async("fal-ai/flux-2/klein") as connection:
        await connection.send(
            {
                "prompt": "Turn this into a watercolor painting",
                "image_url": "data:image/jpeg;base64,...",
            }
        )
        result = await connection.recv()
        print(result)


asyncio.run(realtime())
```

***

## Performance Tips

For the fastest results:

* Send images as base64 data URLs. Realtime endpoints do not accept CDN URLs.
* Use the input size that the model page recommends. For FLUX.2 \[klein] Realtime, send 704x704 JPEG images at 50% quality.
* Send only the latest input. When the client sends faster than the model can process, older inputs add delay.

***

## Keeping API Keys Secure

WebSocket connections from browsers cannot safely embed API keys. There are two approaches for client-side authentication: a proxy URL or a token provider.

### Proxy URL

The simplest approach. Point the client at a server-side proxy that adds your API key:

```javascript JavaScript theme={null}
import { fal } from "@fal-ai/client";

fal.config({
  proxyUrl: "/api/fal/proxy",
});

const connection = fal.realtime.connect("fal-ai/flux-2/klein", {
  connectionKey: "realtime-demo",
  throttleInterval: 128,
  onResult(result) {
    // handle result
  },
});
```

```swift Swift theme={null}
import FalClient

let fal = FalClient.withProxy("http://localhost:3333/api/fal/proxy")

let connection = try fal.realtime.connect(
    to: "fal-ai/flux-2/klein",
    connectionKey: "realtime-demo",
    throttleInterval: .milliseconds(128)
) { result in
    // handle result
}
```

> [card] [Proxy Setup](https://fal.ai/docs/documentation/model-apis/inference/proxy-setup.md)
>
> Learn how to set up a server-side proxy

### Token Provider

For more control, use a `tokenProvider` function that fetches short-lived JWT tokens from your backend. This is useful when you need per-user authentication or want to restrict which apps a token can access.

> [!WARNING]
>
> **Protect your token endpoint with authentication.** The endpoint that generates fal tokens should verify that the request comes from an authenticated user in your application. Without proper authentication, anyone could use your endpoint to generate tokens and consume your fal credits.

**Client-side example:**

```typescript theme={null}
import { fal, type TokenProvider } from "@fal-ai/client";

// app includes the full endpoint path, e.g. "fal-ai/flux-2/klein/realtime"
const myTokenProvider: TokenProvider = async (app) => {
  const response = await fetch(`/api/fal/token?app=${encodeURIComponent(app)}`);
  const { token } = await response.json();
  return token;
};

const connection = fal.realtime.connect("fal-ai/flux-2/klein", {
  tokenProvider: myTokenProvider,
  tokenExpirationSeconds: 120, // match the duration from your backend
  onResult: (result) => {
    console.log(result);
  },
});

connection.send({
  prompt: "Turn this into a watercolor painting",
  image_url: "data:image/jpeg;base64,...",
});
```

Pass `tokenExpirationSeconds` to enable automatic token refresh before expiry. Set it to the same value as the `duration` in your backend's token request. If omitted, auto-refresh is disabled and your `tokenProvider` is called once at connection time.

**Next.js API Route example (`app/api/fal/token/route.ts`):**

```typescript theme={null}
import { NextRequest, NextResponse } from "next/server";

export async function GET(request: NextRequest) {
  // IMPORTANT: Add your own authentication logic here
  // const session = await getServerSession();
  // if (!session) {
  //   return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  // }

  const { searchParams } = new URL(request.url);
  const app = searchParams.get("app");

  if (!app) {
    return NextResponse.json({ error: "Missing app parameter" }, { status: 400 });
  }

  const response = await fetch("https://rest.fal.ai/tokens/realtime", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Key ${process.env.FAL_KEY}`,
    },
    // app includes the full path (e.g. "fal-ai/flux-2/klein/realtime")
    body: JSON.stringify({
      allowed_apps: [app],
      duration: 120,
    }),
  });

  const data = await response.json();
  return NextResponse.json({ token: data.token });
}
```

> [!NOTE]
>
> The `tokenProvider` also works for streaming with `connectionMode: "client"`:
>
> ```typescript theme={null}
> const stream = await fal.stream("fal-ai/flux/dev", {
>   connectionMode: "client",
>   tokenProvider: myTokenProvider,
>   input: { prompt: "a cat" },
> });
> ```

***

## Differences from Queue-Based Inference

Real-time WebSocket connections bypass the queue and connect directly to a runner. Several request parameters that work with queue-based inference do not apply:

| Parameter | Behavior with Real-Time |
| - | - |
| `start_timeout` | No effect. There is no queue wait |
| `priority` | No effect. No queue ordering |
| `webhook_url` | Not supported. Results stream back over the WebSocket |
| Automatic retries | Not available. Failed messages return errors on the connection |
| `X-Fal-No-Retry` | No effect. No retry mechanism to disable |
| [`X-Fal-Tags`](https://fal.ai/docs/documentation/model-apis/request-tags) | No effect. fal does not capture tags on a WebSocket connection |

## Custom WebSocket Path

By default, the realtime client connects to the `/realtime` path on the app (e.g., `wss://fal.run/fal-ai/my-app/realtime`). If your app exposes a realtime endpoint at a different path, use the `path` option:

```typescript theme={null}
const connection = fal.realtime.connect("fal-ai/my-app", {
  path: "/my-custom-ws",
  onResult: (result) => console.log(result),
});
```

In Python, pass the `path` parameter to `realtime()`:

```python theme={null}
connection = fal_client.realtime(
    "fal-ai/my-app", path="/my-custom-ws", on_result=handle_result
)
```

***

## Realtime vs Streaming

Both realtime and [streaming](https://fal.ai/docs/documentation/model-apis/inference/streaming.md) give you faster feedback than polling, but they serve different use cases.

| Feature | Realtime (WebSocket) | Streaming (SSE) |
| - | - | - |
| **Direction** | Bidirectional (client and server) | One-way (server to client) |
| **Connection** | Persistent, reusable | New connection per request |
| **Latency** | Lower (connection reuse) | Higher (new connection each time) |
| **Best for** | Interactive apps, back-to-back requests | Progressive output, previews |
| **Protocol** | Binary msgpack (default, customizable) | JSON over SSE |

Use realtime when clients send multiple requests in quick succession over a persistent connection, like interactive image editing or camera-based inputs. Use streaming when you want to show progressive output from a single request, like image generation previews or LLM tokens.

## Protocol Details

The realtime client uses [msgpack](https://msgpack.org/) for binary serialization by default across all SDKs, which is more efficient than JSON for transmitting image data. In Python, `realtime()` and `realtime_async()` provide a `RealtimeConnection` with `send()` and `recv()` methods. In JavaScript, `fal.realtime.connect()` uses callback-based `onResult` and `onError` handlers.

In the JavaScript client, you can customize the message encoding by passing `encodeMessage` and `decodeMessage` options. For example, to use JSON instead of msgpack:

```typescript theme={null}
const connection = fal.realtime.connect("fal-ai/my-app", {
  encodeMessage: (input) => JSON.stringify(input),
  decodeMessage: (data) => JSON.parse(data),
  onResult: (result) => console.log(result),
});
```

## Video Tutorial

Build a Real-Time AI Image App with WebSockets, Next.js, and fal.ai:

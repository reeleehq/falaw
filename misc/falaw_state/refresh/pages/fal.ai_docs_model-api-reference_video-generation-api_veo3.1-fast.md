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

# Veo3.1 Fast API

> API reference for Veo3.1 Fast. Faster and more cost effective version of Google's Veo 3.1!

> [tab] Fast
>
> **Endpoint:** `POST https://fal.run/fal-ai/veo3.1/fast`
> **Endpoint ID:** `fal-ai/veo3.1/fast`
>
> > [card] [Try it in the Playground](https://fal.ai/models/fal-ai/veo3.1/fast/playground)
> >
> > Run this model interactively with your own prompts.
>
> ### Quick Start
>
> ```python title="Python" theme={null}
> import fal_client
>
> def on_queue_update(update):
>     if isinstance(update, fal_client.InProgress):
>         for log in update.logs:
>            print(log["message"])
>
> result = fal_client.subscribe(
>     "fal-ai/veo3.1/fast",
>     arguments={
>         "prompt": "Two person street interview in New York City.
> Sample Dialogue:
> Host: \"Did you hear the news?\"
> Person: \"Yes! Veo 3.1 is now available on fal. If you want to see it, go check their website.\""
>     },
>     with_logs=True,
>     on_queue_update=on_queue_update,
> )
> print(result)
> ```
>
> ```javascript title="JavaScript" theme={null}
> import { fal } from "@fal-ai/client";
>
> const result = await fal.subscribe("fal-ai/veo3.1/fast", {
>   input: {
>       prompt: "Two person street interview in New York City.
> Sample Dialogue:
> Host: \"Did you hear the news?\"
> Person: \"Yes! Veo 3.1 is now available on fal. If you want to see it, go check their website.\""
>     },
>   logs: true,
>   onQueueUpdate: (update) => {
>     if (update.status === "IN_PROGRESS") {
>       update.logs.map((log) => log.message).forEach(console.log);
>     }
>   },
> });
> console.log(result.data);
> console.log(result.requestId);
> ```
>
> ```bash title="cURL" theme={null}
> curl --request POST \
>   --url https://fal.run/fal-ai/veo3.1/fast \
>   --header "Authorization: Key $FAL_KEY" \
>   --header "Content-Type: application/json" \
>   --data '{
>   "prompt": "Two person street interview in New York City.\nSample Dialogue:\nHost: \"Did you hear the news?\"\nPerson: \"Yes! Veo 3.1 is now available on fal. If you want to see it, go check their website.\""
> }'
> ```
>
> ### Input Schema
>
> **prompt** `string` *required*
>
> The text prompt describing the video you want to generate
>
> **aspect\_ratio** `AspectRatioEnum` (default: 16:9)
>
> Aspect ratio of the generated video Default value: `"16:9"`
>
> Possible values: `16:9`, `9:16`
>
> **duration** `DurationEnum` (default: 8s)
>
> The duration of the generated video. Default value: `"8s"`
>
> Possible values: `4s`, `6s`, `8s`
>
> **negative\_prompt** `string`
>
> A negative prompt to guide the video generation.
>
> **resolution** `ResolutionEnum` (default: 720p)
>
> The resolution of the generated video. Default value: `"720p"`
>
> Possible values: `720p`, `1080p`, `4k`
>
> **generate\_audio** `boolean` (default: true)
>
> Whether to generate audio for the video. Default value: `true`
>
> **seed** `integer`
>
> The seed for the random number generator.
>
> **auto\_fix** `boolean` (default: true)
>
> Whether to automatically attempt to fix prompts that fail content policy or other validation checks by rewriting them. Default value: `true`
>
> **safety\_tolerance** `SafetyToleranceEnum` (default: 4)
>
> The safety tolerance level for content moderation. 1 is the most strict (blocks most content), 6 is the least strict. Default value: `"4"`
>
> Possible values: `1`, `2`, `3`, `4`, `5`, `6`
>
> ### Output Schema
>
> **video** `File` *required*
>
> The generated video.
>
> ### Input Example
>
> ```json theme={null}
> {
>   "prompt": "Two person street interview in New York City.\nSample Dialogue:\nHost: \"Did you hear the news?\"\nPerson: \"Yes! Veo 3.1 is now available on fal. If you want to see it, go check their website.\"",
>   "aspect_ratio": "16:9",
>   "duration": "8s",
>   "resolution": "720p",
>   "generate_audio": true,
>   "auto_fix": true,
>   "safety_tolerance": "4"
> }
> ```
>
> ### Output Example
>
> ```json theme={null}
> {
>   "video": {
>     "url": "https://v3b.fal.media/files/b/kangaroo/oUCiZjQwEy6bIQdPUSLDF_output.mp4"
>   }
> }
> ```

> [tab] Image To Video
>
> **Endpoint:** `POST https://fal.run/fal-ai/veo3.1/fast/image-to-video`
> **Endpoint ID:** `fal-ai/veo3.1/fast/image-to-video`
>
> > [card] [Try it in the Playground](https://fal.ai/models/fal-ai/veo3.1/fast/image-to-video/playground)
> >
> > Run this model interactively with your own prompts.
>
> ### Quick Start
>
> ```python title="Python" theme={null}
> import fal_client
>
> def on_queue_update(update):
>     if isinstance(update, fal_client.InProgress):
>         for log in update.logs:
>            print(log["message"])
>
> result = fal_client.subscribe(
>     "fal-ai/veo3.1/fast/image-to-video",
>     arguments={
>         "prompt": "A monkey and polar bear host a casual podcast about AI inference, bringing their unique perspectives from different environments (tropical vs. arctic) to discuss how AI systems make decisions and process information.
> Sample Dialogue:
> Monkey (Banana): \"Welcome back to Bananas & Ice! I am Banana\"
> Polar Bear (Ice): \"And I'm Ice!\"",
>         "image_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31_i2v_input.jpg"
>     },
>     with_logs=True,
>     on_queue_update=on_queue_update,
> )
> print(result)
> ```
>
> ```javascript title="JavaScript" theme={null}
> import { fal } from "@fal-ai/client";
>
> const result = await fal.subscribe("fal-ai/veo3.1/fast/image-to-video", {
>   input: {
>       prompt: "A monkey and polar bear host a casual podcast about AI inference, bringing their unique perspectives from different environments (tropical vs. arctic) to discuss how AI systems make decisions and process information.
> Sample Dialogue:
> Monkey (Banana): \"Welcome back to Bananas & Ice! I am Banana\"
> Polar Bear (Ice): \"And I'm Ice!\"",
>       image_url: "https://storage.googleapis.com/falserverless/example_inputs/veo31_i2v_input.jpg"
>     },
>   logs: true,
>   onQueueUpdate: (update) => {
>     if (update.status === "IN_PROGRESS") {
>       update.logs.map((log) => log.message).forEach(console.log);
>     }
>   },
> });
> console.log(result.data);
> console.log(result.requestId);
> ```
>
> ```bash title="cURL" theme={null}
> curl --request POST \
>   --url https://fal.run/fal-ai/veo3.1/fast/image-to-video \
>   --header "Authorization: Key $FAL_KEY" \
>   --header "Content-Type: application/json" \
>   --data '{
>   "prompt": "A monkey and polar bear host a casual podcast about AI inference, bringing their unique perspectives from different environments (tropical vs. arctic) to discuss how AI systems make decisions and process information.\nSample Dialogue:\nMonkey (Banana): \"Welcome back to Bananas & Ice! I am Banana\"\nPolar Bear (Ice): \"And I'\''m Ice!\"",
>   "image_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31_i2v_input.jpg"
> }'
> ```
>
> ### Input Schema
>
> **prompt** `string` *required*
>
> The text prompt describing the video you want to generate
>
> **aspect\_ratio** `AspectRatioEnum` (default: auto)
>
> The aspect ratio of the generated video. Only 16:9 and 9:16 are supported. Default value: `"auto"`
>
> Possible values: `auto`, `16:9`, `9:16`
>
> **duration** `DurationEnum` (default: 8s)
>
> The duration of the generated video. Default value: `"8s"`
>
> Possible values: `4s`, `6s`, `8s`
>
> **negative\_prompt** `string`
>
> A negative prompt to guide the video generation.
>
> **resolution** `ResolutionEnum` (default: 720p)
>
> The resolution of the generated video. Default value: `"720p"`
>
> Possible values: `720p`, `1080p`, `4k`
>
> **generate\_audio** `boolean` (default: true)
>
> Whether to generate audio for the video. Default value: `true`
>
> **seed** `integer`
>
> The seed for the random number generator.
>
> **auto\_fix** `boolean` (default: false)
>
> Whether to automatically attempt to fix prompts that fail content policy or other validation checks by rewriting them.
>
> **safety\_tolerance** `SafetyToleranceEnum` (default: 4)
>
> The safety tolerance level for content moderation. 1 is the most strict (blocks most content), 6 is the least strict. Default value: `"4"`
>
> Possible values: `1`, `2`, `3`, `4`, `5`, `6`
>
> **image\_url** `string` *required*
>
> URL of the input image to animate. Should be 720p or higher resolution in 16:9 or 9:16 aspect ratio. If the image is not in 16:9 or 9:16 aspect ratio, it will be cropped to fit.
>
> ### Output Schema
>
> **video** `File` *required*
>
> The generated video.
>
> ### Input Example
>
> ```json theme={null}
> {
>   "prompt": "A monkey and polar bear host a casual podcast about AI inference, bringing their unique perspectives from different environments (tropical vs. arctic) to discuss how AI systems make decisions and process information.\nSample Dialogue:\nMonkey (Banana): \"Welcome back to Bananas & Ice! I am Banana\"\nPolar Bear (Ice): \"And I'm Ice!\"",
>   "aspect_ratio": "auto",
>   "duration": "8s",
>   "resolution": "720p",
>   "generate_audio": true,
>   "auto_fix": false,
>   "safety_tolerance": "4",
>   "image_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31_i2v_input.jpg"
> }
> ```
>
> ### Output Example
>
> ```json theme={null}
> {
>   "video": {
>     "url": "https://storage.googleapis.com/falserverless/model_tests/gallery/veo3-1-i2v.mp4"
>   }
> }
> ```

> [tab] First Last Frame To Video
>
> **Endpoint:** `POST https://fal.run/fal-ai/veo3.1/fast/first-last-frame-to-video`
> **Endpoint ID:** `fal-ai/veo3.1/fast/first-last-frame-to-video`
>
> > [card] [Try it in the Playground](https://fal.ai/models/fal-ai/veo3.1/fast/first-last-frame-to-video/playground)
> >
> > Run this model interactively with your own prompts.
>
> ### Quick Start
>
> ```python title="Python" theme={null}
> import fal_client
>
> def on_queue_update(update):
>     if isinstance(update, fal_client.InProgress):
>         for log in update.logs:
>            print(log["message"])
>
> result = fal_client.subscribe(
>     "fal-ai/veo3.1/fast/first-last-frame-to-video",
>     arguments={
>         "prompt": "A woman looks into the camera, breathes in, then exclaims energetically, \"have you guys checked out Veo3.1 First-Last-Frame-to-Video on Fal? It's incredible!\"",
>         "first_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-1.jpeg",
>         "last_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-2.jpeg"
>     },
>     with_logs=True,
>     on_queue_update=on_queue_update,
> )
> print(result)
> ```
>
> ```javascript title="JavaScript" theme={null}
> import { fal } from "@fal-ai/client";
>
> const result = await fal.subscribe("fal-ai/veo3.1/fast/first-last-frame-to-video", {
>   input: {
>       prompt: "A woman looks into the camera, breathes in, then exclaims energetically, \"have you guys checked out Veo3.1 First-Last-Frame-to-Video on Fal? It's incredible!\"",
>       first_frame_url: "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-1.jpeg",
>       last_frame_url: "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-2.jpeg"
>     },
>   logs: true,
>   onQueueUpdate: (update) => {
>     if (update.status === "IN_PROGRESS") {
>       update.logs.map((log) => log.message).forEach(console.log);
>     }
>   },
> });
> console.log(result.data);
> console.log(result.requestId);
> ```
>
> ```bash title="cURL" theme={null}
> curl --request POST \
>   --url https://fal.run/fal-ai/veo3.1/fast/first-last-frame-to-video \
>   --header "Authorization: Key $FAL_KEY" \
>   --header "Content-Type: application/json" \
>   --data '{
>   "prompt": "A woman looks into the camera, breathes in, then exclaims energetically, \"have you guys checked out Veo3.1 First-Last-Frame-to-Video on Fal? It'\''s incredible!\"",
>   "first_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-1.jpeg",
>   "last_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-2.jpeg"
> }'
> ```
>
> ### Input Schema
>
> **prompt** `string` *required*
>
> The text prompt describing the video you want to generate
>
> **aspect\_ratio** `AspectRatioEnum` (default: auto)
>
> The aspect ratio of the generated video. Default value: `"auto"`
>
> Possible values: `auto`, `16:9`, `9:16`
>
> **duration** `DurationEnum` (default: 8s)
>
> The duration of the generated video. Default value: `"8s"`
>
> Possible values: `4s`, `6s`, `8s`
>
> **negative\_prompt** `string`
>
> A negative prompt to guide the video generation.
>
> **resolution** `ResolutionEnum` (default: 720p)
>
> The resolution of the generated video. Default value: `"720p"`
>
> Possible values: `720p`, `1080p`, `4k`
>
> **generate\_audio** `boolean` (default: true)
>
> Whether to generate audio for the video. Default value: `true`
>
> **seed** `integer`
>
> The seed for the random number generator.
>
> **auto\_fix** `boolean` (default: false)
>
> Whether to automatically attempt to fix prompts that fail content policy or other validation checks by rewriting them.
>
> **safety\_tolerance** `SafetyToleranceEnum` (default: 4)
>
> The safety tolerance level for content moderation. 1 is the most strict (blocks most content), 6 is the least strict. Default value: `"4"`
>
> Possible values: `1`, `2`, `3`, `4`, `5`, `6`
>
> **first\_frame\_url** `string` *required*
>
> URL of the first frame of the video
>
> **last\_frame\_url** `string` *required*
>
> URL of the last frame of the video
>
> ### Output Schema
>
> **video** `File` *required*
>
> The generated video.
>
> ### Input Example
>
> ```json theme={null}
> {
>   "prompt": "A woman looks into the camera, breathes in, then exclaims energetically, \"have you guys checked out Veo3.1 First-Last-Frame-to-Video on Fal? It's incredible!\"",
>   "aspect_ratio": "auto",
>   "duration": "8s",
>   "resolution": "720p",
>   "generate_audio": true,
>   "auto_fix": false,
>   "safety_tolerance": "4",
>   "first_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-1.jpeg",
>   "last_frame_url": "https://storage.googleapis.com/falserverless/example_inputs/veo31-flf2v-input-2.jpeg"
> }
> ```
>
> ### Output Example
>
> ```json theme={null}
> {
>   "video": {
>     "url": "https://storage.googleapis.com/falserverless/example_outputs/veo31-flf2v-output.mp4"
>   }
> }
> ```

> [tab] Extend Video
>
> **Endpoint:** `POST https://fal.run/fal-ai/veo3.1/fast/extend-video`
> **Endpoint ID:** `fal-ai/veo3.1/fast/extend-video`
>
> > [card] [Try it in the Playground](https://fal.ai/models/fal-ai/veo3.1/fast/extend-video/playground)
> >
> > Run this model interactively with your own prompts.
>
> ### Quick Start
>
> ```python title="Python" theme={null}
> import fal_client
>
> def on_queue_update(update):
>     if isinstance(update, fal_client.InProgress):
>         for log in update.logs:
>            print(log["message"])
>
> result = fal_client.subscribe(
>     "fal-ai/veo3.1/fast/extend-video",
>     arguments={
>         "prompt": "Continue the scene naturally, maintaining the same style and motion.",
>         "video_url": "https://v3b.fal.media/files/b/0a8670fe/pY8UGl4_C452wOm9XUBYO_9ae04df8771c4f3f979fa5cabeca6ada.mp4"
>     },
>     with_logs=True,
>     on_queue_update=on_queue_update,
> )
> print(result)
> ```
>
> ```javascript title="JavaScript" theme={null}
> import { fal } from "@fal-ai/client";
>
> const result = await fal.subscribe("fal-ai/veo3.1/fast/extend-video", {
>   input: {
>       prompt: "Continue the scene naturally, maintaining the same style and motion.",
>       video_url: "https://v3b.fal.media/files/b/0a8670fe/pY8UGl4_C452wOm9XUBYO_9ae04df8771c4f3f979fa5cabeca6ada.mp4"
>     },
>   logs: true,
>   onQueueUpdate: (update) => {
>     if (update.status === "IN_PROGRESS") {
>       update.logs.map((log) => log.message).forEach(console.log);
>     }
>   },
> });
> console.log(result.data);
> console.log(result.requestId);
> ```
>
> ```bash title="cURL" theme={null}
> curl --request POST \
>   --url https://fal.run/fal-ai/veo3.1/fast/extend-video \
>   --header "Authorization: Key $FAL_KEY" \
>   --header "Content-Type: application/json" \
>   --data '{
>   "prompt": "Continue the scene naturally, maintaining the same style and motion.",
>   "video_url": "https://v3b.fal.media/files/b/0a8670fe/pY8UGl4_C452wOm9XUBYO_9ae04df8771c4f3f979fa5cabeca6ada.mp4"
> }'
> ```
>
> ### Input Schema
>
> **prompt** `string` *required*
>
> The text prompt describing how the video should be extended
>
> **aspect\_ratio** `AspectRatioEnum` (default: auto)
>
> The aspect ratio of the generated video. Default value: `"auto"`
>
> Possible values: `auto`, `16:9`, `9:16`
>
> **duration** `string` (default: 7s)
>
> The duration of the generated video. Default value: `"7s"`
>
> **negative\_prompt** `string`
>
> A negative prompt to guide the video generation.
>
> **resolution** `string` (default: 720p)
>
> The resolution of the generated video. Default value: `"720p"`
>
> **generate\_audio** `boolean` (default: true)
>
> Whether to generate audio for the video. Default value: `true`
>
> **seed** `integer`
>
> The seed for the random number generator.
>
> **auto\_fix** `boolean` (default: false)
>
> Whether to automatically attempt to fix prompts that fail content policy or other validation checks by rewriting them.
>
> **safety\_tolerance** `SafetyToleranceEnum` (default: 4)
>
> The safety tolerance level for content moderation. 1 is the most strict (blocks most content), 6 is the least strict. Default value: `"4"`
>
> Possible values: `1`, `2`, `3`, `4`, `5`, `6`
>
> **video\_url** `string` *required*
>
> URL of the video to extend. The video should be 720p or 1080p resolution in 16:9 or 9:16 aspect ratio.
>
> ### Output Schema
>
> **video** `File` *required*
>
> The extended video.
>
> ### Input Example
>
> ```json theme={null}
> {
>   "prompt": "Continue the scene naturally, maintaining the same style and motion.",
>   "aspect_ratio": "auto",
>   "duration": "7s",
>   "resolution": "720p",
>   "generate_audio": true,
>   "auto_fix": false,
>   "safety_tolerance": "4",
>   "video_url": "https://v3b.fal.media/files/b/0a8670fe/pY8UGl4_C452wOm9XUBYO_9ae04df8771c4f3f979fa5cabeca6ada.mp4"
> }
> ```
>
> ### Output Example
>
> ```json theme={null}
> {
>   "video": {
>     "url": "https://v3b.fal.media/files/b/0a86711b/B_Z96VS4X9Dfd4M5ArB4H_c666e63f729f4a8fa1145c6727cef97d.mp4"
>   }
> }
> ```

## Related

* [Veo 3.1](https://fal.ai/docs/model-api-reference/video-generation-api/veo-3.1) — Video Generation
* [Veo 3.1 Fast](https://fal.ai/docs/model-api-reference/video-generation-api/veo-3.1-fast) — Video Generation
* [Veo3.1 Lite Image to Video](https://fal.ai/docs/model-api-reference/video-generation-api/veo3.1-lite-image-to-video) — Video Generation
* [Veo3.1 Lite FLF](https://fal.ai/docs/model-api-reference/video-generation-api/veo3.1-lite-flf) — Video Generation
* [Veo3.1 Lite Text to Video](https://fal.ai/docs/model-api-reference/video-generation-api/veo3.1-lite-text-to-video) — Video Generation

## Limitations

* `aspect_ratio` restricted to: `16:9`, `9:16`
* `duration` restricted to: `4s`, `6s`, `8s`
* `resolution` restricted to: `720p`, `1080p`, `4k`
* `safety_tolerance` restricted to: `1`, `2`, `3`, `4`, `5`, `6`
* `aspect_ratio` restricted to: `auto`, `16:9`, `9:16`

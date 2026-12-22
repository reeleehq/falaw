# falaw.base

Core types: ToolSpec and ModelRecord.

These dataclasses are the single source of truth from which every external
surface (Claude skill, MCP server, HTTP service, UI) is derived.

### Module Attributes

| [`TABLE_VERSION_CHARS`](#falaw.base.TABLE_VERSION_CHARS)   | Hex characters of the digest [`data_table_version()`](#falaw.base.data_table_version) returns.   |
|------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|

### Functions

| [`data_table_version`](#falaw.base.data_table_version)(path)   | Short content digest naming the version of a committed data table.   |
|-----------------------------------------------------------------------------|----------------------------------------------------------------------|

### Classes

| [`CostEstimate`](#falaw.base.CostEstimate)(\*, kind, amount[, currency, ...])   | Quantitative cost of one fal call against this model.   |
|----------------------------------------------------------------------------------------------------|---------------------------------------------------------|
| [`ModelRecord`](#falaw.base.ModelRecord)(\*, id, category[, description, ...]) | One entry in the fal model catalog.                     |
| [`ToolSpec`](#falaw.base.ToolSpec)(\*, name, description, func[, ...])      | Single source of truth for a tool exposed by falaw.     |

### *class* falaw.base.CostEstimate(`*`, kind, amount, currency='USD', notes='', source='approximate', round_up_to=None)

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Quantitative cost of one fal call against this model.

#### kind

How the price scales. `per_call` is the simplest:
constant per invocation regardless of size. `per_second`
applies to video / TTS where output length matters.
`per_image` covers batch image gen. `per_megapixel`
covers high-res image generation. `per_token` covers
LLM-style endpoints. `per_compute_second` is the runner’s
machine time, not output length: unknown before the call, and
priced afterwards from fal’s reported `inference_time`
([`falaw.cost.compute_time_cost_usd()`](falaw.cost.html.md#falaw.cost.compute_time_cost_usd)).

* **Type:**
  [`Literal`](https://docs.python.org/3/library/typing.html#typing.Literal)[`'per_call'`, `'per_image'`, `'per_second'`, `'per_token'`, `'per_megapixel'`, `'per_compute_second'`]

#### amount

USD (or `currency`) per unit defined by `kind`.

* **Type:**
  [`float`](https://docs.python.org/3/builtins/functions.html#float)

#### currency

ISO 4217 code. `"USD"` is the only supported value
today; the field exists so we can extend without a schema
migration.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### notes

Free-form caveats — “rounded up to next second”, etc.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### source

How the estimate was obtained — `"docs"`,
`"empirical"`, `"approximate"`. Lets us flag stale or
unverified entries in audits.

* **Type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

#### round_up_to

The billing step of a `per_megapixel` rate: each image’s
megapixels are rounded up to a multiple of it before pricing (`1`
for “rounding up to the nearest megapixel”). `None` prices the
fraction. Set it only where fal states the rule (falaw#191).

* **Type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`float`](https://docs.python.org/3/builtins/functions.html#float)]

### *class* falaw.base.ModelRecord(`*`, id, category, description='', aliases=(), quality_tier='', cost_hint='', cost_estimate=None, docs_url='', max_clip_seconds=None, single_character_recommended=False, supported_resolutions=(), default_negative_prompt='', default_pick=True, tokens_per_pixel_second=None, typical_wall_time_s=None, resolution_rate_factors=dict(), max_prompt_chars=None, size_param='image_size', accepts_negative_prompt=False, accepted_inputs=None, param_specs=dict())

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

One entry in the fal model catalog.

#### accepted_inputs *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[frozenset](https://docs.python.org/3/builtins/stdtypes.html#frozenset)[[str](https://docs.python.org/3/builtins/stdtypes.html#str)]]*

The model’s input property names, read from fal’s published OpenAPI
schema by [`falaw.request_shape.refresh_request_shapes()`](falaw.request_shape.html.md#falaw.request_shape.refresh_request_shapes) (falaw#159).
`None`: never fetched, which is not “accepts nothing”. The request-shape
flags above are derived from the same schema.

#### accepts_input(name)

Whether the model’s input schema has `name`; `None` when its
inputs were never fetched ([`accepted_inputs`](#falaw.base.ModelRecord.accepted_inputs)).

```pycon
>>> ModelRecord(id="m", category="image", accepted_inputs=["prompt"]).accepts_input("seed")
False
>>> ModelRecord(id="m", category="image").accepts_input("seed") is None
True
```

* **Return type:**
  [`Optional`](https://docs.python.org/3/library/typing.html#typing.Optional)[[`bool`](https://docs.python.org/3/builtins/functions.html#bool)]

#### accepts_negative_prompt *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether the model’s input schema has a `negative_prompt` (from fal’s
published OpenAPI schema). A planner sends a caller’s negative prompt only to
such a model and drops it otherwise, never folding it into `prompt`, where
“glasses” would REQUEST glasses (reeleehq/reelee#859). Derived from
[`accepted_inputs`](#falaw.base.ModelRecord.accepted_inputs) when that is known; `False` when unknown (see
[`accepts_input()`](#falaw.base.ModelRecord.accepts_input) to tell the two apart).

#### default_negative_prompt *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

Quality/realism negatives worth appending by default (e.g. to avoid the
plastic-skin look). Empty when none.

#### default_pick *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

Whether [`falaw.pick_model()`](falaw.html.md#falaw.pick_model) may choose this record when a caller names
only a category and tier. `False` for a record that is catalogued, priced
and usable by id or alias but must never become the default — so its
`quality_tier` can state its real quality, and a price refresh’s re-sort
cannot promote it (falaw#95).

#### max_clip_seconds *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

Practical max length of a single generated clip, in seconds (e.g. ~10
for Seedance). Drives the “this shot is too long, split it” warning.

#### max_prompt_chars *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[int](https://docs.python.org/3/builtins/functions.html#int)]*

Hard cap on `prompt` length, from the model’s OpenAPI schema. Calls
over it fail at fal with an HTTP 422 after queueing; falaw raises first.

#### param_specs *: [Mapping](https://docs.python.org/3/library/typing.html#typing.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Mapping](https://docs.python.org/3/library/typing.html#typing.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [Any](https://docs.python.org/3/library/typing.html#typing.Any)]]*

Discoverable per-model parameters that matter for choosing well, as
`{name: {"enum": [...], "default": ...}}` — e.g. Recraft’s `style`,
whose photoreal default silently overrides a woodcut prompt. See
[`falaw.model_params()`](falaw.html.md#falaw.model_params).

#### quality_tier *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

How good the output is *for this category*, not what it costs. A higher
tier is not a pricier one: `image_edit` at `high` (SeedEdit) is cheaper
than at `balanced` (FLUX Kontext dev), because the tiers rank editors by
quality. Re-ordering models by price would put a worse editor at `high`
just because it costs more. A host that shows a quality dial should show the
record’s `cost_estimate` beside it, never infer price from the tier
(falaw#157). If a ranking is wrong, swap the models between tiers.

#### resolution_rate_factors *: [Mapping](https://docs.python.org/3/library/typing.html#typing.Mapping)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), [float](https://docs.python.org/3/builtins/functions.html#float)]*

Per-resolution discounts off the recorded per-token rate, for a model
whose higher resolutions bill less per token (Seedance 2.0 at `"4k"`).
Each value is in (0, 1]: the fraction of the recorded rate fal bills, rounded
up so a quote stays a ceiling. The recorded rate is relative, so a price
refresh that moves it moves these quotes with it. A quote’s
`cost_basis.quantities["tokens"]` is then rate-equivalent tokens, not the
tokens fal counts. See [`falaw.cost.video_price_quantities()`](falaw.cost.html.md#falaw.cost.video_price_quantities).

#### single_character_recommended *: [bool](https://docs.python.org/3/builtins/functions.html#bool)*

True when the model handles a single character per shot far better than
multiple interacting ones — drives the “two characters, consider
shot/reverse-shot” warning.

#### size_param *: [str](https://docs.python.org/3/builtins/stdtypes.html#str)*

`"image_size"` (fal’s named
presets, the default) or `"aspect_ratio"` (+ `resolution`). The image
planners map a preset to its ratio for an `aspect_ratio` model.

* **Type:**
  Which argument carries the output size

#### supported_resolutions *: [tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[str](https://docs.python.org/3/builtins/stdtypes.html#str), ...]*

Resolutions the model offers, cheap→expensive (e.g. (“720p”, “1080p”)).

#### tokens_per_pixel_second *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[float](https://docs.python.org/3/builtins/functions.html#float)]*

tokens = width x height x seconds
x this (Seedance: 24/1024). With a `per_token` `cost_estimate` it lets
plan time quote an honest cost from a resolution and a duration
([`falaw.cost.video_price_quantities()`](falaw.cost.html.md#falaw.cost.video_price_quantities)). `None` for every other
model.

* **Type:**
  For a model billed per *video token*

#### typical_wall_time_s *: [Optional](https://docs.python.org/3/library/typing.html#typing.Optional)[[tuple](https://docs.python.org/3/builtins/stdtypes.html#tuple)[[float](https://docs.python.org/3/builtins/functions.html#float), [float](https://docs.python.org/3/builtins/functions.html#float)]]*

Measured wall-clock range `(low, high)` in seconds of one call, for a
model whose latency is worth telling the caller about (Seedance 2.0: minutes,
barely proportional to clip length). A video plan copies it to
`CallPlan.expected_wall_time_s`. `None` when not measured.

### falaw.base.TABLE_VERSION_CHARS *= 12*

Hex characters of the digest [`data_table_version()`](#falaw.base.data_table_version) returns.

### *class* falaw.base.ToolSpec(`*`, name, description, func, input_schema=dict(), output_schema=dict(), tags=(), examples=(), version='0.0.1')

Bases: [`object`](https://docs.python.org/3/builtins/functions.html#object)

Single source of truth for a tool exposed by falaw.

A ToolSpec is what the registry stores. Bridges read it to produce
Claude-skill instructions, MCP tool descriptors, HTTP endpoints, etc.

### falaw.base.data_table_version(path)

Short content digest naming the version of a committed data table.

The one definition for every table falaw ships (`models.json`,
`llm_rates.json`), so a [`falaw.CostBasis`](falaw.html.md#falaw.CostBasis) stamped by one is
comparable with a basis stamped by another.

Deliberately the *bytes*, not a declared `version` field: 0.0.46 moved
every premium LLM row’s price tenfold without touching one, and that drift
is exactly what a persisted quote must be able to detect. A digest cannot
forget to be bumped.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

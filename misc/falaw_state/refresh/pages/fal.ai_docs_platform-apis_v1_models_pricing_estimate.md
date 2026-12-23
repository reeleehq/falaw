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

# Estimate cost

> 
Estimates what requests would cost before you run them.

**Request-based estimates** (`items`): send each request's endpoint and
input, and get back what it would cost if it succeeds. Each endpoint's own
estimate reads the input to predict what the request uses (images, seconds,
characters, ...), and the endpoint's current price list prices it. Only
account pricing (below) matches what your account is billed, and even then an
estimate can differ slightly from the billed amount.
Amounts are decimal strings in USD. `cost_subtotal` is the list price
before any discount; `cost_total` is the price after the discount the
response's `pricing` gives, and `cost_discount` is the difference. An
estimate is advisory, not a price lock, and estimating is never billed.

**Public or account pricing:** by default `cost_total` uses public prices
(`pricing: "public"`): list price, or a promotion every account gets. Pass
`expand=account_pricing` to price it at your account's own prices and
discounts (`pricing: "account"`): custom prices, subscription and plan
discounts. Any key that can call this API can ask for its own account's
prices. `expand` applies only to `items`. When a discount can't be worked out, the
item's `cost_total` is null with a `discount_unavailable` warning, and
`cost_subtotal` still holds the list price.

- Up to 20 items per call, one request each
- Items are priced on their own: one that can't be priced reports why in its
  `error` and never fails the others
- `status` is `partial` when a quantity can't be predicted from the input
  (`quantity_unavailable` in `warnings`); `cost_subtotal` then sums only what can
- Endpoints without request-based pricing yet return `not_supported`

**Deprecated:** `estimate_type` with `historical_api_price` (calls ×
historical cost per call) or `unit_price` (units × one unit price). They keep
working for now; use `items` instead.

**Authentication:** Required. Users must provide a valid API key.

See [fal.ai pricing](https://fal.ai/pricing) for more details.
    

**Required permissions:** none. Any authenticated caller can use this API.



## OpenAPI

````yaml /api-reference/platform-apis/openapi/v1.json post /models/pricing/estimate
openapi: 3.1.0
info:
  title: Platform APIs
  version: v1
  description: fal REST API for programmatic access to platform resources.
servers:
  - url: https://api.fal.ai/v1
    description: Production server
security: []
paths:
  /models/pricing/estimate:
    post:
      tags:
        - Models
        - Pricing
      summary: Estimate cost
      description: >-

        Estimates what requests would cost before you run them.


        **Request-based estimates** (`items`): send each request's endpoint and

        input, and get back what it would cost if it succeeds. Each endpoint's
        own

        estimate reads the input to predict what the request uses (images,
        seconds,

        characters, ...), and the endpoint's current price list prices it. Only

        account pricing (below) matches what your account is billed, and even
        then an

        estimate can differ slightly from the billed amount.

        Amounts are decimal strings in USD. `cost_subtotal` is the list price

        before any discount; `cost_total` is the price after the discount the

        response's `pricing` gives, and `cost_discount` is the difference. An

        estimate is advisory, not a price lock, and estimating is never billed.


        **Public or account pricing:** by default `cost_total` uses public
        prices

        (`pricing: "public"`): list price, or a promotion every account gets.
        Pass

        `expand=account_pricing` to price it at your account's own prices and

        discounts (`pricing: "account"`): custom prices, subscription and plan

        discounts. Any key that can call this API can ask for its own account's

        prices. `expand` applies only to `items`. When a discount can't be
        worked out, the

        item's `cost_total` is null with a `discount_unavailable` warning, and

        `cost_subtotal` still holds the list price.


        - Up to 20 items per call, one request each

        - Items are priced on their own: one that can't be priced reports why in
        its
          `error` and never fails the others
        - `status` is `partial` when a quantity can't be predicted from the
        input
          (`quantity_unavailable` in `warnings`); `cost_subtotal` then sums only what can
        - Endpoints without request-based pricing yet return `not_supported`


        **Deprecated:** `estimate_type` with `historical_api_price` (calls ×

        historical cost per call) or `unit_price` (units × one unit price). They
        keep

        working for now; use `items` instead.


        **Authentication:** Required. Users must provide a valid API key.


        See [fal.ai pricing](https://fal.ai/pricing) for more details.
            

        **Required permissions:** none. Any authenticated caller can use this
        API.
      operationId: estimatePricing
      parameters:
        - schema:
            anyOf:
              - type: string
              - type: array
                items:
                  type: string
            description: >-
              account_pricing: price cost_total at your account's own prices and
              discounts (custom prices, subscription and plan discounts) instead
              of public prices.
            example: account_pricing
          required: false
          description: >-
            account_pricing: price cost_total at your account's own prices and
            discounts (custom prices, subscription and plan discounts) instead
            of public prices.
          name: expand
          style: form
          explode: true
          in: query
      requestBody:
        content:
          application/json:
            schema:
              anyOf:
                - type: object
                  properties:
                    items:
                      type: array
                      items:
                        type: object
                        properties:
                          endpoint_id:
                            type: string
                            minLength: 1
                            description: >-
                              The endpoint as you would call it, e.g.
                              'xai/tts/v1'. Aliases are priced under the name
                              called.
                          input:
                            type: object
                            additionalProperties: {}
                            description: >-
                              The request body you would send to the endpoint.
                              The endpoint's own estimate reads it to predict
                              what the request uses.
                        required:
                          - endpoint_id
                          - input
                        additionalProperties: false
                      minItems: 1
                      maxItems: 20
                      description: >-
                        The requests to price, 1 to 20. Each is priced on its
                        own: one that can't be priced never fails the others.
                  required:
                    - items
                  additionalProperties: false
                  description: >-
                    Request-based estimate: prices each request from its input,
                    as its endpoint would bill it.
                - type: object
                  properties:
                    estimate_type:
                      type: string
                      enum:
                        - historical_api_price
                      description: >-
                        Estimate type: historical API pricing based on past
                        usage patterns
                    endpoints:
                      type: object
                      additionalProperties:
                        type: object
                        properties:
                          call_quantity:
                            type: integer
                            minimum: 1
                            description: >-
                              Number of API calls to estimate (regardless of
                              units per call)
                        required:
                          - call_quantity
                      description: Map of endpoint IDs to call quantities
                  required:
                    - estimate_type
                    - endpoints
                  description: >-
                    Historical API price estimate: Calculates cost based on
                    historical pricing per API call. Useful for estimating costs
                    based on actual usage patterns.
                - type: object
                  properties:
                    estimate_type:
                      type: string
                      enum:
                        - unit_price
                      description: >-
                        Estimate type: unit price calculation based on billing
                        units
                    endpoints:
                      type: object
                      additionalProperties:
                        type: object
                        properties:
                          unit_quantity:
                            type: number
                            minimum: 0.000001
                            description: >-
                              Number of billing units expected (e.g., number of
                              images, videos, etc.)
                        required:
                          - unit_quantity
                      description: Map of endpoint IDs to unit quantities
                  required:
                    - estimate_type
                    - endpoints
                  description: >-
                    Unit price estimate: Calculates cost based on unit price ×
                    billing units. Useful for estimating costs when you know the
                    expected output quantity.
              example:
                items:
                  - endpoint_id: xai/tts/v1
                    input:
                      text: Hello from fal
            examples:
              items:
                value:
                  items:
                    - endpoint_id: xai/tts/v1
                      input:
                        text: Hello from fal
                summary: Request-based estimate
              historical:
                value:
                  estimate_type: historical_api_price
                  endpoints:
                    fal-ai/flux/dev:
                      call_quantity: 100
                    fal-ai/flux/schnell:
                      call_quantity: 50
                summary: Historical API price estimate (deprecated)
              unit_price:
                value:
                  estimate_type: unit_price
                  endpoints:
                    fal-ai/flux/dev:
                      unit_quantity: 50
                    fal-ai/flux-pro:
                      unit_quantity: 25
                summary: Unit price estimate (deprecated)
      responses:
        '200':
          description: Cost estimates calculated successfully
          content:
            application/json:
              schema:
                anyOf:
                  - type: object
                    properties:
                      currency:
                        type: string
                        minLength: 3
                        maxLength: 3
                        description: Three-letter currency code (ISO 4217), 'USD'.
                      estimated_at:
                        type: string
                        description: When the estimate was made (ISO 8601).
                      status:
                        type: string
                        enum:
                          - complete
                          - partial
                        description: complete only if every item is.
                      confidence:
                        type: string
                        enum:
                          - exact
                          - approximate
                          - unavailable
                        description: >-
                          exact: decided by the input. approximate: a successful
                          run may bill a different amount. unavailable: can't be
                          known before the run.
                      cost_subtotal:
                        type:
                          - string
                          - 'null'
                        description: >-
                          The items' sum; null when any item is unavailable, in
                          USD as a decimal string with 9 places, at list price
                          before any discount.
                      rated_amount:
                        type:
                          - string
                          - 'null'
                        description: >-
                          Deprecated: use cost_subtotal. Same value as
                          cost_subtotal.
                        deprecated: true
                      cost_discount:
                        type:
                          - string
                          - 'null'
                        description: >-
                          The items' discounts summed, in USD as a decimal
                          string with 9 places. Negative when the account's
                          prices are above list. Null when any item's is.
                      cost_total:
                        type:
                          - string
                          - 'null'
                        description: >-
                          The items' sum; null when any item's is, in USD as a
                          decimal string with 9 places, after the discount the
                          response's pricing gives. Null when the discount is
                          unknown.
                      pricing:
                        type: string
                        enum:
                          - public
                          - account
                        description: >-
                          Whose prices cost_total uses. public: what every
                          account is billed, list price or a promotion for
                          everyone. account: your account's own prices and
                          discounts, asked for with expand=account_pricing.
                      items:
                        type: array
                        items:
                          type: object
                          properties:
                            index:
                              type: integer
                              description: >-
                                The item's position in the request; endpoint IDs
                                can repeat.
                            endpoint_id:
                              type: string
                              description: The endpoint as sent.
                            count:
                              type: integer
                              description: Requests priced; always 1 for now.
                            basis:
                              type: string
                              description: 'What the item was priced from: ''input''.'
                            status:
                              type: string
                              enum:
                                - complete
                                - partial
                                - unavailable
                              description: >-
                                complete: fully priced. partial: something can't
                                be estimated, see warnings. unavailable: no
                                quote, see error.
                            warnings:
                              type: array
                              items:
                                type: object
                                properties:
                                  type:
                                    type: string
                                    description: >-
                                      Machine-readable warning type; new types
                                      can be added. quantity_unavailable: a
                                      quantity can't be predicted from the
                                      input, so cost_subtotal sums only what
                                      can. discount_unavailable: the price is
                                      known but the discount isn't, so
                                      cost_discount and cost_total are null.
                                  message:
                                    type: string
                                    description: What the warning means.
                                required:
                                  - type
                                  - message
                              description: What couldn't be estimated.
                            error:
                              type:
                                - object
                                - 'null'
                              properties:
                                type:
                                  type: string
                                  enum:
                                    - endpoint_not_found
                                    - invalid_input
                                    - not_supported
                                    - quantity_unavailable
                                    - estimate_unavailable
                                  description: >-
                                    Machine-readable reason. not_supported: the
                                    endpoint has no request estimates yet.
                                    estimate_unavailable: fal can't estimate the
                                    endpoint right now.
                                message:
                                  type: string
                                  description: Human-readable reason.
                                errors:
                                  type: array
                                  items:
                                    type: object
                                    properties:
                                      loc:
                                        type: array
                                        items:
                                          anyOf:
                                            - type: string
                                            - type: number
                                        description: Where in the input.
                                      msg:
                                        type: string
                                        description: What is wrong.
                                      type:
                                        type: string
                                        description: Machine-readable error type.
                                      ctx:
                                        type: object
                                        additionalProperties: {}
                                        description: Details of the constraint.
                                      input:
                                        description: The offending value.
                                    required:
                                      - loc
                                      - msg
                                      - type
                                  description: For invalid_input, why the input is invalid.
                              required:
                                - type
                                - message
                              description: >-
                                Why the item has no quote; null unless status is
                                unavailable.
                            cost_subtotal:
                              type:
                                - string
                                - 'null'
                              description: >-
                                The item's price (per_request.cost_subtotal ×
                                count), in USD as a decimal string with 9
                                places, at list price before any discount.
                            rated_amount:
                              type:
                                - string
                                - 'null'
                              description: >-
                                Deprecated: use cost_subtotal. Same value as
                                cost_subtotal.
                              deprecated: true
                            percent_discount:
                              type:
                                - string
                                - 'null'
                              description: >-
                                The discount off cost_subtotal at the response's
                                pricing, as a percentage decimal string ("20" is
                                20% off). Negative when the account's price is
                                above list. Null when the item is unavailable or
                                the discount is unknown.
                            cost_discount:
                              type:
                                - string
                                - 'null'
                              description: >-
                                cost_subtotal - cost_total, in USD as a decimal
                                string with 9 places. Negative when the
                                account's price is above list. Null when
                                cost_total is.
                            cost_total:
                              type:
                                - string
                                - 'null'
                              description: >-
                                The item's price, in USD as a decimal string
                                with 9 places, after the discount the response's
                                pricing gives. Null when the discount is
                                unknown.
                            per_request:
                              type:
                                - object
                                - 'null'
                              properties:
                                components:
                                  type: array
                                  items:
                                    type: object
                                    properties:
                                      component_key:
                                        type: integer
                                        description: >-
                                          Which of the formula's components this
                                          is.
                                      metric:
                                        type: string
                                        description: What is counted, e.g. 'characters'.
                                      billing_unit:
                                        type:
                                          - object
                                          - 'null'
                                        properties:
                                          kind:
                                            type: string
                                            description: >-
                                              'unit', or 'block' for a unit of
                                              several.
                                          name:
                                            type: string
                                            description: The unit's name, e.g. 'character'.
                                          size:
                                            type: string
                                            description: >-
                                              For a block unit, how many of the
                                              quantity's units it holds.
                                        required:
                                          - kind
                                          - name
                                        description: >-
                                          The unit the rate is per; null when
                                          unknown.
                                      quantity:
                                        type:
                                          - string
                                          - 'null'
                                        description: >-
                                          Decimal string; null when it can't be
                                          predicted.
                                      rate:
                                        type:
                                          - string
                                          - 'null'
                                        description: >-
                                          Decimal string; null when it can't be
                                          predicted.
                                      dimensions:
                                        type: array
                                        items:
                                          type: array
                                          items:
                                            type: string
                                        description: >-
                                          Name and value pairs that select the
                                          rate, e.g. ['resolution', '2K'].
                                      amount:
                                        type:
                                          - string
                                          - 'null'
                                        description: >-
                                          Decimal string; null when the quantity
                                          or rate is.
                                      confidence:
                                        type: string
                                        enum:
                                          - exact
                                          - approximate
                                          - unavailable
                                        description: >-
                                          exact: decided by the input.
                                          approximate: a successful run may bill a
                                          different amount. unavailable: can't be
                                          known before the run.
                                    required:
                                      - component_key
                                      - metric
                                      - billing_unit
                                      - quantity
                                      - rate
                                      - dimensions
                                      - amount
                                      - confidence
                                  description: >-
                                    What one request uses and what each part
                                    costs.
                                cost_subtotal:
                                  type: string
                                  description: >-
                                    One request's known amounts summed, in USD
                                    as a decimal string with 9 places, at list
                                    price before any discount.
                                rated_amount:
                                  type: string
                                  description: >-
                                    Deprecated: use cost_subtotal. Same value as
                                    cost_subtotal.
                                  deprecated: true
                                clamped:
                                  type:
                                    - string
                                    - 'null'
                                  description: >-
                                    'minimum' or 'maximum' when that bound set
                                    cost_subtotal; null when neither did.
                                confidence:
                                  type: string
                                  enum:
                                    - exact
                                    - approximate
                                    - unavailable
                                  description: >-
                                    exact: decided by the input. approximate: a
                                    successful run may bill a different amount.
                                    unavailable: can't be known before the run.
                                known_confidence:
                                  type: string
                                  enum:
                                    - exact
                                    - approximate
                                    - unavailable
                                  description: The confidence of the parts that are known.
                                minimum:
                                  type:
                                    - string
                                    - 'null'
                                  description: >-
                                    The price's lower bound, if the pricing has
                                    one.
                                maximum:
                                  type:
                                    - string
                                    - 'null'
                                  description: >-
                                    The price's upper bound, if the pricing has
                                    one.
                              required:
                                - components
                                - cost_subtotal
                                - clamped
                                - confidence
                                - known_confidence
                                - minimum
                                - maximum
                              description: >-
                                One request's price; null when status is
                                unavailable.
                            priced_as:
                              type:
                                - string
                                - 'null'
                              description: The endpoint whose pricing priced the item.
                          required:
                            - index
                            - endpoint_id
                            - count
                            - basis
                            - status
                            - warnings
                            - error
                            - cost_subtotal
                            - percent_discount
                            - cost_discount
                            - cost_total
                            - per_request
                            - priced_as
                        description: In request order.
                    required:
                      - estimated_at
                      - status
                      - confidence
                      - cost_subtotal
                      - cost_discount
                      - cost_total
                      - pricing
                      - items
                    description: >-
                      Request-based estimate: what each request would cost if it
                      succeeds, at list price (cost_subtotal) and after
                      discounts (cost_total). Advisory, not a price lock;
                      estimating is never billed.
                  - type: object
                    properties:
                      estimate_type:
                        type: string
                        enum:
                          - historical_api_price
                          - unit_price
                        description: The type of estimate that was performed
                      total_cost:
                        type: number
                        minimum: 0
                        description: Total estimated cost across all endpoints
                      currency:
                        type: string
                        minLength: 3
                        maxLength: 3
                        description: Three-letter currency code (ISO 4217, e.g., 'USD')
                    required:
                      - estimate_type
                      - total_cost
                      - currency
                    description: Cost estimation response with total cost
                    deprecated: true
              examples:
                items:
                  value:
                    currency: USD
                    estimated_at: '2026-11-25T17:14:40.118Z'
                    status: complete
                    confidence: exact
                    cost_subtotal: '0.000210000'
                    cost_discount: '0.000042000'
                    cost_total: '0.000168000'
                    pricing: account
                    items:
                      - index: 0
                        endpoint_id: xai/tts/v1
                        count: 1
                        basis: input
                        status: complete
                        warnings: []
                        error: null
                        cost_subtotal: '0.000210000'
                        percent_discount: '20'
                        cost_discount: '0.000042000'
                        cost_total: '0.000168000'
                        per_request:
                          components:
                            - component_key: 0
                              metric: characters
                              billing_unit:
                                kind: unit
                                name: character
                              quantity: '14'
                              rate: '0.000015'
                              dimensions: []
                              amount: '0.00021'
                              confidence: exact
                          cost_subtotal: '0.000210000'
                          clamped: null
                          confidence: exact
                          known_confidence: exact
                          minimum: null
                          maximum: null
                        priced_as: xai/tts/v1
                  summary: Request-based estimate result (expand=account_pricing)
                historical:
                  value:
                    estimate_type: historical_api_price
                    total_cost: 3.75
                    currency: USD
                  summary: Historical API price estimate result (deprecated)
                unit_price:
                  value:
                    estimate_type: unit_price
                    total_cost: 1.88
                    currency: USD
                  summary: Unit price estimate result (deprecated)
        '400':
          description: Invalid request parameters
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: object
                    properties:
                      type:
                        type: string
                        enum:
                          - authorization_error
                          - validation_error
                          - not_found
                          - rate_limited
                          - server_error
                          - not_implemented
                        description: The category of error that occurred
                      message:
                        type: string
                        description: Human-readable error message
                      docs_url:
                        type: string
                        format: uri
                        description: Link to relevant documentation
                      request_id:
                        type: string
                        description: Unique request identifier for debugging
                    required:
                      - type
                      - message
                    description: Error details
                required:
                  - error
                description: Standard error response format
              example:
                error:
                  type: validation_error
                  message: Invalid request parameters
        '401':
          description: Authentication required
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: object
                    properties:
                      type:
                        type: string
                        enum:
                          - authorization_error
                          - validation_error
                          - not_found
                          - rate_limited
                          - server_error
                          - not_implemented
                        description: The category of error that occurred
                      message:
                        type: string
                        description: Human-readable error message
                      docs_url:
                        type: string
                        format: uri
                        description: Link to relevant documentation
                      request_id:
                        type: string
                        description: Unique request identifier for debugging
                    required:
                      - type
                      - message
                    description: Error details
                required:
                  - error
                description: Standard error response format
              example:
                error:
                  type: authorization_error
                  message: Authentication required
        '403':
          description: Access denied
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: object
                    properties:
                      type:
                        type: string
                        enum:
                          - authorization_error
                          - validation_error
                          - not_found
                          - rate_limited
                          - server_error
                          - not_implemented
                        description: The category of error that occurred
                      message:
                        type: string
                        description: Human-readable error message
                      docs_url:
                        type: string
                        format: uri
                        description: Link to relevant documentation
                      request_id:
                        type: string
                        description: Unique request identifier for debugging
                    required:
                      - type
                      - message
                    description: Error details
                required:
                  - error
                description: Standard error response format
              example:
                error:
                  type: authorization_error
                  message: Access denied
        '404':
          description: Resource not found
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: object
                    properties:
                      type:
                        type: string
                        enum:
                          - authorization_error
                          - validation_error
                          - not_found
                          - rate_limited
                          - server_error
                          - not_implemented
                        description: The category of error that occurred
                      message:
                        type: string
                        description: Human-readable error message
                      docs_url:
                        type: string
                        format: uri
                        description: Link to relevant documentation
                      request_id:
                        type: string
                        description: Unique request identifier for debugging
                    required:
                      - type
                      - message
                    description: Error details
                required:
                  - error
                description: Standard error response format
              example:
                error:
                  type: not_found
                  message: Resource not found
        '429':
          description: Rate limit exceeded
          content:
            application/json:
              schema:
                type: object
                properties:
                  error:
                    type: object
                    properties:
                      type:
                        type: string
                        enum:
                          - authorization_error
                          - validation_error
                          - not_found
                          - rate_limited
                          - server_error
                          - not_implemented
                        description: The category of error that occurred
                      message:
                        type: string
                        description: Human-readable error message
                      docs_url:
                        type: string
                        format: uri
                        description: Link to relevant documentation
                      request_id:
                        type: string
                        description: Unique request identifier for debugging
                    required:
                      - type
                      - message
                    description: Error details
                required:
                  - error
                description: Standard error response format
              example:
                error:
                  type: rate_limited
                  message: Rate limit exceeded
      security:
        - apiKey: []
components:
  securitySchemes:
    apiKey:
      type: apiKey
      in: header
      name: Authorization
      description: >-
        Key on the `API` preset, or any key whose permissions include the ones
        this API lists. APIs with no required permission accept any key. Prefix
        it with "Key ", e.g. Authorization: Key YOUR_API_KEY

````
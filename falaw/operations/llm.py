"""LLM-driven tools: text completion, screenplay → Scene IR, IR editing.

These wrap fal-ai/any-llm so the agent (or the user) can invoke an LLM
inline as part of a falaw workflow --- e.g. parsing a treatment into a
structured Scene, or rewriting a Beat from a directorial note.

We intentionally keep these thin. The contract is: any-llm is the
universal LLM endpoint, you pick the model via `model`, and we return
plain Python (str or parsed dict).
"""

from __future__ import annotations

import json
import math
import re
import sys
from dataclasses import asdict, dataclass, fields, replace
from typing import Any, NamedTuple, Optional

from ..cache import cached_call_fal
from ..cost import estimate_call_cost
from ..llm_prices import llm_token_counts
from ..llm_rates import llm_cost_bases
from ..routing import ANY_LLM, routed_model
from ..registry import get_model, register_tool
from ..scene import Beat, Character, Environment, Scene, Shot, beat_id, shot_id

_DEFAULT_LLM = ANY_LLM
# Valid any-llm OpenRouter ids (as of mid-2026); see fal-ai/any-llm schema.
# Sonnet 4.5 is the strongest balanced default for structured-output tasks.
_DEFAULT_MODEL = "anthropic/claude-sonnet-4.5"


@register_tool(
    name="llm_complete",
    description=(
        "Run a single LLM completion via fal-ai/any-llm. Returns the raw "
        "text output. Use `system` for instruction prompts, `prompt` for "
        "the user message. Cached by content."
    ),
    tags=("llm", "completion"),
    input_schema={
        "type": "object",
        "required": ["prompt"],
        "properties": {
            "prompt": {"type": "string"},
            "system": {"type": "string"},
            "model": {
                "type": "string",
                "default": _DEFAULT_MODEL,
                "description": "OpenRouter model id, e.g. 'anthropic/claude-3-5-sonnet'.",
            },
            "temperature": {"type": "number", "default": 0.7},
            "extra": {"type": "object"},
        },
    },
    output_schema={"type": "string"},
    examples=(
        {
            "prompt": "summarize this scene in one line",
            "system": "you are a script consultant",
        },
    ),
)
def llm_complete(
    prompt: str,
    *,
    system: str = "",
    model: str = _DEFAULT_MODEL,
    temperature: float = 0.7,
    extra: Optional[dict] = None,
) -> str:
    """Single-shot LLM completion. Returns the assistant text.

    Delegates to :func:`llm_complete_with_receipt` (one argument-construction
    site, so the two spellings share one cache identity) and discards the
    receipt. A caller that accounts for spend wants the receipt variant.
    """
    text, _ = llm_complete_with_receipt(
        prompt, system=system, model=model, temperature=temperature, extra=extra
    )
    return text


@dataclass(frozen=True, slots=True)
class LlmReceipt:
    """What one eager LLM call cost — the record the eager path never kept.

    The falaw half of falaw#50's option B: the eager :func:`llm_complete`
    returned a bare string, so LLM spend was invisible to every accounting
    surface — not because estimates were ``None``, but because *nothing was
    recorded at all* (the field signature: real dollars spent beside
    ``plans: 0``). A caller that books receipts uses
    :func:`llm_complete_with_receipt` and gets this alongside the text.

    Field semantics, honest by construction:

    - ``chars_in`` / ``chars_out`` are **measured facts** (prompt+system in,
      response text out).
    - ``tokens_in`` / ``tokens_out`` are **best-effort** from the raw
      response's usage block (OpenAI ``prompt_tokens``/``completion_tokens``
      and Anthropic ``input_tokens``/``output_tokens`` shapes, normalized by
      :func:`falaw.llm_token_counts`, so an Anthropic ``tokens_in`` counts
      its cache reads and writes too). ``None`` means *unrecorded by the
      provider response* (absent or nonsense, e.g. negative), never zero.
    - ``estimated_cost_usd`` is ``0.0`` on a cache hit (nothing was billed),
      else fal's published per-request price **for the routed model**, read
      off the rate table (:func:`falaw.llm_ceiling_usd`) — an estimate, not
      an observed bill. When the response reports both token counts and the
      routed model has upstream token rates, it is the greater of that price
      and those tokens at the upstream rates (long-prompt tier included,
      falaw#130), the same max-over-bases a plan-time quote takes, so a long
      prompt is not recorded at the flat request price. fal publishes no
      per-token price for any-llm, so that figure is an upstream-rate
      estimate. fal's documented any-llm output schema (``output``,
      ``reasoning``, ``partial``, ``error``) carries no ``usage`` block, so
      an any-llm receipt stays at the request price unless a response
      reports usage, which is priced the moment one does. The rate rows carry
      no cache rates, so cache-read tokens are priced at the full input rate:
      for a cached prompt the figure is an upper estimate. It is the routed
      model and not the ``fal-ai/any-llm`` record because the record carries fal's *standard* tier, and a premium
      routed model bills ten times that: pricing every turn from the record
      under-reported premium spend tenfold in the ledger a consumer sums
      (falaw#55). A cost the response itself reports (``usage.cost``) is one
      more basis in that max, never an override (falaw#135): fal bills
      any-llm a flat per-request price, and a ``usage.cost`` passed through
      from OpenRouter is the *upstream* cost, which can be far below fal's
      bill, so a receipt never records less than its estimate. ``None`` only
      when nothing can price it at all.
    - ``cost_source`` says which of those cases produced the number, so a
      receipt consumer never has to guess: ``"cache_hit"``,
      ``"rate_table:per_call"``, ``"rate_table:upstream_tokens"`` (the
      reported tokens at upstream rates exceeded the request price: an
      upstream-rate estimate, not a fal-published price),
      ``"observed:usage_cost"`` (the response reported a ``usage.cost``
      strictly above the estimate, or nothing else could price the call),
      ``"registry:<kind>"`` (the fallback for a model the table does not
      price), or ``"unknown"``.
    - ``rates_table_version`` / ``rate_date`` say which rate table, and which
      day's row of it, a ``"rate_table:*"`` cost was read from
      (:attr:`falaw.llm_rates.LlmCostBases.table_version` and
      :attr:`~falaw.llm_rates.LlmCostBases.rate_date`), so a receipt can be
      audited or re-quoted later the way a plan's :class:`falaw.CostBasis`
      is. Both are set exactly when ``cost_source`` starts with
      ``"rate_table:"``, and ``""`` otherwise.
    """

    application: str
    model: str
    cache_hit: bool
    chars_in: int
    chars_out: int
    tokens_in: Optional[int] = None
    tokens_out: Optional[int] = None
    estimated_cost_usd: Optional[float] = None
    cost_source: str = "unknown"
    rates_table_version: str = ""
    rate_date: str = ""


_USAGE_SHAPES = (
    ("openai", "prompt_tokens", "completion_tokens"),
    ("anthropic", "input_tokens", "output_tokens"),
)
"""``(provider, input key, output key)`` per usage shape, in the order tried."""

_USAGE_COST_KEY = "cost"
"""Key of the USD a call cost in a usage block (OpenRouter's ``usage.cost``)."""

_OBSERVED_COST_SOURCE = "observed:usage_cost"
"""``cost_source`` of a receipt whose reported ``usage.cost`` bound its cost."""


def _usage_block(raw: Any) -> Optional[dict]:
    """The response's top-level ``usage`` dict, or ``None`` when it has none."""
    usage = raw.get("usage") if isinstance(raw, dict) else None
    return usage if isinstance(usage, dict) else None


def _extract_llm_usage(raw: Any) -> tuple[Optional[int], Optional[int]]:
    """Best-effort ``(tokens_in, tokens_out)`` from an LLM response's usage block.

    Recognises the two shapes that exist in the wild — OpenAI
    (``usage.prompt_tokens`` / ``usage.completion_tokens``) and Anthropic
    (``usage.input_tokens`` / ``usage.output_tokens``) — wherever the
    ``usage`` dict sits at the top level, and counts them with
    :func:`falaw.llm_token_counts`: Anthropic's ``input_tokens`` excludes
    cache reads and writes, which are prompt tokens all the same. Each side is
    read from the first shape that reports it, so a block mixing the two still
    yields both. A side whose key is absent or not a non-negative ``int`` is
    ``None``: unrecorded, never invented, and never above what OpenAI's
    ``prompt_tokens`` itself says (its cached part is a subset of it).
    """
    usage = _usage_block(raw)
    if usage is None:
        return None, None

    def _is_count(value: Any) -> bool:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0

    def _side(side: str) -> Optional[int]:
        for provider, in_key, out_key in _USAGE_SHAPES:
            reported = usage.get(in_key if side == "input" else out_key)
            if reported is None:
                continue
            if not _is_count(reported):
                return None
            counted = getattr(llm_token_counts(provider, usage), side)
            return min(counted, reported) if provider == "openai" else counted
        return None

    return _side("input"), _side("output")


def llm_complete_with_receipt(
    prompt: str,
    *,
    system: str = "",
    model: str = _DEFAULT_MODEL,
    temperature: float = 0.7,
    extra: Optional[dict] = None,
) -> tuple[str, LlmReceipt]:
    """Single-shot LLM completion that also reports what it cost.

    Same arguments, same wire call, same cache identity as
    :func:`llm_complete` — the receipt is a side channel, observed from the
    call this function was making anyway (the cache layer's ``cache_hit``
    event, the response's usage block, the registry's estimate). Library
    surface only — deliberately NOT a registered tool: the tool surface
    keeps the one string-returning ``llm_complete``.
    """
    arguments: dict = {
        "model": model,
        "prompt": prompt,
        "temperature": temperature,
    }
    if system:
        arguments["system_prompt"] = system
    arguments.update(extra or {})

    hit_seen: list[bool] = []

    def _watch(event) -> None:
        if getattr(event, "kind", "") == "cache_hit":
            hit_seen.append(True)

    raw = cached_call_fal(_DEFAULT_LLM, arguments, on_event=_watch)
    text = _extract_llm_text(raw)
    tokens_in, tokens_out = _extract_llm_usage(raw)

    cache_hit = bool(hit_seen)
    served_by = routed_model(_DEFAULT_LLM, arguments)  # arguments always name a model
    cost = _receipt_cost(
        _extract_usage_cost(raw),
        served_by=served_by,
        cache_hit=cache_hit,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
    )

    return text, LlmReceipt(
        application=_DEFAULT_LLM,
        model=served_by,
        cache_hit=cache_hit,
        chars_in=len(prompt) + len(system),
        chars_out=len(text),
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        **cost._asdict(),
    )


def _extract_usage_cost(raw: Any) -> Optional[float]:
    """The cost the response itself reports (``usage.cost``), or ``None``.

    OpenRouter puts the USD a call cost in ``usage.cost``; fal's documented
    any-llm output carries no ``usage`` block today, so this is ``None`` until
    a response reports one (falaw#135). A value that is not a finite,
    non-negative number (an int too large for a float included) is not a cost
    and reads as ``None``; ``-0.0`` reads as ``0.0``.
    """
    usage = _usage_block(raw)
    reported = usage.get(_USAGE_COST_KEY) if usage is not None else None
    if isinstance(reported, bool) or not isinstance(reported, (int, float)):
        return None
    try:
        usd = float(reported)
    except OverflowError:
        return None
    if not (math.isfinite(usd) and usd >= 0):
        return None
    return abs(usd)  # -0.0 passes ``>= 0``; record it as 0.0


class _ReceiptCost(NamedTuple):
    """The :class:`LlmReceipt` cost fields, in one value (field names match)."""

    estimated_cost_usd: Optional[float]
    cost_source: str
    rates_table_version: str = ""
    rate_date: str = ""


def _receipt_cost(
    observed_usd: Optional[float],
    *,
    served_by: str,
    cache_hit: bool,
    tokens_in: Optional[int],
    tokens_out: Optional[int],
) -> _ReceiptCost:
    """What a call cost, and on what basis: the whole precedence in one place.

    1. A cache hit billed nothing: ``0.0``, ``"cache_hit"``.
    2. Otherwise the estimate: the rate table's bound for the routed model
       (falling back to the registry for a model the table does not price).
    3. A reported ``observed_usd`` is one more basis in the max (falaw#135):
       it binds only when strictly above the estimate, or when there is no
       estimate. It never lowers one: fal bills any-llm a flat per-request
       price, and an OpenRouter ``usage.cost`` passed through is the
       *upstream* cost, which fal's own docs show far below that bill.

    Prices the **routed model** against the rate table (falaw#50, option A),
    not the ``fal-ai/any-llm`` record. The router's single ``per_call`` figure
    is fal's *standard* tier; a premium routed model — falaw's own default
    among them — bills ten times that, so the record under-reported every
    premium turn tenfold in the very ledger a consumer sums to answer "what
    have I spent?" (falaw#55).

    The registry stays as a named fallback for a model the table does not
    price. Unlike a plan-time quote, a receipt is a record of money already
    spent: dropping to ``None`` there deletes a known-approximate number rather
    than gating anything, and ``cost_source`` says which case produced it, so
    a consumer can tell a table-priced row from a router-priced one.

    With both token counts reported and token rates on the row, the table
    bound is the greater of the request price and those tokens at the
    upstream rates (falaw#130), computed once by
    :func:`falaw.llm_rates.llm_cost_bases`; ``"rate_table:upstream_tokens"``
    names the case where the tokens bind, an upstream-rate estimate since fal
    publishes no per-token price.
    """
    if cache_hit:
        return _ReceiptCost(0.0, "cache_hit")
    bases = llm_cost_bases(served_by, input_tokens=tokens_in, output_tokens=tokens_out)
    if bases is not None:
        usd, basis = bases.bound()
        estimate = _ReceiptCost(
            usd,
            f"rate_table:{basis}",
            rates_table_version=bases.table_version,
            rate_date=bases.rate_date,
        )
    else:
        record = get_model(_DEFAULT_LLM)
        ce = record.cost_estimate
        estimate = _ReceiptCost(
            estimate_call_cost(record, count=1),
            f"registry:{ce.kind}" if ce is not None else "unknown",
        )
    if observed_usd is not None and (
        estimate.estimated_cost_usd is None
        or observed_usd > estimate.estimated_cost_usd
    ):
        return _ReceiptCost(observed_usd, _OBSERVED_COST_SOURCE)
    return estimate


def _extract_llm_text(raw: Any) -> str:
    """Best-effort: pull a plain text response out of any-llm's reply shape."""
    if isinstance(raw, str):
        return raw
    if isinstance(raw, dict):
        for key in ("output", "text", "response", "completion", "content"):
            v = raw.get(key)
            if isinstance(v, str) and v.strip():
                return v
        # OpenAI-shaped: {"choices": [{"message": {"content": "..."}}]}
        choices = raw.get("choices")
        if isinstance(choices, list) and choices:
            msg = choices[0].get("message") if isinstance(choices[0], dict) else None
            if isinstance(msg, dict):
                content = msg.get("content")
                if isinstance(content, str):
                    return content
    return str(raw)


# --- screenplay → Scene IR -------------------------------------------------


_SCREENPLAY_SYSTEM_PROMPT = """\
You convert prose screenplays or treatments into structured Scene JSON.

Output schema (strict JSON, no commentary):
{
  "title": str,
  "style": str,                 # overall visual style; "" if unstated
  "characters": [{"name": str, "description": str}],
  "environments": [{"name": str, "description": str, "time_of_day": str}],
  "shots": [{"id": str, "description": str, "framing": str,
             "environment": str, "characters": [str], "camera": str}],
  "beats": [{"id": str, "speaker": str, "line": str, "action": str,
             "emotion": str, "shot_id": str}]
}

Rules:
- Every beat's `speaker` MUST match a character's `name` exactly (or be "" for narration/action).
- Every beat's `shot_id` MUST match a shot's `id`.
- Every shot's `environment` MUST match an environment's `name`.
- Use kebab-case-with-hash-style stable ids: e.g. "001-wide-diner-establishing".
- Prefer 3-8 shots and 8-30 beats per scene unless the input is much longer.
- `description` fields should be one to two sentences, concrete enough for an image model.
- Output ONLY the JSON object. No preamble. No code fences.
"""


@register_tool(
    name="parse_screenplay",
    description=(
        "Parse prose screenplay/treatment text into a structured Scene "
        "(via any-llm). Returns a falaw.Scene you can render directly. "
        "Use `model_hint` to pick a stronger LLM for nuanced material."
    ),
    tags=("llm", "scene", "preproduction"),
    input_schema={
        "type": "object",
        "required": ["text"],
        "properties": {
            "text": {"type": "string"},
            "title": {"type": "string"},
            "style": {"type": "string"},
            "model": {"type": "string", "default": _DEFAULT_MODEL},
        },
    },
    output_schema={"type": "object", "description": "falaw.Scene"},
    examples=(),
)
def parse_screenplay(
    text: str,
    *,
    title: str = "",
    style: str = "",
    model: str = _DEFAULT_MODEL,
) -> Scene:
    """Convert prose screenplay text into a Scene IR via an LLM call.

    ``title`` and ``style``, when given, are the scene's, whatever the LLM answers.
    """
    user_prompt_lines = []
    if title:
        user_prompt_lines.append(f"Working title: {title}")
    if style:
        user_prompt_lines.append(f"Visual style: {style}")
    user_prompt_lines.append("---")
    user_prompt_lines.append(text)
    user_prompt = "\n".join(user_prompt_lines)

    response = llm_complete(
        user_prompt,
        system=_SCREENPLAY_SYSTEM_PROMPT,
        model=model,
        temperature=0.2,
    )
    parsed = _parse_json_loose(response)
    scene = _scene_from_llm_dict(parsed, original=Scene(title="Untitled"))
    return replace(scene, title=title or scene.title, style=style or scene.style)


def _parse_json_loose(s: str) -> dict:
    """Pull a JSON object out of a possibly-noisy LLM response."""
    # Strip code fences if present.
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s.strip(), flags=re.MULTILINE)
    # Extract the largest balanced {...} substring.
    match = re.search(r"\{.*\}", s, flags=re.DOTALL)
    if not match:
        raise ValueError(
            f"parse_screenplay: no JSON object in LLM response: {s[:200]!r}"
        )
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"parse_screenplay: JSON decode failed at {exc.pos}: {exc.msg}\n"
            f"---response head---\n{s[:400]}"
        ) from exc


#: What an LLM may write in each entity. The rest of an entity (a character's reference
#: picture and voice, an environment's reference picture) is never taken from a reply: a
#: link copied by a model may come back changed, and the next render is paid for.
_LLM_FIELDS = {
    Character: ("description", "style_notes"),
    Environment: ("description", "time_of_day", "lighting"),
    Shot: ("description", "framing", "environment", "characters", "camera", "notes"),
    Beat: ("speaker", "line", "action", "emotion", "shot_id", "duration_s", "notes"),
    Scene: ("title", "style", "notes"),
}


def _with_llm_edits(entity, given: dict):
    """``entity`` with the fields of the reply ``given`` that an LLM may write."""
    return replace(entity, **_llm_edits(type(entity), given))


def _llm_edits(kind: type, given: dict) -> dict:
    """The fields of a ``kind`` that the reply ``given`` edits, with their values.

    A null is no edit, nor is a true or false, an empty value of the wrong type, or a
    duration that is not a number of seconds. A list of texts is one text.
    """
    edits = {}
    for name in _LLM_FIELDS[kind]:
        value = given.get(name)
        if value is None or isinstance(value, bool):
            continue
        if name == "duration_s":
            is_number = isinstance(value, (int, float))
            if not is_number or not 0 < value <= sys.float_info.max:
                continue
            value = float(value)
        elif name == "characters":
            if value in ("", {}):
                continue
            _check_list(value, of=(str, int), name=name)
            value = tuple(map(str, value))
        elif value in ([], {}):
            continue
        elif isinstance(value, list) and all(isinstance(x, str) for x in value):
            value = ", ".join(value)
        elif isinstance(value, (dict, list)):
            raise ValueError(f"The LLM's reply has no text in {name!r}: {value!r}")
        else:
            value = str(value)
        edits[name] = value
    return edits


def _check_list(value, *, of, name: str) -> None:
    if not isinstance(value, list) or not all(isinstance(x, of) for x in value):
        kind = "objects" if of is dict else "names"
        raise ValueError(
            f"The LLM's reply has no list of {kind} in {name!r}: {value!r}"
        )


def _text(value) -> str:
    return "" if value is None else str(value)


def _key_in(item: dict, key: str) -> str:
    """The id or name in ``item`` as text (a model may write 1 for "1"), or ""."""
    value = item.get(key)
    if value is None or value == "":
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError(f"The LLM's reply has no text in {key!r}: {value!r}")
    return str(value)


def _media_in(d: dict) -> tuple:
    """The reference picture and the voice in ``d``, without a voice's empty fields."""
    voice = d.get("voice")
    if isinstance(voice, dict):
        voice = {k: v for k, v in voice.items() if v}
    return d.get("reference_image_url") or None, voice or None


def _edited_entities(
    originals: tuple, given: list | None, *, name: str, key: str, new, used
) -> tuple[tuple, dict]:
    """The entities of a reply, and what became of the keys that are gone.

    Each one ``given`` is laid over the original with its ``key``, picture and voice (of
    those two, what the reply does not mention does not count, unless another item has
    them), else over the one with its picture and voice (a new name for it), else over the
    one with its ``key`` (the nth of that key over the nth). ``new(item, index)`` makes the
    others.
    An original left out is dropped, unless its key is in ``used``: what still refers to
    it needs it.

    The second value maps the key of each original that has another now to that one, and
    of each that is gone to None. Of namesakes, the first one counts.
    """
    if given is None or given in ("", {}):
        return originals, {}
    _check_list(given, of=dict, name=name)
    keys = [_key_in(item, key) for item in given]
    left_out = list(enumerate(originals))

    has_media = originals and hasattr(originals[0], "reference_image_url")
    its_media = [_media_in(asdict(o)) if has_media else () for o in originals]
    pictures = [media[0] for media in its_media if any(media)]

    def is_its_media(i, place):
        """Both must be the same, a missing one too: two characters may share a voice.
        A picture that only one has is enough when the reply gives no voice."""
        media, its = _media_in(given[i]), its_media[place]
        return any(its) and (
            media == its
            or (
                bool(its[0]) and media == (its[0], None) and pictures.count(its[0]) == 1
            )
        )

    def is_not_other_media(i, place):
        """What the item mentions is the same, and there is an original with this media
        for each other item that has it too."""
        its = its_media[place]
        mentioned = [k in given[i] for k in ("reference_image_url", "voice")]
        return all(
            mine == theirs
            for mine, theirs, said in zip(_media_in(given[i]), its, mentioned)
            if said
        ) and (
            not any(its)
            or sum(
                is_its_media(j, place)
                for j in range(len(given))
                if j != i and j not in found
            )
            < sum(its_media[p] == its for p, _ in left_out)
        )

    def is_its_key(i, place):
        return getattr(originals[place], key) == keys[i]

    found = {}  # the place in ``given``: (the place in ``originals``, the original)
    passes = [(is_its_key,)]
    if has_media:
        passes = [
            (is_its_key, is_its_media),
            (is_its_key, is_not_other_media),
            (is_its_media,),
            (is_its_key,),
        ]
    for checks in passes:
        for i in range(len(given)):
            if i in found or not keys[i]:
                continue
            for n, (place, original) in enumerate(left_out):
                if all(check(i, place) for check in checks):
                    found[i] = left_out.pop(n)
                    break
    if has_media:
        # Without picture and voice, only who is left over says who got another name.
        taken = {keys[i] for i in found}
        without_media = [o for o in left_out if not any(its_media[o[0]])]
        unknown = [
            i
            for i, item in enumerate(given)
            if i not in found and keys[i] and not any(_media_in(item))
        ]
        if len(without_media) == len(unknown) == 1:
            if getattr(without_media[0][1], key) in taken:
                left_out.remove(without_media[0])
                found[unknown[0]] = without_media[0]

    now = {}
    for i in sorted(found, key=lambda i: found[i][0]):
        now.setdefault(getattr(found[i][1], key), keys[i])
    edited = []  # (the place in ``originals`` or None, the entity)
    for i, item in enumerate(given):
        place, original = found.get(i, (None, None))
        if original is None:
            original = new(item, i)
        else:
            original = replace(original, **{key: keys[i]})
        edited.append((place, _with_llm_edits(original, item)))

    kept = {getattr(entity, key) for _, entity in edited}
    for place, original in left_out:
        its_key = getattr(original, key)
        if its_key in used and its_key not in kept:
            edited.insert(
                _place_among([p for p, _ in edited], place), (place, original)
            )
            if not any(
                p < place and getattr(o, key) == its_key for p, o in found.values()
            ):
                now[its_key] = its_key
        else:
            now.setdefault(its_key, None)
    return tuple(entity for _, entity in edited), now


def _names_now(now: dict, entities: tuple) -> dict:
    """``now`` for a name the reply gives: one that somebody has stays, it may be the new
    name of another."""
    names = {entity.name for entity in entities}
    return {old: new for old, new in now.items() if old not in names}


def _place_among(places: list, place: int) -> int:
    """Where ``place`` goes: after the nearest earlier one, else before the next one.

    >>> _place_among([None, 0, None, 2], 1)
    2
    >>> _place_among([None, 2], 1)
    1
    >>> _place_among([None], 1)
    1
    """
    earlier = [p for p in places if p is not None and p < place]
    if earlier:
        return places.index(max(earlier)) + 1
    later = [p for p in places if p is not None]
    return places.index(min(later)) if later else len(places)


def _scene_from_llm_dict(d: dict, *, original: Scene) -> Scene:
    """``original`` with the scene of an LLM reply laid over it.

    What the reply does not say (a whole list, an entity's field) stays as it was.
    """
    lists = {"characters", "environments", "shots", "beats"}
    if isinstance(d.get("scene"), dict) and not lists & set(d):
        d = d["scene"]
    if not {f.name for f in fields(Scene)} & set(d):
        raise ValueError(f"The LLM's reply is not a scene: {str(d)[:200]}")
    # A scene made from an earlier reply may have numbers for ids and names.
    beats, _ = _edited_entities(
        tuple(
            replace(
                b, id=_text(b.id), shot_id=_text(b.shot_id), speaker=_text(b.speaker)
            )
            for b in original.beats
        ),
        d.get("beats"),
        name="beats",
        key="id",
        new=lambda b, i: _with_id(Beat, b, _new_beat_id, i),
        used=(),
    )
    shots, _ = _edited_entities(
        tuple(
            replace(
                shot,
                id=_text(shot.id),
                environment=_text(shot.environment),
                characters=tuple(map(_text, shot.characters)),
            )
            for shot in original.shots
        ),
        d.get("shots"),
        name="shots",
        key="id",
        new=lambda s, i: _with_id(Shot, s, _new_shot_id, i),
        used={beat.shot_id for beat in beats},
    )
    characters, characters_now = _edited_entities(
        tuple(replace(c, name=_text(c.name)) for c in original.characters),
        d.get("characters"),
        name="characters",
        key="name",
        new=lambda c, _: Character(name=_name_in(c, "characters")),
        used={beat.speaker for beat in beats},
    )
    environments, environments_now = _edited_entities(
        tuple(replace(e, name=_text(e.name)) for e in original.environments),
        d.get("environments"),
        name="environments",
        key="name",
        new=lambda e, _: Environment(name=_name_in(e, "environments")),
        used={shot.environment for shot in shots},
    )
    # A name the reply does not give follows its owner; one it gives is taken as it is,
    # unless nobody has it any more.
    same_speaker = _silent_on("speaker", d.get("beats"), original.beats)
    same_cast = _silent_on("characters", d.get("shots"), original.shots)
    same_place = _silent_on("environment", d.get("shots"), original.shots)
    characters_given = _names_now(characters_now, characters)
    environments_given = _names_now(environments_now, environments)

    def check_not_taken(name: str, now: dict, where: str):
        """The reply says nothing here of ``name``, which may be somebody else's now."""
        if now.get(name, name) is None or (name not in now and name in now.values()):
            raise ValueError(
                f"The LLM's reply gives the name {name!r} to another, and does not say "
                f"who or what {where} has instead."
            )

    def edited_shot(shot: Shot) -> Shot:
        places = environments_now if shot.id in same_place else environments_given
        if shot.id in same_place:
            check_not_taken(shot.environment, places, f"shot {shot.id!r}")
        cast = characters_now if shot.id in same_cast else characters_given
        return replace(
            shot,
            environment=places.get(shot.environment) or shot.environment,
            characters=_renamed(shot.characters, cast),
        )

    def edited_beat(beat: Beat) -> Beat:
        cast = characters_now if beat.id in same_speaker else characters_given
        if beat.id in same_speaker:
            check_not_taken(beat.speaker, cast, f"beat {beat.id!r}")
        return replace(beat, speaker=cast.get(beat.speaker) or beat.speaker)

    return replace(
        _with_llm_edits(original, d),
        characters=characters,
        environments=environments,
        shots=tuple(map(edited_shot, shots)),
        beats=tuple(map(edited_beat, beats)),
    )


def _silent_on(field: str, items: list | None, originals: tuple) -> set:
    """The ids of the ``originals`` whose ``field`` the ``items`` of a reply do not edit."""
    if not originals:
        return set()
    kind = type(originals[0])
    given = {
        _key_in(item, "id") for item in items or () if field in _llm_edits(kind, item)
    }
    return {_text(original.id) for original in originals} - given


def _with_id(kind, item: dict, new_id, index: int):
    """A new shot or beat with its id in the reply ``item``, else one made of its fields."""
    entity = _with_llm_edits(kind(id=_key_in(item, "id")), item)
    return entity if entity.id else replace(entity, id=new_id(asdict(entity), index))


def _name_in(item: dict, name: str) -> str:
    its_name = _key_in(item, "name")
    if not its_name:
        raise ValueError(f"The LLM's reply has {name!r} without a name: {item!r}")
    return its_name


def _renamed(names: tuple, now: dict) -> tuple:
    """``names`` as they are ``now``: without those that are gone, and none twice."""
    return tuple(dict.fromkeys(n for n in (now.get(n, n) for n in names) if n))


def _new_shot_id(s: dict, idx: int) -> str:
    return shot_id(
        description=s.get("description") or "",
        framing=s.get("framing") or "",
        index=idx,
    )


def _new_beat_id(b: dict, idx: int) -> str:
    return beat_id(
        speaker=b.get("speaker") or "",
        line=b.get("line") or "",
        action=b.get("action") or "",
        index=idx,
    )


# --- IR editing via natural-language note ---------------------------------


_DIRECT_BEAT_SYSTEM = """\
You are a script editor. The user gives you one Beat (JSON) and a directorial note.
Return the EDITED Beat as strict JSON --- same id, same shape, modified fields.
Adjust `line`, `action`, `emotion`, `notes` as needed.
Output ONLY the JSON object.
"""


@register_tool(
    name="apply_note_to_beat",
    description=(
        "Apply a directorial note to a single Beat using an LLM. Returns "
        "an updated Beat (same id; modified content fields). Use this to "
        "implement 'he cracks on this line; she softens but hides it' "
        "without manually rewriting the structure."
    ),
    tags=("direction", "scene", "llm"),
    input_schema={
        "type": "object",
        "required": ["beat", "note"],
        "properties": {
            "beat": {"type": "object", "description": "falaw.Beat"},
            "note": {
                "type": "string",
                "description": "Plain-English directorial instruction.",
            },
            "model": {"type": "string", "default": _DEFAULT_MODEL},
        },
    },
    output_schema={"type": "object", "description": "falaw.Beat"},
    examples=(
        {
            "beat": {
                "id": "001-john-abcd",
                "speaker": "John",
                "line": "It's fine.",
                "emotion": "",
            },
            "note": "He cracks on this line --- voice goes up.",
        },
    ),
)
def apply_note_to_beat(
    beat: Beat,
    note: str,
    *,
    model: str = _DEFAULT_MODEL,
) -> Beat:
    """Use the LLM to apply a directorial note to a Beat."""
    payload = {
        "id": beat.id,
        "speaker": beat.speaker,
        "line": beat.line,
        "action": beat.action,
        "emotion": beat.emotion,
        "notes": beat.notes,
        "shot_id": beat.shot_id,
    }
    user_prompt = (
        f"BEAT (JSON):\n{json.dumps(payload, indent=2)}\n\n"
        f"NOTE: {note}\n\n"
        f"Return the edited beat as strict JSON."
    )
    response = llm_complete(
        user_prompt,
        system=_DIRECT_BEAT_SYSTEM,
        model=model,
        temperature=0.2,
    )
    parsed = _parse_json_loose(response)
    return Beat(
        id=parsed.get("id", beat.id),
        speaker=parsed.get("speaker", beat.speaker),
        line=parsed.get("line", beat.line),
        action=parsed.get("action", beat.action),
        emotion=parsed.get("emotion", beat.emotion),
        shot_id=parsed.get("shot_id", beat.shot_id),
        notes=parsed.get("notes", beat.notes),
        duration_s=beat.duration_s,
    )


@register_tool(
    name="apply_note_to_scene",
    description=(
        "Apply a directorial note to the whole Scene by asking the LLM "
        "for the whole edited Scene; characters keep their reference pictures and "
        "voices, and beats their durations. "
        "Returns a new Scene. Use for cross-cutting notes like 'tighten "
        "the pacing in the middle' or 'add a reaction shot after beat 5'."
    ),
    tags=("direction", "scene", "llm"),
    input_schema={
        "type": "object",
        "required": ["scene", "note"],
        "properties": {
            "scene": {"type": "object", "description": "falaw.Scene"},
            "note": {"type": "string"},
            "model": {"type": "string", "default": _DEFAULT_MODEL},
        },
    },
    output_schema={"type": "object", "description": "falaw.Scene"},
    examples=(),
)
def apply_note_to_scene(
    scene: Scene,
    note: str,
    *,
    model: str = _DEFAULT_MODEL,
) -> Scene:
    """Apply a cross-cutting note: the LLM proposes the edited scene, we lay it over ``scene``.

    Reference pictures and voices stay those of ``scene``, whatever the LLM answers: change
    them with ``Scene.with_character`` and ``Scene.with_environment``.
    """
    from ..scene import scene_to_dict

    user_prompt = (
        f"SCENE (JSON):\n{json.dumps(scene_to_dict(scene), indent=2, default=str)}\n\n"
        f"NOTE: {note}\n\n"
        "Return the whole edited Scene as strict JSON: a character, environment, shot or "
        "beat you leave out is removed. Keep the id of every shot and beat, edited ones "
        "too, and copy reference_image_url and voice as they are, also when you rename. "
        "Output ONLY the JSON object."
    )
    response = llm_complete(
        user_prompt,
        system="You are a script editor. Edit the Scene IR per the note.",
        model=model,
        temperature=0.2,
    )
    parsed = _parse_json_loose(response)
    return _scene_from_llm_dict(parsed, original=scene)

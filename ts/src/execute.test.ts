// execute() and the queue transport against fakes: no test ever hits the network.

import { describe, expect, it, vi } from 'vitest';

import { FalError } from './errors';
import { execute } from './execute';
import { makePlan, planGenerateImage, planImageToVideo } from './plan';
import { CONSTANTS } from './generated/constants';
import { type ProgressEvent, type QueueTransportOptions, type Transport, newLogLines, queueTransport } from './transport';

describe('execute', () => {
  it('runs calls in order, parses results, and chains "<from N>" by the upstream asset URL', async () => {
    const seen: string[] = [];
    const transport: Transport = async (call) => {
      seen.push(`${call.tool}:${JSON.stringify(call.arguments)}`);
      return call.output_kind === 'image'
        ? { raw: { images: [{ url: 'https://v3.fal.media/still.png', width: 1024, height: 768 }], seed: 1 }, requestId: 'r1' }
        : { raw: { video: { url: 'https://v3.fal.media/clip.mp4', duration: 6 } }, requestId: 'r2' };
    };
    const plan = makePlan([
      planGenerateImage({ prompt: 'a tiger eye' }),
      planImageToVideo({ imageUrl: '<from 0>', prompt: 'push in', durationS: 6 }),
    ]);
    const done = await execute(plan, { transport });
    expect(done).toHaveLength(2);
    expect(done[0]!.result.assets[0]!.url).toBe('https://v3.fal.media/still.png');
    expect(done[1]!.sent.arguments.image_url).toBe('https://v3.fal.media/still.png');
    expect(done[1]!.call.arguments.image_url).toBe('<from 0>'); // the plan itself is untouched
    expect(done[1]!.result.assets[0]!.kind).toBe('video');
    expect(done.map((d) => d.requestId)).toEqual(['r1', 'r2']);
    expect(seen[1]).toContain('still.png');
  });

  it('refuses a placeholder whose upstream has not run or produced nothing', async () => {
    const transport: Transport = async () => ({ raw: { images: [] } });
    await expect(execute([planImageToVideo({ imageUrl: '<from 0>' })], { transport })).rejects.toThrow(/has not run/);
    await expect(
      execute(makePlan([planGenerateImage({ prompt: 'x' }), planImageToVideo({ imageUrl: '<from 0>' })]), { transport }),
    ).rejects.toThrow(/no asset/);
  });
});

/** A URL without its query string: status polls carry `?logs=1`. */
const pathOf = (url: string) => url.split('?')[0];

/** A fetch that plays fal's queue protocol: submit → status (twice) → response. */
function fakeQueue() {
  const calls: { url: string; method: string; headers: Headers; body: string | null }[] = [];
  let polls = 0;
  const fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    const headers = new Headers(init?.headers);
    calls.push({ url, method: init?.method ?? 'GET', headers, body: (init?.body as string | undefined) ?? null });
    const target = headers.get('x-fal-target-url') ?? url;
    const json = (o: unknown) => new Response(JSON.stringify(o), { status: 200 });
    if (pathOf(target).endsWith('/status')) {
      polls += 1;
      return json(polls < 2 ? { status: 'IN_QUEUE', queue_position: 3 } : { status: 'COMPLETED' });
    }
    if (target.endsWith('/requests/abc')) return json({ images: [{ url: 'https://v3.fal.media/out.png' }] });
    return json({
      request_id: 'abc',
      status_url: 'https://queue.fal.run/fal-ai/flux/schnell/requests/abc/status',
      response_url: 'https://queue.fal.run/fal-ai/flux/schnell/requests/abc',
    });
  }) as typeof globalThis.fetch;
  return { fetch, calls };
}

/** A direct-mode fetch whose status polls replay `statuses` in order (the last one repeats). */
function scriptedQueue(statuses: Record<string, unknown>[]) {
  let polls = 0;
  return (async (input: RequestInfo | URL) => {
    const url = String(input);
    const json = (o: unknown) => new Response(JSON.stringify(o), { status: 200 });
    if (pathOf(url).endsWith('/status')) return json(statuses[Math.min(polls++, statuses.length - 1)]);
    if (url.endsWith('/requests/r')) return json({ images: [{ url: 'https://v3.fal.media/out.png' }] });
    return json({ request_id: 'r', status_url: 'https://queue.fal.run/x/requests/r/status', response_url: 'https://queue.fal.run/x/requests/r' });
  }) as typeof globalThis.fetch;
}

describe('queueTransport', () => {
  it('through a relay: every hop goes to the proxy with the fal URL in X-Fal-Target-Url and the key in X-Fal-Key', async () => {
    const q = fakeQueue();
    const events: string[] = [];
    const transport = queueTransport({ proxyUrl: '/api/fal/proxy', key: () => 'SECRET', fetch: q.fetch, pollIntervalMs: 1 });
    const [done] = await execute([planGenerateImage({ prompt: 'x', quality: 'fast' })], {
      transport,
      onEvent: (e) => events.push(e.kind),
    });
    expect(done!.result.assets[0]!.url).toBe('https://v3.fal.media/out.png');
    expect(done!.requestId).toBe('abc');
    expect(q.calls.every((c) => c.url === '/api/fal/proxy')).toBe(true);
    expect(q.calls[0]!.method).toBe('POST');
    expect(q.calls[0]!.headers.get('x-fal-target-url')).toBe('https://queue.fal.run/fal-ai/flux/schnell');
    expect(q.calls[0]!.headers.get('x-fal-key')).toBe('SECRET');
    expect(q.calls[0]!.headers.has('authorization')).toBe(false);
    expect(JSON.parse(q.calls[0]!.body!)).toMatchObject({ prompt: 'x' });
    expect(q.calls.slice(1).every((c) => c.method === 'GET')).toBe(true);
    // the relay forwards the query too: the status poll asks fal for the runner's logs
    expect(q.calls[1]!.headers.get('x-fal-target-url')).toMatch(/\/status\?logs=1$/);
    expect(events).toEqual(['queued', 'provider_queued', 'done']);
  });

  it('through a relay without a key: sends no key header and lets the relay decide', async () => {
    const q = fakeQueue();
    await execute([planGenerateImage({ prompt: 'x' })], {
      transport: queueTransport({ proxyUrl: '/api/fal/proxy', fetch: q.fetch, pollIntervalMs: 1 }),
    });
    expect(q.calls[0]!.headers.has('x-fal-key')).toBe(false);
  });

  it('direct: Authorization: Key …, and refuses to run keyless', async () => {
    const q = fakeQueue();
    await execute([planGenerateImage({ prompt: 'x' })], {
      transport: queueTransport({ key: 'SECRET', fetch: q.fetch, pollIntervalMs: 1 }),
    });
    expect(q.calls[0]!.url).toBe('https://queue.fal.run/fal-ai/flux/dev');
    expect(q.calls[0]!.headers.get('authorization')).toBe('Key SECRET');
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ fetch: q.fetch }) }),
    ).rejects.toThrow(FalError);
  });

  it('surfaces an upstream failure with its status, never the key', async () => {
    const fetch = (async () => new Response('{"detail":"nope"}', { status: 402 })) as typeof globalThis.fetch;
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ key: 'SECRET', fetch }) }),
    ).rejects.toThrow(/402/);
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ key: 'SECRET', fetch }) }),
    ).rejects.not.toThrow(/SECRET/);
  });
});

// The rule itself is pinned by the `log_lines` parity fixture (parity.test.ts), which
// Python computed. These cover only what that JSON cannot show.
describe('newLogLines: beyond the parity fixture', () => {
  it('records no key for a line without a string timestamp', () => {
    const seen = new Set<string>();
    newLogLines([{ message: 'list ts', timestamp: ['t'] }, { message: 'number ts', timestamp: 3 }, { message: 'none' }], seen);
    expect(seen.size).toBe(0);
  });

  it('a missing or non-array `logs` yields nothing', () => {
    for (const logs of [undefined, 42, 'line']) expect(newLogLines(logs, new Set())).toEqual([]);
  });
});

describe('review-driven edges', () => {
  it('a cache hit bills nothing, and a NaN or negative estimate is refused', async () => {
    const { billableCostUsd, makeCallPlan, totalCostUsd } = await import('./plan');
    const { callPlanSchema } = await import('./generated/call-plan');
    const hit = callPlanSchema.parse({ ...planGenerateImage({ prompt: 'x' }), cache_status: 'hit' });
    expect(billableCostUsd(hit)).toBe(0);
    expect(totalCostUsd(makePlan([hit]))).toBe(0);
    const base = { tool: 't', application: 'a/b', arguments: {}, outputKind: 'image' as const };
    expect(() => makeCallPlan({ ...base, estimatedCostUsd: Number.NaN })).toThrow(FalError);
    expect(() => makeCallPlan({ ...base, estimatedCostUsd: -1 })).toThrow(FalError);
    expect(makeCallPlan({ ...base, keyExtra: { impl_version: '3' } }).key_extra).toEqual({ impl_version: '3' });
  });

  it('a relay answering non-JSON or a 200 without queue fields is an error, not a result', async () => {
    const html = (async () => new Response('<!doctype html><title>app</title>', { status: 200 })) as typeof globalThis.fetch;
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ proxyUrl: '/wrong', fetch: html }) }),
    ).rejects.toThrow(/not JSON.*proxyUrl/);
    const quota = (async () => new Response('{"detail":"quota exceeded"}', { status: 200 })) as typeof globalThis.fetch;
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ proxyUrl: '/api/fal/proxy', fetch: quota }) }),
    ).rejects.toThrow(/did not accept.*quota exceeded/);
  });

  it('an abort is one FalError whether it lands in a fetch or between polls, and cancels the job', async () => {
    const calls: string[] = [];
    const controller = new AbortController();
    const fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const target = new Headers(init?.headers).get('x-fal-target-url') ?? String(input);
      calls.push(`${init?.method} ${target}`);
      if (target.endsWith('/cancel')) return new Response('{}', { status: 200 });
      if (pathOf(target).endsWith('/status')) {
        controller.abort(); // abort lands during the following sleep
        return new Response(JSON.stringify({ status: 'IN_QUEUE' }), { status: 200 });
      }
      return new Response(
        JSON.stringify({ request_id: 'r', status_url: 'https://queue.fal.run/x/requests/r/status', response_url: 'https://queue.fal.run/x/requests/r', cancel_url: 'https://queue.fal.run/x/requests/r/cancel' }),
        { status: 200 },
      );
    }) as typeof globalThis.fetch;
    const events: ProgressEvent[] = [];
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], {
        transport: queueTransport({ key: 'k', fetch, pollIntervalMs: 50 }),
        signal: controller.signal,
        onEvent: (e) => events.push(e),
      }),
    ).rejects.toThrow(/aborted/);
    expect(calls.some((c) => c === 'PUT https://queue.fal.run/x/requests/r/cancel')).toBe(true);
    expect(events.at(-1)).toMatchObject({ kind: 'error', requestId: 'r' });
  });

  it('a timeout is a FalError whose error event carries the requestId', async () => {
    const events: ProgressEvent[] = [];
    await expect(
      queueTransport({ key: 'k', fetch: scriptedQueue([{ status: 'IN_QUEUE', queue_position: 1 }]), pollIntervalMs: 5, timeoutMs: 0 })(
        planGenerateImage({ prompt: 'x' }),
        { onEvent: (e) => events.push(e) },
      ),
    ).rejects.toThrow(/timed out/);
    expect(events.at(-1)).toMatchObject({ kind: 'error', requestId: 'r' });
  });

  it('an onEvent that throws cannot fail a run: the result still arrives', async () => {
    const seen: string[] = [];
    const onEvent = (e: ProgressEvent) => {
      seen.push(e.kind);
      if (e.kind === 'done') throw new Error('UI hook bug');
    };
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    try {
      const { raw, requestId } = await queueTransport({ key: 'k', fetch: scriptedQueue([{ status: 'COMPLETED' }]), pollIntervalMs: 1 })(
        planGenerateImage({ prompt: 'x' }),
        { onEvent },
      );
      expect(raw).toEqual({ images: [{ url: 'https://v3.fal.media/out.png' }] });
      expect(requestId).toBe('r');
      expect(seen.at(-1)).toBe('done');
      expect(warn).toHaveBeenCalledTimes(1);
    } finally {
      warn.mockRestore();
    }
  });

  it('a relative status_url is resolved against the queue host, and logs=1 is never sent twice', async () => {
    const urls: string[] = [];
    const fetch = (async (input: RequestInfo | URL) => {
      const url = String(input);
      urls.push(url);
      const json = (o: unknown) => new Response(JSON.stringify(o), { status: 200 });
      if (pathOf(url).endsWith('/status')) return json({ status: 'COMPLETED' });
      if (url.endsWith('/requests/r')) return json({ images: [] });
      return json({ request_id: 'r', status_url: '/x/requests/r/status?logs=0', response_url: 'https://queue.fal.run/x/requests/r' });
    }) as typeof globalThis.fetch;
    await queueTransport({ key: 'k', fetch, pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {});
    expect(urls[1]).toBe('https://queue.fal.run/x/requests/r/status?logs=1');
  });

  it("speaks the Python event vocabulary: fal's line on a change only, then being made, then done with metrics", async () => {
    const statuses = [
      { status: 'IN_QUEUE', queue_position: 2 },
      { status: 'IN_QUEUE', queue_position: 2 },
      { status: 'IN_QUEUE', queue_position: 0 },
      { status: 'IN_PROGRESS' },
      { status: 'COMPLETED', metrics: { inference_time: 3.25 } },
    ];
    const events: ProgressEvent[] = [];
    await queueTransport({ key: 'k', fetch: scriptedQueue(statuses), pollIntervalMs: 1 })(
      planGenerateImage({ prompt: 'x' }),
      { onEvent: (e) => events.push(e) },
    );
    expect(events.map((e) => [e.kind, e.providerPhase, e.queuePosition])).toEqual([
      ['queued', undefined, undefined],
      ['provider_queued', 'in_queue', 2],
      ['provider_queued', 'in_queue', 0],
      ['progress', 'in_progress', undefined],
      ['done', undefined, undefined],
    ]);
    expect(events.at(-1)!.metrics).toEqual({ inference_time: 3.25 });
    for (const e of events) expect(CONSTANTS.event_kinds).toContain(e.kind);
  });

  it('a COMPLETED status without metrics gives a done event without them', async () => {
    const events: ProgressEvent[] = [];
    await queueTransport({ key: 'k', fetch: scriptedQueue([{ status: 'COMPLETED', metrics: {} }]), pollIntervalMs: 1 })(
      planGenerateImage({ prompt: 'x' }),
      { onEvent: (e) => events.push(e) },
    );
    expect(events.at(-1)!.kind).toBe('done');
    expect(events.at(-1)!.metrics).toBeUndefined();
  });

  it("a COMPLETED status carrying fal's error fails with it, without fetching a result", async () => {
    const events: ProgressEvent[] = [];
    const statuses = [{ status: 'COMPLETED', error: 'CUDA out of memory', error_type: 'runner_error' }];
    await expect(
      queueTransport({ key: 'k', fetch: scriptedQueue(statuses), pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {
        onEvent: (e) => events.push(e),
      }),
    ).rejects.toThrow(/runner_error: CUDA out of memory/);
    expect(events.at(-1)!.kind).toBe('error');
  });

  it("a failed run's error event carries the metrics fal reported for it", async () => {
    const events: ProgressEvent[] = [];
    const statuses = [{ status: 'COMPLETED', error: 'CUDA out of memory', metrics: { inference_time: 0.5 } }];
    await expect(
      queueTransport({ key: 'k', fetch: scriptedQueue(statuses), pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {
        onEvent: (e) => events.push(e),
      }),
    ).rejects.toThrow(FalError);
    expect(events.at(-1)).toMatchObject({ kind: 'error', metrics: { inference_time: 0.5 } });
  });

  it("a retried run (fal sends it back to IN_QUEUE) reports fal's line again", async () => {
    const statuses = [
      { status: 'IN_QUEUE', queue_position: 0 },
      { status: 'IN_PROGRESS' },
      { status: 'IN_QUEUE', queue_position: 0 },
      { status: 'COMPLETED' },
    ];
    const events: ProgressEvent[] = [];
    await queueTransport({ key: 'k', fetch: scriptedQueue(statuses), pollIntervalMs: 1 })(
      planGenerateImage({ prompt: 'x' }),
      { onEvent: (e) => events.push(e) },
    );
    expect(events.filter((e) => e.kind === 'provider_queued').map((e) => e.queuePosition)).toEqual([0, 0]);
  });

  it("asks fal for the runner's log lines and reports each once, as the Python side does", async () => {
    const urls: string[] = [];
    const line = (timestamp: string | undefined, message: unknown) => ({ timestamp, message });
    const statuses = [
      { status: 'IN_PROGRESS', logs: [line('t1', 'loading weights')] },
      { status: 'IN_PROGRESS', logs: [line('t1', 'loading weights'), line('t2', 'step 1/2')] },
      { status: 'IN_PROGRESS', logs: [line('t1', 'loading weights'), line('t2', 'step 1/2')] },
      {
        status: 'COMPLETED',
        logs: [line('t2', 'step 1/2'), line('t3', 'step 2/2'), line(undefined, 'no timestamp'), line('t4', 42), line('t5', '')],
      },
    ];
    const scripted = scriptedQueue(statuses);
    const fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
      urls.push(String(input));
      return scripted(input, init);
    }) as typeof globalThis.fetch;
    const events: ProgressEvent[] = [];
    await queueTransport({ key: 'k', fetch, pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {
      onEvent: (e) => events.push(e),
    });
    expect(urls.filter((u) => pathOf(u).endsWith('/status')).every((u) => u.endsWith('/status?logs=1'))).toBe(true);
    expect(events.map((e) => [e.kind, e.message])).toEqual([
      ['queued', undefined],
      ['log', 'loading weights'],
      ['log', 'step 1/2'],
      ['progress', undefined], // a poll with no new line still says the call is being made
      ['log', 'step 2/2'],
      ['log', 'no timestamp'],
      ['done', undefined],
    ]);
    for (const e of events.filter((x) => x.kind === 'log')) expect(e).toMatchObject({ requestId: 'r', providerPhase: 'in_progress' });
  });

  it('logs: false polls without logs=1 and emits no log events', async () => {
    const urls: string[] = [];
    const scripted = scriptedQueue([{ status: 'IN_PROGRESS', logs: [{ timestamp: 't', message: 'm' }] }, { status: 'COMPLETED' }]);
    const fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
      urls.push(String(input));
      return scripted(input, init);
    }) as typeof globalThis.fetch;
    const events: ProgressEvent[] = [];
    await queueTransport({ key: 'k', fetch, pollIntervalMs: 1, logs: false })(planGenerateImage({ prompt: 'x' }), {
      onEvent: (e) => events.push(e),
    });
    expect(urls.some((u) => u.includes('logs=1'))).toBe(false);
    // the transport still ignores lines fal sends unasked: logs: false is a promise to the caller
    expect(events.map((e) => e.kind)).toEqual(['queued', 'progress', 'done']);
  });

  it('every error event after submission carries the requestId', async () => {
    const events: ProgressEvent[] = [];
    const statuses = [{ status: 'COMPLETED', error: 'boom', error_type: 'runner_error' }];
    await expect(
      queueTransport({ key: 'k', fetch: scriptedQueue(statuses), pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {
        onEvent: (e) => events.push(e),
      }),
    ).rejects.toThrow(FalError);
    expect(events.at(-1)).toMatchObject({ kind: 'error', requestId: 'r' });
  });

  it('never reaches the network by default (the vitest guard)', async () => {
    await expect(
      execute([planGenerateImage({ prompt: 'x' })], { transport: queueTransport({ key: 'k' }) }),
    ).rejects.toThrow(/offline test/);
  });

  it('refuses a plan that names local files instead of sending a marker to fal', async () => {
    const call = { ...planImageToVideo({ imageUrl: 'x' }), local_files: [['image_url']] };
    await expect(execute([call], { transport: async () => ({ raw: {} }) as never })).rejects.toThrow(/local files/);
  });

  it('refuses an explicit size outside the model bounds while planning', () => {
    const bad = { extra: { image_size: { width: 100, height: 100 } }, modelId: 'seedream45' };
    expect(() => planGenerateImage({ prompt: 'x', ...bad })).toThrow(/total pixels/);
    expect(() => planGenerateImage({ prompt: 'x', modelId: 'seedream45' })).not.toThrow();
  });
});

describe('a job fal accepted is not lost to a failure in passing', () => {
  const JOB = 'https://queue.fal.run/x/requests/r';
  const json = (o: unknown, status = 200) => new Response(JSON.stringify(o), { status });
  const RESULT = { images: [{ url: 'https://v3.fal.media/out.png' }] };
  type Answer = () => Response | Promise<Response>;
  const lost = () => {
    throw new TypeError('Failed to fetch');
  };

  /** fal's queue with scripted answers: the n-th status (or result) request gets the n-th answer, the last one repeats. */
  function flaky(answers: { status?: Answer[]; result?: Answer[]; cancel?: Answer[] }) {
    const calls: string[] = [];
    const next = (list: Answer[], kind: string) => {
      const n = calls.filter((c) => c === kind).length;
      calls.push(kind);
      return list[Math.min(n, list.length - 1)]!();
    };
    const fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = pathOf(String(input));
      init?.signal?.throwIfAborted(); // as a real fetch: nothing is sent
      if (init?.method === 'PUT') return next(answers.cancel ?? [() => json({})], url === `${JOB}/cancel` ? 'cancel' : 'stray PUT');
      if (init?.method === 'POST') {
        return next([() => json({ request_id: 'r', status_url: `${JOB}/status`, response_url: JOB, cancel_url: `${JOB}/cancel` })], 'submit');
      }
      if (url.endsWith('/status')) return next(answers.status ?? [() => json({ status: 'COMPLETED' })], 'status');
      return next(answers.result ?? [() => json(RESULT)], 'result');
    }) as typeof globalThis.fetch;
    const run = (opts: Partial<QueueTransportOptions> = {}, signal?: AbortSignal) =>
      queueTransport({ key: 'k', fetch, pollIntervalMs: 1, ...opts })(planGenerateImage({ prompt: 'x' }), { signal });
    return { calls, run };
  }
  const caught = async (run: Promise<unknown>): Promise<FalError> => {
    const error = await run.then(
      () => null,
      (e: unknown) => e,
    );
    expect(error).toBeInstanceOf(FalError);
    return error as FalError;
  };

  /** Runs `job` on a fake clock and says when it settled, in ms. */
  async function clocked(job: () => Promise<unknown>): Promise<number> {
    vi.useFakeTimers();
    try {
      const started = Date.now();
      let settled = -1;
      void job().then(
        () => (settled = Date.now() - started),
        () => (settled = Date.now() - started),
      );
      await vi.advanceTimersByTimeAsync(3_600_000);
      return settled;
    } finally {
      vi.useRealTimers();
    }
  }

  it('waits longer each time, never past timeoutMs, and 10 s at most', async () => {
    const giveUpAfter = (opts: Partial<QueueTransportOptions>) =>
      clocked(() => flaky({ status: [lost] }).run({ pollIntervalMs: 1000, ...opts }));
    expect(await giveUpAfter({})).toBe(1000 + 2000 + 4000 + 8000);
    expect(await giveUpAfter({ maxRetries: 6 })).toBe(1000 + 2000 + 4000 + 8000 + 10_000 + 10_000);
    expect(await giveUpAfter({ timeoutMs: 5000 })).toBe(5000); // a last try at the end
    expect(await giveUpAfter({ maxRetries: Infinity, timeoutMs: 60_000 })).toBe(60_000);
    expect(await giveUpAfter({ pollIntervalMs: 20_000, maxRetries: 2 })).toBe(40_000);
  });

  it('stops at timeoutMs after any number of retries', async () => {
    let now = 0;
    const clock = vi.spyOn(Date, 'now').mockImplementation(() => now);
    const q = flaky({
      status: [
        () => {
          now += 1;
          return lost();
        },
      ],
    });
    try {
      await caught(q.run({ pollIntervalMs: 0, maxRetries: Infinity, timeoutMs: 1100 }));
    } finally {
      clock.mockRestore();
    }
    expect(q.calls.filter((c) => c === 'status')).toHaveLength(1100);
  });

  it('asks for a finished result past timeoutMs, until the caller aborts', async () => {
    const late = flaky({ result: [lost, lost, lost, () => json(RESULT)] });
    expect(await clocked(() => late.run({ pollIntervalMs: 1000, timeoutMs: 1000 }))).toBe(7000);
    expect(late.calls.filter((c) => c === 'result')).toHaveLength(4);
    const controller = new AbortController();
    const aborted = flaky({
      result: [
        () => {
          controller.abort();
          return lost();
        },
      ],
    });
    const error = await caught(aborted.run({ maxRetries: Infinity }, controller.signal));
    expect(error.message).toMatch(/aborted/);
    expect(aborted.calls).toEqual(['submit', 'status', 'result']);
  });

  it('waits for the cancel to be sent, 2 s at most, and sends a failed one again a few times', async () => {
    const hangs = flaky({ status: [() => json({}, 401)], cancel: [() => new Promise<Response>(() => {})] });
    expect(await clocked(() => hangs.run())).toBe(2000);
    expect(hangs.calls.at(-1)).toBe('cancel');
    const fails = flaky({ status: [() => json({}, 401)], cancel: [lost, lost, () => json({})] });
    expect(await clocked(() => fails.run({ pollIntervalMs: 60_000 }))).toBe(1500); // its own waits
    expect(fails.calls.filter((c) => c === 'cancel')).toHaveLength(3);
    const never = flaky({ status: [() => json({}, 401)], cancel: [lost] });
    expect(await clocked(() => never.run({ maxRetries: Infinity }))).toBeLessThanOrEqual(2000);
    expect(never.calls.filter((c) => c === 'cancel')).toHaveLength(5);
  });

  it('a cancel leaves no timer behind, and is sent once when nothing is to be tried again', async () => {
    vi.useFakeTimers();
    try {
      const q = flaky({ status: [() => json({}, 401)], cancel: [() => json({})] });
      await caught(q.run());
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
    for (const maxRetries of [0, NaN]) {
      const lostOnce = flaky({ status: [() => json({}, 401)], cancel: [lost] });
      await clocked(() => lostOnce.run({ maxRetries }));
      expect(lostOnce.calls.filter((c) => c === 'cancel')).toHaveLength(1);
    }
  });

  it('a timeout, and a status fal does not document, cancel the job', async () => {
    const slow = flaky({ status: [() => json({ status: 'IN_PROGRESS' })] });
    expect((await caught(slow.run({ timeoutMs: 0 }))).message).toMatch(/timed out/);
    expect(slow.calls.filter((c) => c === 'cancel')).toHaveLength(1);
    const odd = flaky({ status: [() => json({ status: 'error' })] });
    await caught(odd.run());
    expect(odd.calls).toEqual(['submit', 'status', 'cancel']);
  });

  it.each([408, 425, 500, 503])('reads again after HTTP %i', async (status) => {
    const q = flaky({ status: [() => json({}, status), () => json({ status: 'COMPLETED' })] });
    expect((await q.run()).raw).toEqual(RESULT);
  });

  it("a fetch that times out by itself is a failure in passing, not the caller's abort", async () => {
    const timedOut = () => {
      throw new DOMException('The operation was aborted.', 'AbortError');
    };
    const q = flaky({ status: [timedOut, () => json({ status: 'COMPLETED' })] });
    expect((await q.run()).raw).toEqual(RESULT);
  });

  it.each([
    ['a lost connection', lost],
    ['a 502', () => json({ detail: 'bad gateway' }, 502)],
    ['a 429', () => json({ detail: 'slow down' }, 429)],
    ['a garbled reply', () => new Response('<html>', { status: 200 })],
  ])('reads the status and the result again after %s', async (_, failure) => {
    const q = flaky({
      status: [failure, () => json({ status: 'IN_PROGRESS' }), failure, () => json({ status: 'COMPLETED' })],
      result: [failure, failure, () => json(RESULT)],
    });
    expect((await q.run()).raw).toEqual(RESULT);
    expect(q.calls).toEqual(['submit', 'status', 'status', 'status', 'status', 'result', 'result', 'result']);
  });

  it('gives up on the status after maxRetries, cancels the job and hands it back', async () => {
    const q = flaky({ status: [lost] });
    const error = await caught(q.run({ maxRetries: 2 }));
    expect(q.calls).toEqual(['submit', 'status', 'status', 'status', 'cancel']);
    expect(error.message).toMatch(/Failed to fetch/);
    expect(error.job).toEqual({
      application: expect.any(String),
      requestId: 'r',
      statusUrl: `${JOB}/status`,
      responseUrl: JOB,
      cancelUrl: `${JOB}/cancel`,
    });
  });

  it('gives up on the result of a finished job without cancelling it, and hands it back', async () => {
    const q = flaky({ result: [() => json({}, 503)] });
    const error = await caught(q.run({ maxRetries: 1 }));
    expect(q.calls).toEqual(['submit', 'status', 'result', 'result']);
    expect(error.status).toBe(503);
    expect(error.job?.responseUrl).toBe(JOB);
  });

  it.each([401, 404, 422])('does not repeat a request fal refuses with %i', async (status) => {
    const polls = flaky({ status: [() => json({ detail: 'no' }, status)] });
    expect((await caught(polls.run())).status).toBe(status);
    expect(polls.calls).toEqual(['submit', 'status', 'cancel']);
    const results = flaky({ result: [() => json({ detail: 'no' }, status)] });
    expect((await caught(results.run())).status).toBe(status);
    expect(results.calls).toEqual(['submit', 'status', 'result']);
  });

  it('a key that is gone while polling is not a failure in passing', async () => {
    let asked = 0;
    const q = flaky({});
    expect((await caught(q.run({ key: () => (asked++ ? null : 'k') }))).message).toMatch(/needs a key/);
    expect(q.calls).toEqual(['submit']);
    expect(asked).toBe(3); // the submission, one status, one cancel
  });

  it('never submits twice', async () => {
    const calls: string[] = [];
    const fetch = (async (_: unknown, init?: RequestInit) => {
      calls.push(String(init?.method));
      return lost();
    }) as unknown as typeof globalThis.fetch;
    const error = await caught(queueTransport({ key: 'k', fetch, pollIntervalMs: 1 })(planGenerateImage({ prompt: 'x' }), {}));
    expect(calls).toEqual(['POST']);
    expect(error.job).toBeUndefined();
  });

  it('an abort during the wait before a retry stops at once and cancels', async () => {
    const controller = new AbortController();
    const started = Date.now();
    const calls: string[] = [];
    const slow = queueTransport({
      key: 'k',
      pollIntervalMs: 60_000,
      fetch: (async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = pathOf(String(input));
        calls.push(`${init?.method} ${url}`);
        if (init?.method === 'POST') return json({ request_id: 'r', status_url: `${JOB}/status`, response_url: JOB, cancel_url: `${JOB}/cancel` });
        if (init?.method === 'PUT') return json({});
        setTimeout(() => controller.abort(), 5);
        return lost();
      }) as typeof globalThis.fetch,
    });
    expect((await caught(slow(planGenerateImage({ prompt: 'x' }), { signal: controller.signal }))).message).toMatch(/aborted/);
    expect(Date.now() - started).toBeLessThan(10_000);
    expect(calls).toEqual(['POST ' + calls[0]!.slice(5), `GET ${JOB}/status`, `PUT ${JOB}/cancel`]);
  });
});

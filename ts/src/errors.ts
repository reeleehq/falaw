/**
 * The error tree, mirroring the part of `falaw.errors` the browser side needs.
 * Key values never appear in a message.
 */

/** A job fal's queue accepted, and so may bill: what is needed to look it up again. */
export interface FalJob {
  readonly application: string;
  readonly requestId?: string;
  readonly statusUrl: string;
  readonly responseUrl: string;
  readonly cancelUrl?: string;
}

export class FalError extends Error {
  /** Set when the call failed after fal accepted it. If fal had finished the job, its result
   *  can still be fetched from `responseUrl` (with the key, or through the relay). If not,
   *  fal was asked to cancel it, and that request may still arrive some seconds later. */
  job?: FalJob;

  constructor(
    message: string,
    readonly status: number | null = null,
    options?: ErrorOptions,
  ) {
    super(status !== null ? `${message} (HTTP ${status})` : message, options);
    this.name = new.target.name;
  }
}

/** An argument cannot be canonicalised into falaw's hashed JSON form.
 *  Deliberately loud: a hashing function that guesses is one that collides. */
export class FalNonCanonicalArgument extends FalError {
  constructor(
    message: string,
    readonly path: string,
  ) {
    super(message);
  }
}

/** The prompt exceeds the model's hard length cap (`falaw.errors.FalPromptTooLong`):
 *  refused before any call is queued. `limit` and `length` are in characters. */
export class FalPromptTooLong extends FalError {
  constructor(
    message: string,
    readonly model: string,
    readonly limit: number,
    readonly length: number,
  ) {
    super(message);
  }
}

/** A model id (or alias) the catalogue does not know. */
export class UnknownModelError extends FalError {}

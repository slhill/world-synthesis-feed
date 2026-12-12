// PostHog log export for the site build. A dedicated logger: only lines written through
// buildLog() are sent to PostHog Logs; the build's own console output is not exported.
// Token: POSTHOG_KEY, then config.json posthogKey (same source as the page snippet).
// Never breaks the build: with no token, or on any error, every call is a no-op.
import { readFileSync } from 'node:fs';

const CONFIG = JSON.parse(readFileSync(new URL('../config.json', import.meta.url), 'utf8'));
const KEY = (process.env.POSTHOG_KEY || CONFIG.posthogKey || '').trim();
const HOST = CONFIG.posthogHost || 'https://eu.i.posthog.com';

const noop = { info() {}, warn() {}, error() {}, async shutdown() {} };

export async function buildLog() {
  if (!KEY) {
    if (process.env.NODE_ENV !== 'production') {
      console.warn(
        'POSTHOG_KEY variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once POSTHOG_KEY is configured',
      );
    }
    return noop;
  }
  try {
    const { PostHog } = await import('posthog-node');
    const client = new PostHog(KEY, {
      host: HOST,
      enableExceptionAutocapture: true,
      logs: { serviceName: 'world-synthesis-site-build' },
    });
    const emit = (level) => (message, attributes) => {
      try {
        client.logger[level](message, attributes);
      } catch {}
    };
    return {
      info: emit('info'),
      warn: emit('warn'),
      error: emit('error'),
      // Flush once, at the end of the build, with a bounded wait.
      async shutdown() {
        try {
          await client.shutdown(3000);
        } catch {}
      },
    };
  } catch {
    return noop;
  }
}

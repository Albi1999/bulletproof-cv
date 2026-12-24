import { vi } from "vitest";

type Reply = unknown | ((body: unknown) => unknown);

export const failure = (detail: string, status = 400) =>
  new Response(JSON.stringify({ detail }), { status });

/** Route `fetch` calls by "METHOD /path". Unknown routes fail the test. */
export function mockApi(routes: Record<string, Reply>) {
  const calls: { key: string; body: unknown }[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      const key = `${init?.method ?? "GET"} ${url.replace(/^\/api/, "")}`;
      const body = typeof init?.body === "string" ? JSON.parse(init.body) : init?.body;
      calls.push({ key, body });
      if (!(key in routes)) throw new Error(`Unexpected request: ${key}`);
      const route = routes[key];
      const reply = typeof route === "function" ? route(body) : route;
      return reply instanceof Response ? reply.clone() : new Response(JSON.stringify(reply));
    }),
  );
  return calls;
}

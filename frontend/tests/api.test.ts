import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";

function res(status: number, body: unknown) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
}

afterEach(() => vi.restoreAllMocks());

describe("api client", () => {
  it("sends the CSRF header and cookies", async () => {
    const f = vi.spyOn(globalThis, "fetch").mockResolvedValue(res(200, { ok: true }));
    await api("/mood", { method: "POST", body: { mood: 5 } });
    const [url, init] = f.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/mood");
    expect(init.credentials).toBe("include");
    expect((init.headers as Record<string, string>)["x-elevate-csrf"]).toBe("1");
  });
  it("refreshes once on 401 and retries", async () => {
    const f = vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(res(401, { detail: "expired" }))
      .mockResolvedValueOnce(res(200, {}))
      .mockResolvedValueOnce(res(200, { value: 1 }));
    await expect(api("/progress/overview")).resolves.toEqual({ value: 1 });
    expect((f.mock.calls[1] as [string])[0]).toBe("/api/auth/refresh");
  });
  it("throws ApiError with the server detail", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => res(402, { detail: "Upgrade required" }));
    await expect(api("/companion/conversations")).rejects.toMatchObject({ status: 402, message: "Upgrade required" });
    await expect(api("/companion/conversations")).rejects.toBeInstanceOf(ApiError);
  });
});

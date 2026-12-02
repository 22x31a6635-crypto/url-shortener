import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../api/client.js";

function mockFetch(status, body) {
  global.fetch = vi.fn().mockResolvedValue({ status, ok: status < 400, json: async () => body });
}
afterEach(() => vi.restoreAllMocks());

describe("api client", () => {
  it("sends cookies and returns JSON", async () => {
    mockFetch(200, { ok: 1 });
    expect(await api("/api/x")).toEqual({ ok: 1 });
    expect(fetch.mock.calls[0][1].credentials).toBe("include");
  });
  it("returns null for 204", async () => {
    mockFetch(204, null);
    expect(await api("/api/x", { method: "DELETE" })).toBeNull();
  });
  it("shows string errors from FastAPI", async () => {
    mockFetch(409, { detail: "This alias is already taken" });
    await expect(api("/api/links", { method: "POST", body: {} })).rejects.toThrow("This alias is already taken");
  });
  it("cleans validation error lists", async () => {
    mockFetch(422, { detail: [{ msg: "Value error, Only http:// and https:// URLs are allowed" }] });
    await expect(api("/api/links", { method: "POST", body: {} })).rejects.toThrow("Only http:// and https:// URLs are allowed");
  });
  it("handles rate limiting and network failure", async () => {
    mockFetch(429, { error: "x" });
    await expect(api("/api/x")).rejects.toThrow(/Too many requests/);
    global.fetch = vi.fn().mockRejectedValue(new TypeError("fail"));
    await expect(api("/api/x")).rejects.toBeInstanceOf(ApiError);
  });
});

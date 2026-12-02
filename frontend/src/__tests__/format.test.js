import { describe, expect, it } from "vitest";
import { isoToLocalInput, localInputToIso, shortHost } from "../lib/format.js";
import { safeNext } from "../pages/Login.jsx";

describe("format helpers", () => {
  it("extracts host", () => {
    expect(shortHost("https://example.com/a/b?c=1")).toBe("example.com");
    expect(shortHost("not a url")).toBe("not a url");
  });
  it("round-trips datetime-local values", () => {
    const iso = localInputToIso("2030-05-06T07:08");
    expect(iso.endsWith("Z")).toBe(true);
    expect(isoToLocalInput(iso)).toBe("2030-05-06T07:08");
    expect(localInputToIso("")).toBeNull();
    expect(isoToLocalInput(null)).toBe("");
  });
});

describe("safeNext (open redirect protection)", () => {
  it("allows in-app paths", () => expect(safeNext("/links")).toBe("/links"));
  it("blocks external or protocol-relative URLs", () => {
    expect(safeNext("https://evil.com")).toBe("/");
    expect(safeNext("//evil.com")).toBe("/");
    expect(safeNext(undefined)).toBe("/");
  });
});

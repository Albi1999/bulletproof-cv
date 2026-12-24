import { describe, expect, it } from "vitest";

import { lines, parseContact, slug } from "./text";

describe("text helpers", () => {
  it("splits lines and drops blanks", () => expect(lines(" a \n\n b")).toEqual(["a", "b"]));

  it("makes names the backend accepts", () => {
    expect(slug("Acme, Inc. / Backend!")).toBe("acme-inc-backend");
    expect(slug("***")).toBe("item");
    expect(slug(`${"a".repeat(59)} b`)).toBe("a".repeat(59));
  });

  it("links emails and sites, but not phone numbers or places", () => {
    expect(parseContact("a@b.co").url).toBe("mailto:a@b.co");
    expect(parseContact("https://x.dev/me")).toEqual({ label: "x.dev/me", url: "https://x.dev/me" });
    expect(parseContact("github.com/me").url).toBe("https://github.com/me");
    expect(parseContact("+31 6 1234").url).toBeNull();
    expect(parseContact("06.12.34.56").url).toBeNull();
    expect(parseContact("Utrecht").url).toBeNull();
  });
});

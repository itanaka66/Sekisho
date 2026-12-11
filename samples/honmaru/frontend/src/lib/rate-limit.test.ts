import { beforeEach, describe, expect, it } from "vitest";
import { checkSearchRateLimit, _resetStoreForTest } from "./rate-limit";

beforeEach(() => _resetStoreForTest());

describe("checkSearchRateLimit", () => {
  it("allows the first request", () => {
    expect(checkSearchRateLimit("1.2.3.4")).toBe(true);
  });

  it("allows exactly 20 requests", () => {
    for (let i = 0; i < 20; i++) {
      expect(checkSearchRateLimit("1.2.3.4")).toBe(true);
    }
  });

  it("blocks the 21st request from the same IP", () => {
    for (let i = 0; i < 20; i++) checkSearchRateLimit("1.2.3.4");
    expect(checkSearchRateLimit("1.2.3.4")).toBe(false);
  });

  it("does not affect a different IP", () => {
    for (let i = 0; i < 20; i++) checkSearchRateLimit("1.2.3.4");
    expect(checkSearchRateLimit("5.6.7.8")).toBe(true);
  });
});

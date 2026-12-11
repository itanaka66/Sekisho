import { describe, expect, it } from "vitest";
import { totalPages, formatDate, NotFoundError } from "./api";

describe("totalPages", () => {
  it("returns 0 when total is 0", () => {
    expect(totalPages(0, 10)).toBe(0);
  });

  it("returns 1 when total equals page size", () => {
    expect(totalPages(10, 10)).toBe(1);
  });

  it("rounds up partial pages", () => {
    expect(totalPages(11, 10)).toBe(2);
    expect(totalPages(1, 10)).toBe(1);
  });

  it("handles large totals", () => {
    expect(totalPages(100, 10)).toBe(10);
    expect(totalPages(101, 10)).toBe(11);
  });
});

describe("NotFoundError", () => {
  it("is an instance of Error", () => {
    const e = new NotFoundError("post");
    expect(e).toBeInstanceOf(Error);
    expect(e).toBeInstanceOf(NotFoundError);
    expect(e.name).toBe("NotFoundError");
    expect(e.message).toContain("post");
  });
});

describe("formatDate", () => {
  it("returns 未公開 for null", () => {
    expect(formatDate(null)).toBe("未公開");
  });

  it("formats ISO date string in ja-JP locale", () => {
    const result = formatDate("2024-01-15T00:00:00Z");
    expect(result).toMatch(/2024/);
    expect(result).toMatch(/1/);
    expect(result).toMatch(/15/);
  });
});

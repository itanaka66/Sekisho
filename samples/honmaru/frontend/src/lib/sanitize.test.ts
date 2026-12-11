import { describe, expect, it } from "vitest";
import { sanitizePostHtml } from "./sanitize";

describe("sanitizePostHtml", () => {
  it("preserves safe markup", () => {
    const input = "<p>Hello <strong>world</strong></p>";
    expect(sanitizePostHtml(input)).toBe("<p>Hello <strong>world</strong></p>");
  });

  it("strips script tags and their content", () => {
    const result = sanitizePostHtml('<script>alert("xss")</script><p>ok</p>');
    expect(result).not.toContain("<script");
    expect(result).not.toContain("alert");
    expect(result).toContain("<p>ok</p>");
  });

  it("strips style tags and their content", () => {
    const result = sanitizePostHtml("<style>body{color:red}</style><p>ok</p>");
    expect(result).not.toContain("<style");
    expect(result).toContain("<p>ok</p>");
  });

  it("strips on* event attributes from img", () => {
    const result = sanitizePostHtml(
      '<img src="https://example.com/img.jpg" onerror="alert(1)" alt="x">',
    );
    expect(result).not.toContain("onerror");
    expect(result).toContain('src="https://example.com/img.jpg"');
  });

  it("strips on* event attributes from anchors", () => {
    const result = sanitizePostHtml(
      '<a href="/page" onclick="steal()">click</a>',
    );
    expect(result).not.toContain("onclick");
    expect(result).toContain("click</a>");
  });

  it("strips javascript: URLs from href", () => {
    const result = sanitizePostHtml(
      '<a href="javascript:alert(1)">xss</a>',
    );
    expect(result).not.toContain("javascript:");
  });

  it("strips iframe tags", () => {
    const result = sanitizePostHtml(
      '<iframe src="https://evil.com"></iframe><p>ok</p>',
    );
    expect(result).not.toContain("<iframe");
    expect(result).toContain("<p>ok</p>");
  });

  it("preserves img src and alt", () => {
    const result = sanitizePostHtml(
      '<img src="https://example.com/img.jpg" alt="photo" width="800" height="600">',
    );
    expect(result).toContain('src="https://example.com/img.jpg"');
    expect(result).toContain('alt="photo"');
  });

  it("preserves safe anchor href", () => {
    const result = sanitizePostHtml('<a href="https://example.com">link</a>');
    expect(result).toContain('href="https://example.com"');
  });

  it("strips data: URLs from anchor href", () => {
    const result = sanitizePostHtml('<a href="data:text/html,<script>alert(1)</script>">x</a>');
    expect(result).not.toContain("data:");
  });
});

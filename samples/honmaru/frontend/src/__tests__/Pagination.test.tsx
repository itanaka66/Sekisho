import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, within } from "@testing-library/react";

afterEach(() => cleanup());
import { Pagination } from "@/components/Pagination";

vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    "aria-current": ariaCurrent,
    className,
  }: {
    href: string;
    children: React.ReactNode;
    "aria-current"?: "page" | "step" | "location" | "date" | "time" | boolean;
    className?: string;
  }) => (
    <a href={href} aria-current={ariaCurrent} className={className}>
      {children}
    </a>
  ),
}));

describe("Pagination", () => {
  it("renders nothing when totalPages is 1", () => {
    const { container } = render(
      <Pagination currentPage={1} totalPages={1} buildHref={(p) => `/?page=${p}`} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("renders nothing when totalPages is 0", () => {
    const { container } = render(
      <Pagination currentPage={1} totalPages={0} buildHref={(p) => `/?page=${p}`} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it("renders page links for multiple pages", () => {
    render(
      <Pagination currentPage={2} totalPages={3} buildHref={(p) => `/?page=${p}`} />,
    );
    expect(screen.getByText("1")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
  });

  it("marks current page with aria-current=page", () => {
    const { container } = render(
      <Pagination currentPage={2} totalPages={3} buildHref={(p) => `/?page=${p}`} />,
    );
    const currentLink = within(container).getByText("2").closest("a");
    expect(currentLink).toHaveAttribute("aria-current", "page");
  });

  it("builds correct hrefs", () => {
    const { container } = render(
      <Pagination currentPage={1} totalPages={2} buildHref={(p) => `/?page=${p}`} />,
    );
    expect(within(container).getByText("1").closest("a")).toHaveAttribute("href", "/?page=1");
    expect(within(container).getByText("2").closest("a")).toHaveAttribute("href", "/?page=2");
  });
});

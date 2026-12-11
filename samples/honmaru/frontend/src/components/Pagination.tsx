import Link from "next/link";

interface Props {
  currentPage: number;
  totalPages: number;
  buildHref: (page: number) => string;
}

export function Pagination({ currentPage, totalPages, buildHref }: Props) {
  if (totalPages <= 1) return null;
  return (
    <nav aria-label="ページネーション" className="flex gap-2 mt-8">
      {Array.from({ length: totalPages }, (_, i) => i + 1).map((p) => (
        <Link
          key={p}
          href={buildHref(p)}
          aria-current={p === currentPage ? "page" : undefined}
          className={`px-3 py-1 border rounded text-sm ${
            p === currentPage
              ? "bg-gray-900 text-white border-gray-900"
              : "hover:bg-gray-100"
          }`}
        >
          {p}
        </Link>
      ))}
    </nav>
  );
}

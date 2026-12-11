import { notFound } from "next/navigation";
import Link from "next/link";
import { fetchPostsByTerm, totalPages } from "@/lib/api";
import { PostCard } from "@/components/PostCard";
import { Pagination } from "@/components/Pagination";

export const revalidate = 60;

const VALID_TAXONOMIES = new Set(["category", "tag"]);
const TAXONOMY_LABELS: Record<string, string> = {
  category: "カテゴリ",
  tag: "タグ",
};

export default async function ArchivePage({
  params,
  searchParams,
}: {
  params: { slug: string; term: string };
  searchParams: { page?: string };
}) {
  if (!VALID_TAXONOMIES.has(params.slug)) notFound();

  const page = Math.max(1, Number(searchParams.page ?? 1));
  const data = await fetchPostsByTerm(params.slug, params.term, page);
  const pages = totalPages(data.total, data.page_size);
  const label = TAXONOMY_LABELS[params.slug] ?? params.slug;
  const termName = decodeURIComponent(params.term);

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <nav className="text-sm text-gray-500 mb-6">
        <Link href="/" className="hover:underline">
          トップ
        </Link>
        {" / "}
        <span>
          {label}: {termName}
        </span>
      </nav>
      <h1 className="text-2xl font-bold mb-8">
        {label}: {termName}
      </h1>
      {data.items.length === 0 ? (
        <p className="text-gray-500">この{label}の投稿はありません。</p>
      ) : (
        <ul className="space-y-6">
          {data.items.map((post) => (
            <PostCard key={post.id} post={post} />
          ))}
        </ul>
      )}
      <Pagination
        currentPage={page}
        totalPages={pages}
        buildHref={(p) => `/${params.slug}/${params.term}?page=${p}`}
      />
    </div>
  );
}

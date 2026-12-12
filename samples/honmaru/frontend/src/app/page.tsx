import { fetchPosts, totalPages } from "@/lib/api";
import { PostCard } from "@/components/PostCard";
import { Pagination } from "@/components/Pagination";

export const revalidate = 60;

export default async function Home({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const { page: pageStr } = await searchParams;
  const page = Math.max(1, Number(pageStr ?? 1));
  const data = await fetchPosts(page);
  const pages = totalPages(data.total, data.page_size);

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-3xl font-bold mb-8">投稿一覧</h1>
      {data.items.length === 0 ? (
        <p className="text-gray-500">投稿がありません。</p>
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
        buildHref={(p) => `/?page=${p}`}
      />
    </div>
  );
}

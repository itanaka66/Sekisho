import Link from "next/link";
import { searchPosts } from "@/lib/api";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: { q?: string };
}) {
  const q = (searchParams.q ?? "").trim();
  const results = q ? await searchPosts(q) : null;

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-6">検索</h1>

      <form method="get" action="/search" className="mb-8 flex gap-2">
        <input
          name="q"
          defaultValue={q}
          placeholder="キーワードを入力..."
          className="flex-1 border px-4 py-2 rounded focus:outline-none focus:ring-2 focus:ring-gray-400"
        />
        <button
          type="submit"
          className="px-4 py-2 bg-gray-900 text-white rounded hover:bg-gray-700 transition-colors"
        >
          検索
        </button>
      </form>

      {results && (
        <div>
          <p className="text-sm text-gray-500 mb-4">{results.total} 件</p>
          {results.items.length === 0 ? (
            <p className="text-gray-500">「{q}」に一致する投稿が見つかりません。</p>
          ) : (
            <ul className="space-y-6">
              {results.items.map((item) => (
                <li key={item.slug} className="border-b pb-6 last:border-0">
                  <Link
                    href={`/${item.slug}`}
                    className="text-xl font-semibold hover:underline"
                  >
                    {item.title}
                  </Link>
                  <p className="text-sm text-gray-600 mt-1 line-clamp-3">
                    {item.chunk_text}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

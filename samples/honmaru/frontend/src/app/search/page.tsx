import Link from "next/link";
import { headers } from "next/headers";
import { searchPosts } from "@/lib/api";
import { checkSearchRateLimit } from "@/lib/rate-limit";

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const { q: qRaw } = await searchParams;
  const q = (qRaw ?? "").trim();

  // Rate-limit by client IP (X-Forwarded-For set by ingress/proxy).
  // Single-instance guard only; M5 adds ingress-nginx limit-rpm for multi-pod.
  const headersList = await headers();
  const rawIp =
    headersList.get("x-forwarded-for") ??
    headersList.get("x-real-ip") ??
    "127.0.0.1";
  const ip = rawIp.split(",")[0].trim();

  if (q && !checkSearchRateLimit(ip)) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold mb-6">検索</h1>
        <p className="text-amber-700 bg-amber-50 border border-amber-200 rounded px-4 py-3">
          リクエスト数が多すぎます。しばらく経ってから再試行してください。
        </p>
      </div>
    );
  }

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

import { notFound } from "next/navigation";
import Link from "next/link";
import { fetchPost, fetchRecommendations, formatDate } from "@/lib/api";

export const revalidate = 60;

export default async function PostPage({
  params,
}: {
  params: { slug: string };
}) {
  let post;
  try {
    post = await fetchPost(params.slug);
  } catch {
    notFound();
  }

  let recommendations = null;
  try {
    recommendations = await fetchRecommendations(params.slug);
  } catch {
    // recommendations are optional; silently skip on error
  }

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <article>
        <header className="mb-8">
          <h1 className="text-3xl font-bold mb-2">{post.title}</h1>
          <p className="text-sm text-gray-500">
            {formatDate(post.published_at)}
            {post.author && ` · ${post.author.display_name}`}
          </p>
        </header>
        <div
          className="prose max-w-none"
          dangerouslySetInnerHTML={{ __html: post.body_html }}
        />
      </article>

      {recommendations && recommendations.items.length > 0 && (
        <aside className="mt-12 pt-8 border-t">
          <h2 className="text-xl font-semibold mb-4">関連記事</h2>
          <ul className="space-y-2">
            {recommendations.items.map((r) => (
              <li key={r.slug}>
                <Link href={`/${r.slug}`} className="hover:underline">
                  {r.title}
                </Link>
              </li>
            ))}
          </ul>
        </aside>
      )}

      <div className="mt-8">
        <Link href="/" className="text-sm text-gray-500 hover:underline">
          ← 一覧に戻る
        </Link>
      </div>
    </div>
  );
}

import { notFound } from "next/navigation";
import Link from "next/link";

const VALID_TAXONOMIES = new Set(["category", "tag"]);
const TAXONOMY_LABELS: Record<string, string> = {
  category: "カテゴリ",
  tag: "タグ",
};

export default function ArchivePage({
  params,
}: {
  params: { taxonomy: string; term: string };
}) {
  if (!VALID_TAXONOMIES.has(params.taxonomy)) notFound();

  const label = TAXONOMY_LABELS[params.taxonomy] ?? params.taxonomy;

  return (
    <div className="max-w-3xl mx-auto px-4 py-8">
      <h1 className="text-2xl font-bold mb-2">
        {label}: {decodeURIComponent(params.term)}
      </h1>
      <p className="text-gray-500 mb-8">アーカイブページは準備中です。</p>
      <Link href="/" className="text-sm text-gray-500 hover:underline">
        ← 一覧に戻る
      </Link>
    </div>
  );
}

"use client";

import { useEffect } from "react";
import Link from "next/link";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("[AppError]", error);
  }, [error]);

  return (
    <div className="max-w-3xl mx-auto px-4 py-16 text-center">
      <h2 className="text-2xl font-bold mb-4">エラーが発生しました</h2>
      <p className="text-gray-500 mb-8">
        コンテンツの読み込みに失敗しました。しばらく経ってから再試行してください。
      </p>
      <div className="flex justify-center gap-4">
        <button
          onClick={reset}
          className="px-4 py-2 bg-gray-900 text-white rounded hover:bg-gray-700 transition-colors"
        >
          再試行
        </button>
        <Link
          href="/"
          className="px-4 py-2 border rounded hover:bg-gray-100 transition-colors"
        >
          トップに戻る
        </Link>
      </div>
    </div>
  );
}

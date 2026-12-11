import Link from "next/link";
import type { PostListItem } from "@/lib/api";
import { formatDate } from "@/lib/api";

interface Props {
  post: PostListItem;
}

export function PostCard({ post }: Props) {
  return (
    <li className="border-b pb-6 last:border-0">
      <Link
        href={`/${post.slug}`}
        className="text-xl font-semibold hover:underline"
      >
        {post.title}
      </Link>
      <p className="text-sm text-gray-500 mt-1">
        {formatDate(post.published_at)}
        {post.author && ` · ${post.author.display_name}`}
      </p>
    </li>
  );
}

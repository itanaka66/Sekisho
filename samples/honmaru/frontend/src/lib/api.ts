export class NotFoundError extends Error {
  constructor(resource: string) {
    super(`Not found: ${resource}`);
    this.name = "NotFoundError";
  }
}

const API_BASE =
  process.env.API_URL ??
  process.env.NEXT_PUBLIC_API_URL ??
  "http://localhost:8000";

export interface Author {
  id: number;
  login: string;
  display_name: string;
}

export interface PostListItem {
  id: string;
  slug: string;
  title: string;
  published_at: string | null;
  status: string;
  author: Author | null;
}

export interface PostDetail extends PostListItem {
  body_html: string;
}

export interface PostListResponse {
  items: PostListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface SearchResultItem {
  slug: string;
  title: string;
  score: number;
  chunk_text: string;
}

export interface SearchResponse {
  items: SearchResultItem[];
  total: number;
  query: string;
}

export interface RecommendationItem {
  slug: string;
  title: string;
  score: number;
}

export interface RecommendationsResponse {
  items: RecommendationItem[];
  source_slug: string;
}

export async function fetchPosts(
  page = 1,
  pageSize = 10,
): Promise<PostListResponse> {
  const res = await fetch(
    `${API_BASE}/api/posts?page=${page}&page_size=${pageSize}`,
    { next: { revalidate: 60 } },
  );
  if (!res.ok) throw new Error(`Failed to fetch posts: ${res.status}`);
  return res.json() as Promise<PostListResponse>;
}

export async function fetchPost(slug: string): Promise<PostDetail> {
  const res = await fetch(`${API_BASE}/api/posts/${encodeURIComponent(slug)}`, {
    next: { revalidate: 60 },
  });
  if (res.status === 404) throw new NotFoundError(`post "${slug}"`);
  if (!res.ok) throw new Error(`Failed to fetch post: ${res.status}`);
  return res.json() as Promise<PostDetail>;
}

export async function searchPosts(
  q: string,
  limit = 20,
): Promise<SearchResponse> {
  const res = await fetch(
    `${API_BASE}/api/search?q=${encodeURIComponent(q)}&limit=${limit}`,
    { cache: "no-store" },
  );
  if (!res.ok) throw new Error(`Search failed: ${res.status}`);
  return res.json() as Promise<SearchResponse>;
}

export async function fetchPostsByTerm(
  taxonomy: string,
  term: string,
  page = 1,
  pageSize = 10,
): Promise<PostListResponse> {
  const res = await fetch(
    `${API_BASE}/api/posts?taxonomy=${encodeURIComponent(taxonomy)}&term=${encodeURIComponent(term)}&page=${page}&page_size=${pageSize}`,
    { next: { revalidate: 60 } },
  );
  if (!res.ok)
    throw new Error(`Failed to fetch posts by term: ${res.status}`);
  return res.json() as Promise<PostListResponse>;
}

export async function fetchRecommendations(
  slug: string,
): Promise<RecommendationsResponse> {
  const res = await fetch(
    `${API_BASE}/api/recommendations/${encodeURIComponent(slug)}`,
    { next: { revalidate: 60 } },
  );
  if (!res.ok)
    throw new Error(`Failed to fetch recommendations: ${res.status}`);
  return res.json() as Promise<RecommendationsResponse>;
}

export function totalPages(total: number, pageSize: number): number {
  return Math.ceil(total / pageSize);
}

export function formatDate(iso: string | null): string {
  if (!iso) return "未公開";
  return new Date(iso).toLocaleDateString("ja-JP");
}

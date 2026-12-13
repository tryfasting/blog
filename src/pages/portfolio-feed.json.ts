import { getPublishedPosts, portfolioFeed } from '../blog/posts';

export async function GET() {
  const posts = await getPublishedPosts();
  const payload = portfolioFeed(posts);
  return new Response(JSON.stringify(payload, null, 2) + '\n', {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
}

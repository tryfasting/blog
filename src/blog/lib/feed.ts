import { normalizeRepo, type NormalizedRepo, type PostKind } from './related.ts';
import { tagSlug } from './slug.ts';

export interface FeedPostInput {
  slug: string;
  url: string;
  title: string;
  description: string;
  date: string;
  kind: PostKind;
  tags: readonly string[];
  portfolioProject?: string;
  featured: boolean;
  repo?: string;
  readingMinutes: number;
}

export interface FeedPostItem {
  slug: string;
  url: string;
  title: string;
  description: string;
  date: string;
  kind: PostKind;
  tags: string[];
  portfolioProject?: string;
  featured: boolean;
  repo?: NormalizedRepo;
  readingMinutes: number;
}

export interface FeedProjectSummary {
  count: number;
  moreUrl: string;
}

export interface FeedTagSummary {
  label: string;
  count: number;
  url: string;
}

export interface PortfolioFeedPayload {
  version: 1;
  blogUrl: string;
  posts: FeedPostItem[];
  projects: Record<string, FeedProjectSummary>;
  tags: Record<string, FeedTagSummary>;
}

export interface FeedUrls {
  blogUrl: string;
  projectUrl: (project: string) => string;
  tagUrl: (tagSlug: string) => string;
}

/**
 * Builds the deterministic static JSON contract (`/blog/portfolio-feed.json`)
 * consumed by the portfolio site on the same origin.
 */
export function buildPortfolioFeed(items: readonly FeedPostInput[], urls: FeedUrls): PortfolioFeedPayload {
  const posts: FeedPostItem[] = [];
  const projects: Record<string, FeedProjectSummary> = {};
  const tags: Record<string, FeedTagSummary> = {};

  for (const item of items) {
    const repo = item.repo ? normalizeRepo(item.repo) ?? undefined : undefined;
    const normalizedTags: string[] = [];
    const seenTags = new Set<string>();

    for (const rawTag of item.tags) {
      const slug = tagSlug(rawTag);
      if (!slug || seenTags.has(slug)) continue;
      seenTags.add(slug);
      normalizedTags.push(slug);
      const existing = tags[slug];
      if (existing) {
        existing.count += 1;
      } else {
        tags[slug] = { label: rawTag.trim(), count: 1, url: urls.tagUrl(slug) };
      }
    }

    if (item.portfolioProject) {
      const existing = projects[item.portfolioProject];
      if (existing) {
        existing.count += 1;
      } else {
        projects[item.portfolioProject] = { count: 1, moreUrl: urls.projectUrl(item.portfolioProject) };
      }
    }

    const post: FeedPostItem = {
      slug: item.slug,
      url: item.url,
      title: item.title,
      description: item.description,
      date: item.date,
      kind: item.kind,
      tags: normalizedTags,
      featured: item.featured,
      readingMinutes: item.readingMinutes,
    };
    if (item.portfolioProject) post.portfolioProject = item.portfolioProject;
    if (repo) post.repo = repo;
    posts.push(post);
  }

  return {
    version: 1,
    blogUrl: urls.blogUrl,
    posts,
    projects,
    tags,
  };
}

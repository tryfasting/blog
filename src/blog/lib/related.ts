export const POST_KINDS = ['project', 'note', 'tip'] as const;
export type PostKind = (typeof POST_KINDS)[number];

const KIND_LABELS: Record<PostKind, string> = {
  project: '프로젝트',
  note: '노트',
  tip: '팁',
};

const projectKeyPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const repoShorthandPattern = /^([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)$/;
const githubRepoUrlPattern = /^https:\/\/github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+?)(?:\.git)?\/?$/;

export interface NormalizedRepo {
  label: string;
  url: string;
}

export function isPostKind(value: unknown): value is PostKind {
  return typeof value === 'string' && (POST_KINDS as readonly string[]).includes(value);
}

export function kindLabel(kind: PostKind): string {
  return KIND_LABELS[kind];
}

export function isValidProjectKey(value: unknown): value is string {
  return typeof value === 'string' && projectKeyPattern.test(value);
}

/**
 * Normalizes a GitHub repository reference (`owner/repo` or `https://github.com/owner/repo`)
 * into a display label and canonical HTTPS URL. Returns null for non-GitHub or malformed input.
 */
export function normalizeRepo(value: unknown): NormalizedRepo | null {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  const match = githubRepoUrlPattern.exec(trimmed) ?? repoShorthandPattern.exec(trimmed);
  if (!match) return null;
  const owner = match[1];
  const name = match[2].replace(/\.git$/, '');
  if (!owner || !name || name === '.' || name === '..') return null;
  return {
    label: `${owner}/${name}`,
    url: `https://github.com/${owner}/${name}`,
  };
}

/** Other posts linked to the same portfolio project, preserving the input order. */
export function relatedByProject<T extends { slug: string; portfolioProject?: string }>(
  current: T,
  all: readonly T[],
): T[] {
  if (!current.portfolioProject) return [];
  return all.filter((post) => post.slug !== current.slug && post.portfolioProject === current.portfolioProject);
}

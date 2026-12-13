import assert from 'node:assert/strict';
import { test } from 'node:test';
import { buildPortfolioFeed } from '../src/blog/lib/feed.ts';

test('buildPortfolioFeed builds version 1 payload with post metadata, project counts, and tag summaries', () => {
  const payload = buildPortfolioFeed(
    [
      {
        slug: 'subtitle-pipeline',
        url: '/blog/subtitle-pipeline/',
        title: '자막 파이프라인 최적화',
        description: '병목 분석과 평가.',
        date: '2026-12-12',
        kind: 'project',
        tags: ['Python', 'LLM'],
        portfolioProject: 'zerosub',
        featured: true,
        repo: 'tryfasting/zeroSub',
        readingMinutes: 6,
      },
      {
        slug: 'prompt-memo',
        url: '/blog/prompt-memo/',
        title: '프롬프트 메모',
        description: '짧은 팁.',
        date: '2026-12-10',
        kind: 'tip',
        tags: ['llm'],
        featured: false,
        readingMinutes: 2,
      },
      {
        slug: 'zerosub-eval',
        url: '/blog/zerosub-eval/',
        title: '자막 평가',
        description: '평가 스크립트.',
        date: '2026-12-09',
        kind: 'note',
        tags: ['python'],
        portfolioProject: 'zerosub',
        featured: false,
        readingMinutes: 4,
      },
    ],
    {
      blogUrl: '/blog/',
      projectUrl: (project) => `/blog/projects/${project}/`,
      tagUrl: (tag) => `/blog/tags/${tag}/`,
    },
  );

  assert.equal(payload.version, 1);
  assert.equal(payload.blogUrl, '/blog/');
  assert.equal(payload.posts.length, 3);
  assert.deepEqual(payload.posts[0].repo, {
    label: 'tryfasting/zeroSub',
    url: 'https://github.com/tryfasting/zeroSub',
  });
  assert.equal(payload.posts[1].portfolioProject, undefined);
  assert.equal(payload.posts[1].repo, undefined);
  assert.equal(payload.posts[1].featured, false);

  assert.deepEqual(payload.projects, {
    zerosub: { count: 2, moreUrl: '/blog/projects/zerosub/' },
  });
  assert.deepEqual(payload.tags, {
    python: { label: 'Python', count: 2, url: '/blog/tags/python/' },
    llm: { label: 'LLM', count: 2, url: '/blog/tags/llm/' },
  });
});

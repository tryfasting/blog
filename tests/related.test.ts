import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  POST_KINDS,
  isPostKind,
  isValidProjectKey,
  kindLabel,
  normalizeRepo,
  relatedByProject,
} from '../src/blog/lib/related.ts';

test('POST_KINDS exposes project, note, and tip with Korean labels', () => {
  assert.deepEqual([...POST_KINDS], ['project', 'note', 'tip']);
  assert.equal(isPostKind('project'), true);
  assert.equal(isPostKind('note'), true);
  assert.equal(isPostKind('tip'), true);
  assert.equal(isPostKind('diary'), false);
  assert.equal(kindLabel('project'), '프로젝트');
  assert.equal(kindLabel('note'), '노트');
  assert.equal(kindLabel('tip'), '팁');
});

test('isValidProjectKey accepts lowercase kebab-case ids and rejects others', () => {
  for (const valid of ['smartrouter', 'duckdb-demo', 'rag-track-2026', 'sqld']) {
    assert.equal(isValidProjectKey(valid), true, valid);
  }
  for (const invalid of ['', 'SmartRouter', 'zero_sub', 'my project', '한글', '-leading', 'trailing-']) {
    assert.equal(isValidProjectKey(invalid), false, invalid);
  }
});

test('normalizeRepo accepts owner/name shorthand and GitHub URLs and rejects other hosts', () => {
  assert.deepEqual(normalizeRepo('tryfasting/zeroSub'), {
    label: 'tryfasting/zeroSub',
    url: 'https://github.com/tryfasting/zeroSub',
  });
  assert.deepEqual(normalizeRepo('https://github.com/tryfasting/llm-smart-router/'), {
    label: 'tryfasting/llm-smart-router',
    url: 'https://github.com/tryfasting/llm-smart-router',
  });
  assert.deepEqual(normalizeRepo('https://github.com/tryfasting/zeroSub.git'), {
    label: 'tryfasting/zeroSub',
    url: 'https://github.com/tryfasting/zeroSub',
  });
  for (const invalid of ['', 'just-name', 'https://example.com/a/b', 'javascript:alert(1)', 'tryfasting/a/b']) {
    assert.equal(normalizeRepo(invalid), null, invalid);
  }
});

test('relatedByProject returns other posts with the same portfolioProject in order', () => {
  const posts = [
    { slug: 'a', portfolioProject: 'zerosub' },
    { slug: 'b', portfolioProject: 'smartrouter' },
    { slug: 'c', portfolioProject: 'zerosub' },
    { slug: 'd' },
  ];
  assert.deepEqual(
    relatedByProject(posts[0], posts).map((p) => p.slug),
    ['c'],
  );
  assert.deepEqual(relatedByProject(posts[3], posts), []);
});

import { describe, expect, it } from 'vitest';
import { readFigures } from '../src/lib/github';

describe('GitHub figures', () => {
  it('reads stars, forks and people, and leaves out automated accounts', () => {
    const figures = readFigures({ stargazers_count: 12, forks_count: 3 }, [
      { login: 'ada', type: 'User', avatar_url: 'https://a/u/1?v=4', contributions: 40 },
      { login: 'dependabot[bot]', type: 'Bot', avatar_url: 'https://a/u/2', contributions: 9 },
      { login: 'lin', type: 'User', avatar_url: 'https://a/u/3', contributions: 2 },
    ]);
    expect(figures.stars).toBe(12);
    expect(figures.forks).toBe(3);
    expect(figures.contributors.map((c) => c.login)).toEqual(['ada', 'lin']);
    expect(figures.contributors[0]).toEqual({
      login: 'ada',
      url: 'https://github.com/ada',
      avatar: 'https://a/u/1?v=4&s=96',
      commits: 40,
    });
    expect(figures.contributors[1].avatar).toBe('https://a/u/3?s=96');
  });

  it('survives an answer that is not what was expected', () => {
    expect(readFigures(null, { message: 'rate limited' })).toEqual({
      stars: 0,
      forks: 0,
      contributors: [],
    });
  });
});

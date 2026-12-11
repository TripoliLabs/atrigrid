/**
 * The project's public figures on GitHub: stars, forks and who has contributed.
 * Read from GitHub's public API by the visitor's browser, with no key. If
 * GitHub does not answer, the page shows the links without the numbers.
 */

export const REPO = 'TripoliLabs/atrigrid';
export const REPO_URL = `https://github.com/${REPO}`;

export interface Contributor {
  login: string;
  url: string;
  avatar: string;
  commits: number;
}

export interface RepoFigures {
  stars: number;
  forks: number;
  contributors: Contributor[];
}

const KEY = 'aq.github';
/** GitHub allows 60 unsigned requests an hour per address; an hour's memory is plenty. */
const KEEP_MS = 60 * 60 * 1000;

/** Picks what the page shows out of GitHub's answers. Automated accounts are left out. */
export function readFigures(repo: unknown, contributors: unknown): RepoFigures {
  const r = (repo ?? {}) as Record<string, unknown>;
  const list = Array.isArray(contributors) ? (contributors as Record<string, unknown>[]) : [];
  return {
    stars: Number(r.stargazers_count) || 0,
    forks: Number(r.forks_count) || 0,
    contributors: list
      .filter((c) => c.type === 'User' && typeof c.login === 'string')
      .map((c) => ({
        login: String(c.login),
        url: `https://github.com/${String(c.login)}`,
        avatar: `${String(c.avatar_url)}${String(c.avatar_url).includes('?') ? '&' : '?'}s=96`,
        commits: Number(c.contributions) || 0,
      })),
  };
}

/** The figures, from this hour's memory or from GitHub. Null if GitHub cannot be reached. */
export async function loadFigures(): Promise<RepoFigures | null> {
  try {
    const kept = JSON.parse(sessionStorage.getItem(KEY) ?? 'null') as {
      at: number;
      figures: RepoFigures;
    } | null;
    if (kept && Date.now() - kept.at < KEEP_MS) return kept.figures;
  } catch {
    // No storage, or something else's leftovers: ask GitHub.
  }
  try {
    const get = async (path: string): Promise<unknown> => {
      const response = await fetch(`https://api.github.com/repos/${REPO}${path}`, {
        headers: { Accept: 'application/vnd.github+json' },
      });
      if (!response.ok) throw new Error(String(response.status));
      return response.json();
    };
    const figures = readFigures(
      ...(await Promise.all([get(''), get('/contributors?per_page=30')])),
    );
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ at: Date.now(), figures }));
    } catch {
      // Private browsing: fine, ask again next time.
    }
    return figures;
  } catch {
    return null;
  }
}

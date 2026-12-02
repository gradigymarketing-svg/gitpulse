# gitpulse

Quick activity insights for any local git repository: who commits, when they commit, and which files change the most. One file, no dependencies, just Python 3.9+ and `git`.

## Usage

```bash
python3 gitpulse.py                      # analyze the repo in the current directory
python3 gitpulse.py ~/code/myproject     # analyze another repo
python3 gitpulse.py --since "3 months ago" --top 10
python3 gitpulse.py --branch main --json # machine-readable output
```

Example output:

```
Commits: 128   Authors: 4   Range: 2026-01-05 → 2026-11-28

Top authors
  Alice                       71 commits  +5120 / -1342
  ...

Commits by weekday
  Mon     22  ███████████████████████
  ...
```

## Options

| Option | Description |
| --- | --- |
| `repo` | Path to a git repo (default `.`) |
| `--since` | Only include commits after a date, e.g. `"2 weeks ago"` |
| `--branch` | Branch or ref to analyze (default: current HEAD) |
| `--top N` | Number of authors/files to list (default 5) |
| `--json` | Print JSON instead of a text report |

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT

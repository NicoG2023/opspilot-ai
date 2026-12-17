# Frontend dependency security audit

Audited 2026-12-16 with Node 26.15.0 and npm 11.21.3 against the lockfile from #33.

The initial `npm audit --json` reported eight moderate vulnerable package entries, all development-only. There were no runtime dependency findings and no high or critical findings. Two advisory IDs were present, both for `minimatch`:

| Advisory | Affected package path | Severity / scope | Affected range | Fix available |
| --- | --- | --- | --- | --- |
| [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249) | `eslint > minimatch`; `typescript-eslint > @typescript-eslint/typescript-estree > minimatch` | Moderate, development only | `>=7.0.0 <11.0.1` | Yes; compatible dependency updates |
| [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4) | `eslint > minimatch`; `typescript-eslint > @typescript-eslint/typescript-estree > minimatch` | Moderate, development only | `>=7.4.0 <=11.0.7` | Yes; compatible dependency updates |

The eight audit entries were `eslint`, `typescript-eslint`, `@typescript-eslint/eslint-plugin`, `@typescript-eslint/parser`, `@typescript-eslint/type-utils`, `@typescript-eslint/typescript-estree`, `@typescript-eslint/utils`, and `minimatch`; all were in development dependency paths. npm reported non-major fixes `eslint@10.17.0` and `typescript-eslint@8.76.0`. Updating those direct development dependencies resolved the transitive `minimatch` advisories without forced overrides.

The final `npm audit --json` reports zero vulnerabilities (0 info, low, moderate, high, or critical). The final tree retains Vite 8.4.4 and Vitest 5.1.2.

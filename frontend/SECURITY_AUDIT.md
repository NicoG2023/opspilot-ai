# Frontend dependency security audit

## Snapshot history and disposition

The counts below refer to different lockfile snapshots. `npm audit` uses live advisory metadata, so a later replay can report a different severity split for the same lockfile.

| Snapshot | Lockfile provenance | Audit date and toolchain | Observed result |
| --- | --- | --- | --- |
| Initial install report | PR #27 merged dashboard snapshot, head `dc99a08eb55db9844c0bef4997d44b23f0750b15` (pre-#33 alignment) | 2026-12-16; `npm ci` was recorded, but its Node/npm versions were not captured in PR #27 | 14 advisories: 11 moderate, 1 high, 2 critical, as recorded by the install summary. The summary did not inspect paths; runtime status is unknown. |
| Independent replay of pre-#33 tree | Lockfile at `79ea9fa` | 2026-12-16; the review record does not identify the Node/npm versions for this replay | 14 advisories: 11 moderate, 3 critical. Same total as the original report, with a different severity split; runtime status is unknown. |
| Post-alignment baseline | PR #39 / #33 lockfile, base `ebd2754a86961eaa2afb179f27f0e765316bac0f` | 2026-12-16; Node 26.15.0, npm 11.21.3 | 8 moderate development-only entries, 0 high/critical; both advisories affect `minimatch`. |
| Post-remediation | PR #41 / #34 lockfile, head `c21847e7a17c0a6149a9f240d5abd988203d57f5` | 2026-12-16; Node 26.15.0, npm 11.21.3 | 0 advisories. |

The 14-to-8 reduction followed #33's Vite/Vitest toolchain alignment, which removed the Vite/Vitest-related findings. The remaining eight entries were development-only `minimatch` findings; #34 updated compatible direct development dependencies (`eslint` and `typescript-eslint`), resolving both transitive `minimatch` advisories. No runtime findings were reported in the post-alignment and post-remediation snapshots; runtime status for the first two snapshots is unknown because their records did not establish runtime-path coverage. The initial 14-finding severity split is preserved as originally reported; the independent replay's 11 moderate + 3 critical result documents advisory-data drift, not a different total or a stable historical severity classification.

The original #27 install summary and its independent replay did not preserve a Node/npm version pair. That provenance gap is explicit above; the post-alignment and post-remediation audit records used Node 26.15.0 and npm 11.21.3.

## Post-alignment audit detail

Audited 2026-12-16 with Node 26.15.0 and npm 11.21.3 against the lockfile from #33.

The initial `npm audit --json` reported eight moderate vulnerable package entries, all development-only. There were no runtime dependency findings and no high or critical findings. Two advisory IDs were present, both for `minimatch`:

| Advisory | Affected package path | Severity / scope | Affected range | Fix available |
| --- | --- | --- | --- | --- |
| [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249) | `eslint > minimatch`; `typescript-eslint > @typescript-eslint/typescript-estree > minimatch` | Moderate, development only | `>=7.0.0 <11.0.1` | Yes; compatible dependency updates |
| [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4) | `eslint > minimatch`; `typescript-eslint > @typescript-eslint/typescript-estree > minimatch` | Moderate, development only | `>=7.4.0 <=11.0.7` | Yes; compatible dependency updates |

The eight audit entries were `eslint`, `typescript-eslint`, `@typescript-eslint/eslint-plugin`, `@typescript-eslint/parser`, `@typescript-eslint/type-utils`, `@typescript-eslint/typescript-estree`, `@typescript-eslint/utils`, and `minimatch`; all were in development dependency paths. npm reported non-major fixes `eslint@10.17.0` and `typescript-eslint@8.76.0`. Updating those direct development dependencies resolved the transitive `minimatch` advisories without forced overrides.

The final `npm audit --json` reports zero vulnerabilities (0 info, low, moderate, high, or critical). The final tree retains Vite 8.4.4 and Vitest 5.1.2.

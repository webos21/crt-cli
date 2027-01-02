# Monthly history archive

The root [HISTORY](../../HISTORY.md) retains the current month's detailed work.
These summaries retain decisions, causes, evidence and scope from closed months.

| Month | Coverage |
| --- | --- |
| [October 2026](HISTORY-2026-10.md) | D0 design, Linux bootstrap, native LLVM builder, first five-host replays and explicit fetch trust. |
| [November 2026](HISTORY-2026-11.md) | D1-D3 handoffs, SDK selection, public signed Previews, hosted CI, PAL fixes, Editor API 1 and 0.5.0 qualification. |
| [December 2026](HISTORY-2026-12.md) | Signed CLI 0.5.0, 0.6.0 and 0.7.0, cancellation, Windows environment and Full SDK adoption. |

## Exact source and recovery

The pre-archive `HISTORY.md` is pinned at
`f5e466c6327fd666cee9d2e2ddb55ba794a6886b`:

- [October, lines 1820-2200](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L1820-L2200).
- [November, lines 111-1819](https://github.com/webos21/crt-cli/blob/f5e466c6327fd666cee9d2e2ddb55ba794a6886b/HISTORY.md#L111-L1819).
- [December, lines 14-437](https://github.com/webos21/crt-cli/blob/1faadd956fff80689e8c26e8670c25ff3c4005ad/HISTORY.md#L14-L437),
  from `1faadd956fff80689e8c26e8670c25ff3c4005ad`.

```sh
git show f5e466c6327fd666cee9d2e2ddb55ba794a6886b:HISTORY.md | sed -n '1820,2200p'
git show f5e466c6327fd666cee9d2e2ddb55ba794a6886b:HISTORY.md | sed -n '111,1819p'
git show 1faadd956fff80689e8c26e8670c25ff3c4005ad:HISTORY.md | sed -n '14,437p'
```

The source log retains chronology, artifact identities, failed controls,
commands and original scope. Use the implementation revision and native
tools named by each entry for a replay; the archive snapshot itself is not a
reproduction environment. Keep current status and plans in their own documents.

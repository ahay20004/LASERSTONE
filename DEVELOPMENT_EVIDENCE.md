# LASERSTONE development evidence

## Initial workspace audit, 2026-12-08

The initial audit used local Git metadata, source inspection and archive inspection. It did not execute the platform, simulators or tests.

| Item | Verified initial evidence |
| --- | --- |
| Repository and worktrees | One original repository, eight worktrees, four local branches, 48 remote-tracking branches plus `origin/HEAD`, and zero tags. Two modified tracked files, 76 untracked files, and zero staged files across the original worktrees. |
| Source inventory | 64 named engine/hub modules, 80 distinct contents and 880 occurrences in directories and archives. The wider inventory counted 104 named modules, 125 distinct contents and 1,116 occurrences. Counts normalize line endings and exclude caches, virtual environments and tests. Git history presented 66 named engine/hub modules. |
| Integrated reference | `ecdfd2e` (locally stored `origin/main`) includes Paper II, D8, and D9 exchange. D8's `f02ffbe` operational baseline has an owner-reported 6/6 Windows check. |
| Isolated baseline | Independent clone at `63aa92523ed951d68486ca3296d660dce9370a0f` on `integration/unified-development`. The D12 baseline descends from `ecdfd2e` and adds four commits and 12 tracked files. Its source remote is local. |
| Historical candidates | G24 validated snapshot `a2c6da2`, D8 acceptance `cb42a0a`, D9 validation `a8260cd`, preview `875972d`, public resonator `57180f3`, G23 development `b5ed4f2`. Each source remains available for comparison. |
| D9 parity | The exchange contract and its tests in `a8260cd`, `989acf5`, `ecdfd2e`, and `63aa925` have identical Git blob IDs. |
| Research Studio | The independent V8 and private overlay ZIPs share an `app.py` which matches the extracted candidate's backup. The extracted candidate's active `app.py` differs. V8 is absent from the reviewed Git history. The candidate archive records 57 successful tests and describes 3 additional local tests. |
| Scope of older evidence | G24 checkpoints logged 166, 198 and 280 test executions at their own revisions. D12 local logs recorded groups of 7, 13, 8 and 20 tests, with overlap. These observations apply to their recorded snapshots. The audit did not establish independent physical validation. |
| Archive warning | Windows `tar` yielded 208 readable entries and one filename diagnostic in the Scientific City 7z archive. The 67 inventory-relevant entries matched corresponding ZIP sources. |

See [DEVELOPMENT_INVENTORY.md](DEVELOPMENT_INVENTORY.md) for the worktree and module counts. Original worktrees and their uncommitted changes remain available. Existing research inputs and simulation artifacts remain in their original locations.

## New verification

The development changes were exercised on Windows with the existing Python 3.12.1 and `python-docx` 1.2.0. Counts below are test executions and may overlap across runs.

| Run | Outcome and scope |
| --- | --- |
| D12 baseline before source changes | 62 successful tests across circular economy, local unified view and G23 exchange. |
| Integrated regression | 94 core, 138 G23/G24, 35 D7/D8, 184 Paper II, 28 circular economy and 5 HASABO executions passed. The final V8 rerun passed 63, giving 547 executions across the seven suites. The G24 launcher tests deliberately simulate an import and a ranking failure. |
| Windows launcher | `run_laserstone_unified_windows.bat --release-check` passed with exit status 0. It ran 26 release, resource, council, governance and local view checks, some repeated from the integrated suites. No live update or shortcut installation. |
| Windows Tk | The actual Tk widgets of the Council opened both the circular economy and saved SCAPS windows. An existing synthetic SCAPS fixture yielded a one-run summary with a source hash, was shown in a disabled text control, and remained byte-for-byte unchanged. The file picker was supplied a synthetic path by the test. |
| V8 operational smoke | The V8 startup built the shared view with the address of its bound loopback server. A real local HTTP request returned the V8 page with `Cache-Control: no-store`. The server shut down cleanly. The browser-opening callback was observed without launching the user's browser. |
| Chromium responsive smoke | Chrome 158.0.8127.108 rendered the local view at widths of 1200 and 390 CSS pixels. Both switched to Arabic and RTL, displayed the Council and economy sections, and had no page-level horizontal overflow. The checks exposed an off-screen RTL skip link, a non-wrapping navigation row, and a long engine name. Those defects were corrected and the checks rerun. This was desktop Chromium, with a narrow viewport for the mobile layout. |
| Historical recovery | Recovered 15 files byte-for-byte from `a2c6da2` for HASABO, the scientific charter, local CODATA staging, editorial intake and their tests. No source data or reference constants were imported or activated. The V8 intake reused the candidate workflow and kept one loopback route with same-origin form submission and no-store responses. |
| Original G23 changes | The uncommitted SCAPS patch in `project 1` adds legacy header handling which is already present with tests in the integrated D9 contract. The other uncommitted patch adds blank lines in `project_audit_engine.py`. Both original changes were preserved without reapplying them. |
| Archive diagnosis | Native Windows `archiveint.dll`, using `archive_entry_pathname_w`, read **209** Scientific City 7z headers with zero warnings. Header 208 contains the Arabic character U+064A in its name and has zero bytes. The narrow-path CLI omitted that header and returned 208. Both affected ZIPs also contained one readable zero-byte U+064A entry when opened through .NET. All three original SHA-256 digests matched before and after diagnosis. |

No real manuscripts, unpublished datasets, live simulator runs, independent experiments, or physical mobile devices were used in verification. The software suite covers numerical examples, validation gates, traceability and operational entry points. Scientific claims and release status continue to use the original governance gates.

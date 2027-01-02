# Feature Specification: Findings Baseline

**Feature Branch**: `001-findings-baseline`

**Created**: 2027-01-02

**Status**: Draft

**Input**: User description: "[intent.md](intent.md) - record current findings as a baseline and
report only what exceeds it, plus a version banner, new defaults, parameter validation, a findings
exit code, and processing of supported file types only."

## User Scenarios & Testing *(mandatory)*

A *finding* is a function whose complexity is strictly above the `--max` threshold.

### User Story 1 - Report only findings beyond a baseline (Priority: P1)

A developer adopting fork-meter on an existing codebase records today's findings in a baseline
file. Later runs that use the file report, and fail on, only the findings that exceed it: new
findings and accepted ones that have become more complex.

**Why this priority**: This is the stated problem. Without it, existing findings hide new ones and
every run fails.

**Independent Test**: Write a baseline for a folder with known findings, rerun with it and see no
findings, then add one over-threshold function and see only that function reported.

**Acceptance Scenarios**:

1. **Given** a codebase with findings, **When** the user runs with `--write-baseline FILE`, **Then**
   a JSON baseline file records the count and complexity of findings for each function (file, class
   and name), and the exit status is non-zero.
2. **Given** a baseline and unchanged code, **When** the user runs with `--baseline FILE`, **Then**
   no findings are reported and the exit status is zero.
3. **Given** a baseline, **When** a new over-threshold function is added and the user runs with
   `--baseline FILE`, **Then** only that function is reported and the exit status is non-zero.
4. **Given** a run with `--baseline`, **When** the user opens the JSON or HTML report, **Then** it
   plainly states that a baseline was applied, which file, and how many findings it hid.
5. **Given** both `--write-baseline` and `--baseline`, **When** the user runs the command, **Then**
   it is rejected before any file is analysed or written.
6. **Given** a baselined function of complexity 8, **When** it rises to 20 and the user runs with
   `--baseline FILE`, **Then** it is reported and the exit status is non-zero.

---

### User Story 2 - Fail clearly on findings and bad input (Priority: P2)

A developer using fork-meter as a quality gate relies on the exit status, and expects a mistyped
parameter to be rejected rather than silently producing a misleading result.

**Why this priority**: A gate that passes on bad input cannot be trusted.

**Independent Test**: Run with findings, without findings, and with each invalid parameter value,
and check the exit status and message.

**Acceptance Scenarios**:

1. **Given** at least one finding and no baseline, **When** the run ends, **Then** the exit status is
   non-zero.
2. **Given** no findings, **When** the run ends, **Then** the exit status is zero.
3. **Given** an invalid parameter value, **When** the user runs the command, **Then** a message names
   the parameter and the problem, the exit status is non-zero and differs from the findings status,
   and no report or baseline is written.

---

### User Story 3 - New defaults and a version banner (Priority: P3)

A developer sees which version is running and gets a stricter, machine-readable result without
passing extra parameters.

**Why this priority**: Useful on its own, but does not affect the baseline workflow.

**Independent Test**: Run with only a path and check the banner, the threshold used and the report
files produced.

**Acceptance Scenarios**:

1. **Given** any analysis run, **When** it starts, **Then** a banner shows the tool name and version.
2. **Given** no `--max` or `--format`, **When** the user runs the command, **Then** the threshold is 5
   and only a JSON report is written.
3. **Given** `--format html` or `--format both`, **When** the user runs the command, **Then** the
   requested reports are written as before.

---

### User Story 4 - Process only supported files (Priority: P4)

A developer scans a project containing many unrelated files and only supported source files are
processed.

**Why this priority**: An efficiency improvement that does not change the findings.

**Independent Test**: Scan a folder mixing supported and unsupported files and check that only the
supported ones are read and counted.

**Acceptance Scenarios**:

1. **Given** a folder with supported and unsupported files, **When** it is scanned, **Then**
   unsupported files are dropped at discovery, never opened, and not counted in progress or totals.

### Edge Cases

- Several findings share one identity (for example, overloads): FR-007 decides which are covered,
  so only those in excess of the count or above an accepted complexity are reported.
- A baselined finding is fixed, deleted or becomes less complex: it is not reported, and any unused
  entry is ignored.
- A file or class is renamed or moved: its findings count as new.
- The `--max` used with `--baseline` is lower than when the baseline was written: functions that
  newly exceed it are reported.
- The codebase has no findings when the baseline is written: a valid, empty baseline is produced.
- The `--baseline` file is missing, is not JSON, or does not have the baseline structure (including
  an ordinary fork-meter report): the run is rejected.
- The baseline destination already exists: it is replaced.
- The baseline destination cannot be written: the run fails with a clear message.
- A baseline is applied and nothing exceeds it: the report says nothing exceeds the baseline, not
  that no function exceeds the threshold.
- An unsupported file is named directly, or nothing supported is found: it is not an error; the run
  reports zero files scanned.

## Requirements *(mandatory)*

### Functional Requirements

**Banner and defaults**

- **FR-001**: Each analysis run MUST show a banner with the tool name and version once, before
  analysis starts. Version and help output MUST NOT show the banner.
- **FR-002**: The default of `--max` MUST be 5.
- **FR-003**: The default of `--format` MUST be `json`.

**Baseline**

- **FR-004**: `--write-baseline FILE` MUST require a file path and write a JSON baseline recording,
  for each function identity (file, class and name), the number of findings and the complexity of
  each.
- **FR-005**: A run with `--write-baseline` MUST still produce the requested reports.
- **FR-006**: `--baseline FILE` MUST accept a file produced by `--write-baseline` and report only the
  findings that the baseline does not cover.
- **FR-007**: Each baselined finding MUST cover at most one current finding of the same identity,
  and only one whose complexity is not higher than recorded. As many findings as possible MUST be
  covered, pairing the least complex first. So findings in excess of the count, and functions that
  have become more complex, are reported.
- **FR-008**: Files in a baseline MUST be identified relative to the directory the tool is run from,
  so the same baseline works in another copy of the project. If no relative path exists (another
  Windows drive), the absolute path is used.
- **FR-009**: Supplying both `--write-baseline` and `--baseline` MUST be rejected.
- **FR-010**: JSON and HTML reports MUST state prominently whether a baseline was applied. When it
  was, they MUST show the baseline file, the number of findings hidden by it and the number reported.
- **FR-011**: All existing JSON and HTML report fields MUST be kept. With a baseline, the findings
  list holds only reported findings and the above-threshold total still counts all findings.

**Validation**

- **FR-012**: Invalid input MUST be rejected before analysis, with a message naming the parameter,
  and without writing any report or baseline. The rules are:

  | Parameter | Valid when |
  |-----------|------------|
  | `PATHS` | each path exists |
  | `--max` | a whole number, 0 or greater |
  | `--output` | a non-empty file name with no folder part or characters invalid in a file name |
  | `--output-dir` | not empty, and not an existing file |
  | `--format` | `json`, `html` or `both` |
  | `--exclude` | not empty |
  | `--target-list` | `PATHS` is one readable text file listing at least one path, all existing |
  | `--write-baseline` | a `.json` file path that is not a folder |
  | `--baseline` | an existing, readable, well-formed baseline file |

  A baseline path that is also a report file of this run MUST be rejected.

**Exit status**

- **FR-013**: Without `--baseline`, the exit status MUST be non-zero when there are any findings and
  zero otherwise.
- **FR-014**: With `--baseline`, the exit status MUST be non-zero only when findings exceed the
  baseline.
- **FR-015**: A run with `--write-baseline` MUST follow FR-013, so it ends non-zero when there are
  findings, even though they have just been recorded.

**File discovery**

- **FR-016**: Only files of supported types MUST be selected for processing, decided at discovery
  before any file is opened and before exclude or ignore patterns are applied to it. All currently
  supported languages MUST remain supported.

**Release**

- **FR-017**: The release containing this feature MUST be a new major version, 2.0.0.

**Output failures**

- **FR-018**: A report or baseline that cannot be written MUST end with a non-zero exit status different
  from the findings status.

### Key Entities

- **Finding**: a function above the threshold, with its file, class (if any), name, location and
  complexity.
- **Baseline**: the accepted findings at a point in time: per function identity, their count and
  complexity values.
- **Report**: the results of one run, including whether and how a baseline was applied.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can adopt a baseline on a codebase with existing findings in two runs, without
  editing any file by hand.
- **SC-002**: Rerunning unchanged code against its baseline reports zero findings and succeeds every
  time, including from a different copy of the project.
- **SC-003**: Every newly added over-threshold function, and every baselined function made more
  complex, is reported; no unchanged baselined function is.
- **SC-004**: Every invalid value listed in FR-012 is rejected with zero files written.
- **SC-005**: A reader can tell within 5 seconds of opening either report whether a baseline was
  applied.
- **SC-006**: Unsupported files are never opened or checked against exclude or ignore patterns.

## Assumptions

- "Report" means the JSON and HTML report files.
- The banner appears on analysis runs only.
- An automated pipeline that writes a baseline expects a non-zero exit status when there are
  findings.
- The major version increment is not in the current `intent.md`; it was confirmed while this
  specification was written.
- Ignore files, exclude patterns and default excluded folders behave as they do today.
- The runtime remains Python 3.14 or later.
- Changing the defaults is an intended behaviour change for existing users and is noted in the
  changelog and user documentation.
- Out of scope: new programming languages, changes to how complexity is calculated, HTML redesign
  beyond showing baseline use, and converting or migrating existing reports.

---
name: build-insights-report
description: >
  Use when the user asks about how their Appcircle builds are doing: build insights, build
  analytics, a build report, build stats, CI health, CI maturity, a maturity assessment, build
  trends, build metrics, build success rate, failure analysis, flaky builds, build durations or
  build times, queue time, signing identity or certificate expiry, secrets in variables or
  workflow steps, security scan steps, or a summary of build history for a period such as "last
  month". Use it even for a brief request ("give me a build report", "build insights for last
  month"). It calls the get_build_insights MCP tool once and renders a five-tab HTML report, and
  falls back to the deprecated get_build_insights_report tool on servers that don't have the new
  one.
version: 0.2.0
---

# Build Insights Report

This skill is the presentation layer for Appcircle build insights. The MCP tool fetches the data,
computes every metric and ranks every issue. The skill makes **one** tool call, renders the
response with the bundled template and writes a short summary. If a number isn't in the
response, it isn't shown.

## 1. Pick the tool

| The Appcircle MCP server offers | Do this |
|---|---|
| `get_build_insights` | Follow this file. Never call `get_build_insights_report`. |
| only `get_build_insights_report` (an older or self-hosted server) | Read `legacy/instructions.md` and follow it instead of the rest of this file: sections 2 to 5 below don't apply to the legacy tool. |
| neither | Say that the Appcircle MCP server doesn't offer build insights, and stop. Don't fabricate data or ask for raw build history. |

Decide from the tools you can see. If you call `get_build_insights` and the server answers that
the tool doesn't exist, switch to the legacy path. A response with `success: false` is not a
reason to switch: render its error (section 3).

**Reuse, don't re-call.** If a `get_build_insights` response for the requested period is already
in the conversation, render from it.

## 2. Call `get_build_insights` once

| Parameter | How to set it |
|---|---|
| `start_date`, `end_date` | `YYYY-MM-DD`, both inclusive. Pass them only when the user names a period. "Last month" is the previous calendar month; a named week, quarter or custom range is passed through. Omitted, the tool uses the last 30 days. The range can be at most 90 days: for a longer request, use the most recent 90 days and say so. |
| `sections` | Leave it out. The tool returns all five tabs, and asking for fewer saves nothing. |
| `include_sub_orgs` | Leave it out (defaults to `true`). Pass `false` only when the user asks for the main organization's own builds. |

No other Appcircle tool calls are needed for the report.

## 3. Render

The response renders as it is. Don't edit it, add text to it or recompute anything.

**With code execution** (Claude Code, Cowork, Codex, ChatGPT and others):

1. Pick the output folder: an existing `reports/` or `output/` folder in the user's working
   directory if there is one, otherwise the working directory itself. Never write into the skill's
   own directory.
2. Write the full response (`{success, data, meta}`, exactly as returned) to `response.json` in
   that folder. Use a tool that creates files if you have one. If you only have a shell, use a
   heredoc with a quoted delimiter that can't appear in the data, e.g. `<<'BUILD_INSIGHTS_JSON'`,
   so nothing in the response is expanded or run.
3. Run `python3 <skill-dir>/render.py <folder>/response.json <folder>/report.html` (use `python`
   where `python3` doesn't exist). It fills `assets/template.html` and writes one self-contained
   page: no external scripts, fonts or images.
4. Present `report.html`. Use `present_files` where that tool exists; otherwise give the file
   path.

**Without code execution**, build the page from `assets/template.html` yourself, changing only the
`__PAYLOAD__` slot. Replace it with `{"overview": R, "stability": R, ...}`, where `R` is the full
response, listing every tab whose `data.sections[tab]` isn't null or that `meta.omitted_sections`
names. Replace every `</` in that JSON with `<\/`. Don't write the page from scratch.

When `success` is `false`, render the same way: the page shows `error.message` in an error panel
instead of the report. Retry only when the message says the date range was invalid, with a
corrected range.

The template already applies every label, placeholder, priority marker, escape and theme from
the rendering contract. Don't restyle it or add panels.

## 4. Write the summary

After the page, write one line pointing to the report and its period
(`data.date_range`, for example "Nov 1 – Nov 30, 2026"). If that period differs from the one
requested, say so in that line. Then a short summary with exactly three parts:

1. **CI health**: `data.sections.overview.ci_health.score` and its `level` (for example "CI health
   63 / 100, Medium"). If the score is null, say that CI health isn't available because the tabs
   computed carry under half of the weight.
2. **Weakest tab**: the dimension in `overview.dimensions` with the lowest non-null `score`, with
   its score and key fact.
3. **Top two suggestions**: the first two entries of `overview.top_suggestions`, by their
   Overview titles (`workflow_never_passes` is "Fix workflow that never passes",
   `secrets_in_plain_variables` is "Move secrets out of plain variables", and so on), with their
   tab and priority, and the affected profiles: the listed names, then "and N more" when
   `profiles_total` is larger than the list, or "organization-wide" when `profiles_total` is 0.

Then wait for the user's next instruction.

## 5. Rules for the data

- **Only what the response holds.** When a section, factor or panel is `null`, the page shows a
  placeholder with the reason. Say the same in text, never a guessed value.
- **No impact numbers.** The response has no impact or "points gained" fields, on purpose. The
  order of `issues` and `top_suggestions` already reflects what matters most. Describe issues by
  priority and affected builds only, and never estimate score gains.
- **One period only.** The report has no deltas, change arrows or "since" lines. The only
  previous values are in "workflow getting slower" findings, as evidence.
- **Secret values are never available.** The tool returns variable keys and step input names
  only. Don't try to find, show or guess a secret's value, and don't suggest a call that would.
- **`meta` is for you, not the page.** Use `failed_fetches`, `omitted_factors`,
  `skipped_checks`, `suppressed_findings`, `partial_scope`, `cross_org_builds_excluded` and
  `builds_without_profile` to answer follow-ups such as "why is Security 100?" (a fetch failed, so
  a factor wasn't scored) or "were sub-organization builds counted?". Don't list them in the
  summary unless asked.
- **Raw keys stay out of prose.** Use the labels the page uses ("MTTR", "Workflow completeness",
  "Security steps"), not field names such as `factor_score` or `p95_vs_p50`.
- `factor_score` explains which factor pulls a tab score down. It isn't shown on the page; use it
  only to explain.

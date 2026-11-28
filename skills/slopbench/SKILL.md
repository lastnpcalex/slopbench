---
name: slopbench
description: Audit UI code (HTML, JSX/TSX, CSS), copy/Markdown, or live URLs against the 14-point Slopstrap benchmark to detect and eliminate LLM vibecoding tropes. Use when reviewing or polishing generated frontend UI, landing pages, dashboards, or marketing copy.
---

# Slopbench Skill

Slopbench is a 14-point forensic audit tool for detecting and removing common AI/LLM frontend & copywriting tropes ("vibecoding slop"), inspired by and based on [Slopstrap](https://slopstrap.mikelacher.com/).

## When to Use This Skill

- After generating or modifying HTML, JSX/TSX, CSS, or landing-page / dashboard UI.
- When reviewing marketing copy, product announcements, or Markdown docs for AI-prose tells (excessive em-dashes, hype clichés, stacked social-proof pills).
- Before declaring a frontend task complete, to verify a low Slopstrap Index (`0–100`) and confirm fixes with an A/B comparison.

## Tooling Options

### 1. MCP Tools (Preferred when `slopbench` MCP server is attached)

| Tool | Use For |
| --- | --- |
| `slopbench_analyze` | Score raw HTML, JSX/TSX, CSS, Markdown, or copy string. Returns `summary`, `triggered` elements with line-numbered evidence, `refactorPlan`, and a Markdown scorecard. |
| `slopbench_file` | Benchmark a local file on disk. Pass `render_browser=True` on `.html` files to also measure computed styles in headless Chromium. |
| `slopbench_url` | Render a live `http(s)://` URL in headless Chromium and run computed-style + static checks. |
| `slopbench_compare` | Compare `before_content` and `after_content` side-by-side to verify `resolvedElements` and index reduction. |
| `slopbench_history` | Inspect recent runs or leaderboard averages. |
| `slopbench_spec` | Fetch the full 14-point rubric, categories, and de-slop fixes. |

### 2. CLI (When running in a shell without MCP)

```bash
slopbench analyze path/to/file.tsx
slopbench analyze path/to/index.html --browser
slopbench url http://127.0.0.1:3000/
slopbench compare before.html after.html
slopbench spec
```

## Recommended De-Slop Workflow

1. **Baseline audit:** Run `slopbench_file` (or `slopbench_analyze` / `slopbench_url`) on your draft output.
2. **Inspect triggered elements:** Review each entry in `triggered` (`code`, `evidence`, `hits`, `fix`) and `refactorPlan`.
3. **Refactor intentionally:** Apply the targeted `fix` recommendations:
   - Replace decorative pulsing status dots with static indicators bound to real health state.
   - Replace thick `3px+` colored left-border callouts with uniform `1px` hairlines or clean surface contrast.
   - Remove gradient/shimmer CTAs, stacked pill badges, gradient-clipped headline spans, and 1–3 word serif/italic headline gimmicks.
   - Remove SVG marker underlines, ambient blur orbs, arbitrary 3-column icon-card grids, fake stats, and AI hype vocabulary.
   - Tighten em-dash density and replace overused transitions with plain, direct prose.
4. **Verify reduction:** Run `slopbench_compare` (or re-run `slopbench_file`) to confirm `delta.index < 0` and zero unintended `introducedElements`.

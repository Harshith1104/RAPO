# B2.5 — Actual design-skill installation

2026-10-23. Project-local installation, no sudo/global agent configuration changes.
Node v26.10.0; npm 12.1.0 before and after installation. Existing React/Vite,
TypeScript and Lightweight Charts were retained. Package metadata, CLI help,
installer source and bundled templates were inspected before execution.

## Commands that succeeded

From the project root:

```bash
npx --yes --ignore-scripts ui-ux-pro-max-cli@2.15.0 init --ai codex
.venv/bin/python /home/hxax/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo iart-ai/web-animation-skills --path skills/glassmorphism skills/micro-interaction skills/60fps-animation skills/accessible-animation --dest "$PWD/.agents/skills"
.venv/bin/python /home/hxax/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo vercel-labs/agent-skills --path skills/web-design-guidelines --dest "$PWD/.agents/skills"
.venv/bin/python /home/hxax/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py --repo anthropics/skills --path skills/frontend-design --dest "$PWD/.agents/skills"
npm install --prefix paper_trading/frontend --save-exact --ignore-scripts motion@14.6.0 @fontsource-variable/manrope@5.3.0
```

The CLI's unsupported `--dry-run` option failed once. Actual published `init
--help` and npm-package contents were inspected; its supported Codex installer
then succeeded. The other public skills used Codex's inspected archive installer
instead of executing an additional remote npm installer. No remote shell script
was executed. Dependency installation reported zero npm vulnerabilities.

## Installed and applied

| Installed directory under `.agents/skills/` | Applied guidance |
| --- | --- |
| `ui-ux-pro-max` | Actual local design database searches; contrast, navigation and stable React rendering |
| `glassmorphism` | Static frosted chrome, optical edge, depth; opaque financial surfaces/fallbacks |
| `micro-interaction` | Active navigation, tabs, modals, watchlist feedback and toasts |
| `60fps-animation` | Transform/opacity, stable chart identity, no animated blur or price interpolation |
| `accessible-animation` | OS reduced-motion variants, no entrance translation under reduced motion |
| `web-design-guidelines` | Fresh official guidelines used for final source/browser review |
| `frontend-design` | Original Midnight Glass composition, restrained typography and visual hierarchy |

All seven installed `SKILL.md` files were read completely. Their existence,
sizes and SHA-256 hashes are recorded in
`outputs/b2_5/v1/installed_skills.json`. Source repositories:
[UI/UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill),
[animation skills](https://github.com/iart-ai/web-animation-skills),
[Vercel](https://github.com/vercel-labs/agent-skills),
[Anthropic frontend design](https://github.com/anthropics/skills).
UI/UX Pro Max is identified by CLI 2.15.0. Other fetched default-branch skills
have local content hashes, not verified Git revision identifiers. The Pro Max
bundle also installed adjacent design skills; these are not claimed as applied.

The actual two design-system searches returned an unsuitable marketing-layout
recommendation; it was rejected, not presented as a verified terminal blueprint.
See `B2_5_DESIGN_SYSTEM.md` for the explicit manual product-design decision.

Motion 14.6.0 is the only added animation system (its transitive framer-motion
dependency is normal). No Motion+, GSAP, paid subscription, framework migration
or proprietary Groww assets. Manrope 5.3.0 is self-hosted under OFL-1.1.

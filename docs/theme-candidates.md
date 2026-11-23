# Theme candidates · 2026-11-23

Ranked for fit with the current catalog rather than by popularity alone. Stars are from GitHub’s repository API on the date above, for the linked upstream project, not individual variants or installations. Recent star growth was not verified. These are candidates, not measured or installed ports.

| Priority | Candidate | Evidence and rationale |
|---|---|---|
| 1 | [Tokyo Night Storm](https://github.com/folke/tokyonight.nvim) | 8,279 stars, Apache-2.0. The repo already has Day but no dark Tokyo Night for its agent clients. Storm gives Day a less dark sibling than Night. Upstream ships terminal extras for comparison. |
| 2 | [Ayu Light + Mirage](https://github.com/ayu-theme/ayu-colors) | 863 stars on the MIT canonical palette, established in 2016. Upstream publishes named colors for Light, Mirage and Dark, including UI and syntax roles. Light and the blue-gray Mirage add a coherent pair; measure yellow/orange text on Light before porting Dark as well. |
| 3 | [Dayfox + Duskfox](https://github.com/EdenEast/nightfox.nvim) | 4,104 stars, MIT. Two named variants from a single upstream with documented palettes. Start with Dayfox for light-mode coverage; compare Duskfox against existing Catppuccin variants before adding another pastel dark. |
| 4 | [Sonokai](https://github.com/sainnhe/sonokai) | 1,950 stars, MIT. Upstream explicitly targets vivid, high-contrast Monokai-inspired colors. Try the default style for a more saturated dark option. Verify terminal status and diff colors independently of upstream syntax contrast. |
| Watch | [Vague](https://github.com/vague-theme/vague.nvim) | 1,215 stars; MIT; project created July 2024. A newer candidate, not a verified growth leader. Upstream explicitly aims for low contrast. Check muted text and borders first; if contrast repairs erase its character, skip it. |

[Dracula](https://github.com/dracula/dracula-theme) is a recognition-first alternative (23,615 stars on the umbrella project, MIT). It fills a gap in the agent clients but not in Herdr, where Dracula already ships. For any candidate, check per-target built-ins and aliases, preserve upstream attribution, and compare body text, muted metadata, status colors and selected rows on their actual backgrounds before accepting a port.

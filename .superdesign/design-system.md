# Borrow in 10 — product design system

## Product and use

Borrow in 10 is a mobile-first, resident-only tool for lending useful household items inside one apartment building. A borrower finds a specific item, asks its lender, and gets a ten-minute response window. Once accepted, both neighbours see each other's flat numbers. The product should feel calm, practical, local, and trustworthy. Primary viewport is 390px wide.

## Brand tokens

- Green `#0F3D33` is the brand and primary action color.
- Mint `#EAF3EE` is the quiet background and availability surface.
- Amber `#FFB000` highlights the countdown, attention, and small action details.
- Ink `#0F2B26`, muted `#48635C`, and muted-on-green `#B9D3C9` support readable hierarchy.
- Use Bricolage Grotesque 400/600/800. No other font families.

## Layout direction

Keep the single-column mobile structure. Make navigation immediately understandable and persistent, with bottom links for Find, Requests, and My shelf. Reduce card-on-card grouping: prefer open page background, section titles, aligned rows, fine separators, and selective mint or amber accents. Use one strong green region for brand identity or the active navigation state; avoid surrounding every section with a white rounded panel. Main buttons and controls stay at least 44px tall.

## Signature interactions

The active request uses a large circular 10-minute countdown, with the exact remaining time in the center and a clear waiting label. The progress ring uses amber against mint. Flat numbers remain hidden until a successful match. Acceptance remains a decisive green button. Request sections should communicate waiting, matched, expired/retry, handover, and return states without introducing dense dashboard chrome.

## Accessibility and motion

Keep WCAG-friendly contrast, semantic headings and labels, visible amber keyboard focus, controls at least 44px high, non-color state cues, and reduced motion support. SVG icons only; do not use emoji. Avoid noisy animation.

## Visual direction constraints

Clean and attractive, easy to scan one-handed, and clearly navigable. Distinguish sections with typography, spacing, alignment, small labels, rules, and subtle background changes instead of adding more boxes. Do not invent new palettes, fonts, gradients, stock photography, or decorative illustrations. Preserve real Borrow in 10 identity and the calm neighbourly character.

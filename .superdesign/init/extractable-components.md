# Reusable UI pieces

## BrandHeader
- Source: `templates/community/home.html`, `templates/community/join.html`
- Category: layout
- Description: Deep green brand masthead with the wordmark; on home it also carries the resident identity.
- Extractable props: `displayName` (string, default empty), `homeHref` (string, default `/`)
- Hardcoded: Bricolage Grotesque wordmark, inline house SVG, green/amber brand colors.

## ItemRow
- Source: `templates/community/home.html`
- Category: basic
- Description: Household item, category, lender identity, and request action in a horizontal row.
- Extractable props: `itemName` (string, default `Hand drill`), `category` (string, default `Home`), `ownerName` (string, default `Neighbour`), `requestHref` (string, default `#`)
- Hardcoded: house SVG, spacing, radius, type styles.

## RequestStatus
- Source: `templates/community/request_status.html`
- Category: basic
- Description: Waiting state with signature 10-minute circular countdown; matched state reveals flats.
- Extractable props: `status` (string, default `pending`), `itemName` (string, default `Shared item`), `deadline` (string, default empty)
- Hardcoded: ring SVG, amber progress, green ink, typography, 10-minute default.

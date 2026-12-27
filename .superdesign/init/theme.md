# Theme tokens (compact summary)

- Colors: brand green `#0F3D33`; mint `#EAF3EE`; amber `#FFB000`; ink `#0F2B26`; muted `#48635C`; muted on green `#B9D3C9`; page `#F5F7F3`; white `#FFFFFF`.
- Font: Bricolage Grotesque 400 / 600 / 800 with Trebuchet fallback.
- Type: large home heading 37px / 800; section headings 19px / 800; item name 15px / 800; body 12–15px.
- Radius: brand masthead 36px; item/request row 22px; buttons 20px; inputs 13–14px.
- Spacing: 8, 11, 14, 18, 22, 27px page rhythm; 14px page gutter.
- Shadows: light green 8px / 26px diffuse on the join form; most content surfaces are border separated.
- Breakpoint: 560px desktop shell adjustment; mobile-first max shell width 520px.
- Interactions: amber focus ring; 44px minimum controls; `prefers-reduced-motion` reduces motion.

## Source tokens from `static/css/app.css`

```css
:root {
  color-scheme: light;
  --green: #0F3D33;
  --mint: #EAF3EE;
  --amber: #FFB000;
  --ink: #0F2B26;
  --muted: #48635C;
  --muted-on-green: #B9D3C9;
  --white: #fff;
  font-family: "Bricolage Grotesque", "Trebuchet MS", sans-serif;
  font-synthesis: none;
  text-rendering: optimizeLegibility;
}
```

The complete style source is `static/css/app.css` and should be passed directly as a design context file.

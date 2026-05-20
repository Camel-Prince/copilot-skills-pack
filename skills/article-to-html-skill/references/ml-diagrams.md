# ML / AI diagram patterns

Reusable SVG patterns for ML notes (transformer / RL / distillation / tensor flow). All inline, single-file safe.

## Hard rule: SVG `<text>` cannot contain HTML

Inside `<svg>...<text>...</text>...</svg>`, **never** use `<sub>`, `<sup>`, `<b>`, `<p>`, `<br>`. The HTML5 parser will exit SVG mode and break the entire figure. Use:

```html
<!-- WRONG (breaks SVG) -->
<text>π<sub>θ</sub>(y<sub>t</sub>)</text>

<!-- RIGHT -->
<text>π<tspan baseline-shift="sub" font-size="0.75em">θ</tspan>(y<tspan baseline-shift="sub" font-size="0.75em">t</tspan>)</text>
```

## Pattern A: 3D cube to denote extra tensor dim

When two rows of objects have **different ranks** (e.g. token-ids `(B, T)` vs. logits `(B, T, |V|)`), draw token-ids as flat rectangles and logits as 3D cubes. The extra dimension is instantly readable.

Cube at center `(cx, cy)` with size 26 and depth 8:

```html
<!-- top face (parallelogram) -->
<polygon points="cx-13,cy-13   cx-5,cy-21   cx+13,cy-21   cx+5,cy-13"
         fill="#dde7ef" stroke="#6f9bb8" stroke-width="0.9"/>
<!-- right face -->
<polygon points="cx+5,cy-13   cx+13,cy-21   cx+13,cy+5   cx+5,cy+13"
         fill="#c5d5e0" stroke="#6f9bb8" stroke-width="0.9"/>
<!-- front face -->
<rect x="cx-13" y="cy-13" width="26" height="26"
      fill="#eef4f8" stroke="#6f9bb8" stroke-width="0.9"/>
<text x="cx" y="cy+30" text-anchor="middle" fill="#6f9bb8" font-size="9">idx K</text>
```

**Color palette by semantic state:**

| State | Front fill | Top fill | Right fill | Stroke | Use case |
|---|---|---|---|---|---|
| Default (prompt segment) | `#eef4f8` | `#dde7ef` | `#c5d5e0` | `#6f9bb8` (blue) | non-highlighted positions |
| Sliced / response segment | `#fbe8e0` | `#f4d2c4` | `#e8b5a0` | `#c8553d` (red) | the range you want to draw attention to |
| Discarded / dummy | `#f5f5f3` | `#ececea` | `#e0e0de` | `#b8b8b8` dashed | EOS / padding / unused |

Match the **same color** for every cube in the same semantic group, and for the slice annotation bracket below.

## Pattern B: Two-color arrow semantics

When a diagram has two different relations, give them two arrow colors with distinct markers. Examples:

- *Causality* (red `#c8553d`) — "to compute X, you need these inputs"
- *Prediction* (blue `#6f9bb8`) — "this position predicts the next token"
- *Detach / no grad* (gray dashed) — gradient does not flow through here

Marker setup (put inside one `<defs>` per SVG):

```html
<defs>
  <marker id="r-arr" viewBox="0 0 10 10" refX="9" refY="5"
          markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="#c8553d"/>
  </marker>
  <marker id="b-arr" viewBox="0 0 10 10" refX="9" refY="5"
          markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="#6f9bb8"/>
  </marker>
  <marker id="g-arr" viewBox="0 0 10 10" refX="9" refY="5"
          markerWidth="6" markerHeight="6" orient="auto">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="#a8a8a8"/>
  </marker>
</defs>
```

**Always include a small legend box** for each arrow color so the reader doesn't have to guess:

```html
<rect x="40" y="178" width="170" height="36"
      fill="#fdf2ee" stroke="#e8bdaf" stroke-width="0.8" rx="2"/>
<line x1="50" y1="195" x2="74" y2="195"
      stroke="#c8553d" stroke-width="1.4" marker-end="url(#r-arr)"/>
<text x="80" y="193" fill="#7a3a2a" font-size="10" font-weight="600">causal compute</text>
<text x="80" y="206" fill="#a37464" font-size="9">{x₁,…,x_P} → idx P</text>
```

Curved many-to-one arrows look better than straight lines for "X tokens compose into one logit":

```html
<path d="M 136 116 C 136 220, 320 230, 332 290"
      fill="none" stroke="#c8553d" stroke-width="1.3"
      marker-end="url(#r-arr)" opacity="0.85"/>
```

## Pattern C: Slice / range annotation

For tensor slicing diagrams (`[a:b]`, `[-T-1:-1]`), draw a bracket *under* the relevant cubes with the slice expression centered. Use the same color as the cubes inside the range:

```html
<!-- bracket ticks -->
<line x1="259" y1="372" x2="259" y2="378" stroke="#b88a4a" stroke-width="1.2"/>
<line x1="501" y1="372" x2="501" y2="378" stroke="#b88a4a" stroke-width="1.2"/>
<line x1="259" y1="378" x2="501" y2="378" stroke="#b88a4a" stroke-width="1.2"/>
<!-- label -->
<rect x="328" y="384" width="104" height="20" fill="#fdf6e8"
      stroke="#b88a4a" stroke-width="1" rx="2"/>
<text x="380" y="398" text-anchor="middle"
      fill="#b88a4a" font-size="10" font-weight="600">[-T-1 : -1]</text>
```

## Pattern D: Inline code snippet inside SVG

For "and this is what the corresponding Python looks like" callouts at the bottom of an SVG, use a dark band:

```html
<rect x="40" y="418" width="760" height="30" fill="#1a1a1a" rx="2"/>
<text x="56" y="438" fill="#e8e6e1" font-size="11">
  <tspan fill="#a8a8a8"># response 段 logits</tspan>
  <tspan dx="14" fill="#f0eada">logits_y = logits[:, -T-1 : -1, :]</tspan>
  <tspan dx="14" fill="#a8a8a8"># shape (B, T, |V|)</tspan>
</text>
```

## Pattern E: Section divider in horizontal token row

For a prompt | response split inside a single horizontal row:

```html
<line x1="306" y1="80" x2="306" y2="122"
      stroke="#b88a4a" stroke-width="1.2" stroke-dasharray="3 2"/>
<text x="306" y="74" fill="#b88a4a" font-size="9"
      text-anchor="middle" letter-spacing="0.05em">PROMPT │ RESPONSE</text>
```

## Pattern F: Three-stage pipeline (vertical)

For "Stage ① → Stage ② → Stage ③" data flow (e.g. rollout → forward → loss), use full-width colored bands stacked vertically, with sub-boxes inside for branches (student / teacher). Color convention:

- Stage 1 (sampling / rollout): blue `#eef4f8` bg, `#6f9bb8` stroke
- Stage 2 (compute): warm `#f5ecdc` bg, `#b88a4a` stroke  
- Stage 3 (loss / aggregate): olive `#ecede5` bg, `#6b7560` stroke

Arrows between bands carry the **data shape** as text label (e.g. `(B, T)`, `(B, T, |V|)`).

## Equation typography

Outside SVG, math expressions should sit in a `.equation` div with Times-family serif font:

```css
.equation code {
  font-family: "Times New Roman", "Times", "Nimbus Roman",
               "Source Han Serif SC", "Songti SC", serif;
  font-size: 16px;
  line-height: 1.9;
  white-space: pre;
}
.equation code sub, .equation code sup { font-size: 0.72em; }
```

`<sub>` / `<sup>` inside `<code>` are fine — the SVG-foreign-content rule does NOT apply outside `<svg>`.

## Pre-flight checklist for ML diagrams

Before considering a figure done:

1. [ ] No `<sub>` / `<sup>` / `<b>` inside any SVG `<text>` (greppable: `grep -E '<text[^>]*>[^<]*<(sub|sup|b|br|p)>' file.html`)
2. [ ] Every arrow color has a legend
3. [ ] Different tensor ranks → different shapes (flat vs. 3D cube)
4. [ ] Sliced range and its bracket annotation use the same color
5. [ ] Discarded positions clearly faded (dashed stroke + gray)
6. [ ] Row labels (left margin) and legend boxes don't collide with any cube
7. [ ] Screenshot the figure and verify visually; do not rely on the source alone

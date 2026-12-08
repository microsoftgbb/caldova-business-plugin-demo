---
name: Caldova Sales assistant
description: "A calm conversation that follows the system theme, beside an always-night constellation rail that shows the Caldova Sales plugin's context at work."
colors:
  bg: "#eef0f4"
  surface: "#ffffff"
  surface-2: "#f3f5f8"
  ink: "#0d1220"
  ink-2: "#353f54"
  ink-3: "#586377"
  line: "#e0e4eb"
  line-strong: "#c3cad6"
  primary: "#0d1220"
  on-primary: "#ffffff"
  focus: "#3358d4"
  work: "#2c56c6"
  work-soft: "#e8eeff"
  web: "#8f5a12"
  web-soft: "#fff0d6"
  foundry: "#6d3fd1"
  foundry-soft: "#efe9fe"
  fabric: "#08796b"
  fabric-soft: "#e1f4ef"
  ok: "#1d6b40"
  ok-soft: "#e4f3ea"
  attention: "#8a4a00"
  attention-soft: "#fff4e3"
  attention-line: "#efcb92"
  danger: "#b42318"
  danger-soft: "#fef2f1"
  danger-line: "#f4c0ba"
  bg-dark: "#0a0e16"
  surface-dark: "#111722"
  surface-2-dark: "#171e2b"
  ink-dark: "#e9eef6"
  ink-2-dark: "#b9c3d4"
  ink-3-dark: "#8f9bb1"
  line-dark: "#222b3a"
  line-strong-dark: "#354155"
  primary-dark: "#e9eef6"
  on-primary-dark: "#0a0e16"
  focus-dark: "#8fb0ff"
  work-dark: "#9dbaff"
  work-soft-dark: "#1d3155"
  web-dark: "#ffd18a"
  web-soft-dark: "#3d3324"
  foundry-dark: "#c9adff"
  foundry-soft-dark: "#2e2550"
  fabric-dark: "#58e3c3"
  fabric-soft-dark: "#12403e"
  ok-dark: "#7fd8a4"
  ok-soft-dark: "#14301f"
  attention-dark: "#ffc879"
  attention-soft-dark: "#33281a"
  attention-line-dark: "#6b5330"
  danger-dark: "#ff9a90"
  danger-soft-dark: "#361c1b"
  danger-line-dark: "#6e3431"
  night-0: "#03050b"
  night-1: "#0a1124"
  night-ink: "#edf1f8"
  night-ink-2: "#a9b6cd"
  night-line: "rgb(169 188 224 / 0.16)"
  glow-plugin: "#ffe9c2"
  glow-skill: "#b9a1ff"
  glow-work: "#7fa8ff"
  glow-web: "#ffc46b"
typography:
  display: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "2.5rem", fontWeight: 700, lineHeight: 1.06, letterSpacing: "-0.035em" }
  headline: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "1.625rem", fontWeight: 700, lineHeight: 1.18, letterSpacing: "-0.025em" }
  prompt: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "1.125rem", fontWeight: 400, lineHeight: 1.5 }
  title: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "1.0625rem", fontWeight: 700, lineHeight: 1.55, letterSpacing: "-0.015em" }
  body: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "1rem", fontWeight: 400, lineHeight: 1.65 }
  body-small: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.875rem", fontWeight: 400, lineHeight: 1.55 }
  label: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.875rem", fontWeight: 600, lineHeight: 1.2 }
  meta: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.8125rem", fontWeight: 400, lineHeight: 1.55 }
  micro: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.75rem", fontWeight: 600, lineHeight: 1.55 }
  rail-label: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.8125rem", fontWeight: 600, lineHeight: 1.55, letterSpacing: "0.01em" }
  marker: { fontFamily: "'Schibsted Grotesk Variable', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif", fontSize: "0.6875rem", fontWeight: 700, lineHeight: 1.6, letterSpacing: "0.01em" }
  mono: { fontFamily: "'JetBrains Mono Variable', ui-monospace, 'Cascadia Code', 'SF Mono', Menlo, Consolas, monospace", fontSize: "0.75rem", fontWeight: 400, lineHeight: 1.55 }
rounded:
  marker: "6px"
  control: "10px"
  control-large: "12px"
  notice: "14px"
  card: "18px"
  rail-band: "20px"
  rail: "24px"
  pill: "999px"
spacing:
  2xs: "4px"
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  card-inset: "22px"
  rail-inset: "26px"
  gutter: "40px"
  section: "44px"
  exchange: "48px"
components:
  top-bar: { backgroundColor: "{colors.bg}", textColor: "{colors.ink}", typography: "{typography.title}", padding: "0 28px", height: "64px" }
  mode-badge: { backgroundColor: "{colors.attention-soft}", textColor: "{colors.attention}", typography: "{typography.micro}", rounded: "{rounded.pill}", padding: "2px 10px" }
  button-primary: { backgroundColor: "{colors.primary}", textColor: "{colors.on-primary}", typography: "{typography.label}", rounded: "{rounded.control}", padding: "0 16px", height: "38px" }
  button-secondary: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}", typography: "{typography.label}", rounded: "{rounded.control}", padding: "0 16px", height: "38px" }
  button-secondary-hover: { backgroundColor: "{colors.surface-2}" }
  button-quiet: { textColor: "{colors.ink-2}", typography: "{typography.label}", padding: "0 8px", height: "28px" }
  button-quiet-hover: { textColor: "{colors.ink}" }
  button-ask: { backgroundColor: "{colors.primary}", textColor: "{colors.on-primary}", rounded: "{rounded.control-large}", padding: "0 20px", height: "42px" }
  prompt-dock: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}", typography: "{typography.prompt}", rounded: "{rounded.card}", padding: "18px 20px 4px" }
  segmented-track: { backgroundColor: "{colors.surface-2}", rounded: "{rounded.pill}", padding: "3px" }
  segmented-option: { textColor: "{colors.ink-3}", typography: "{typography.label}", rounded: "{rounded.pill}", padding: "7px 14px" }
  segmented-option-selected: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}" }
  sample-chip: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}", rounded: "{rounded.pill}", padding: "7px 14px", height: "36px" }
  sample-chip-hover: { backgroundColor: "{colors.surface-2}" }
  cite-work: { backgroundColor: "{colors.work-soft}", textColor: "{colors.work}", typography: "{typography.marker}", rounded: "{rounded.marker}", padding: "0 6px", height: "20px" }
  cite-web: { backgroundColor: "{colors.web-soft}", textColor: "{colors.web}", typography: "{typography.marker}", rounded: "{rounded.marker}", padding: "0 6px", height: "20px" }
  cite-foundry: { backgroundColor: "{colors.foundry-soft}", textColor: "{colors.foundry}", typography: "{typography.marker}", rounded: "{rounded.marker}", padding: "0 6px", height: "20px" }
  cite-fabric: { backgroundColor: "{colors.fabric-soft}", textColor: "{colors.fabric}", typography: "{typography.marker}", rounded: "{rounded.marker}", padding: "0 6px", height: "20px" }
  iq-badge-work: { backgroundColor: "{colors.work-soft}", textColor: "{colors.work}", rounded: "{rounded.pill}", padding: "1px 8px" }
  iq-badge-web: { backgroundColor: "{colors.web-soft}", textColor: "{colors.web}", rounded: "{rounded.pill}", padding: "1px 8px" }
  iq-badge-skill: { backgroundColor: "{colors.foundry-soft}", textColor: "{colors.foundry}", rounded: "{rounded.pill}", padding: "1px 8px" }
  status-pill: { backgroundColor: "{colors.surface-2}", textColor: "{colors.ink-2}", typography: "{typography.micro}", rounded: "{rounded.pill}", padding: "2px 10px" }
  status-pill-answered: { backgroundColor: "{colors.ok-soft}", textColor: "{colors.ok}" }
  status-pill-needs-consent: { backgroundColor: "{colors.attention-soft}", textColor: "{colors.attention}" }
  status-pill-failed: { backgroundColor: "{colors.danger-soft}", textColor: "{colors.danger}" }
  thread-card: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}", rounded: "{rounded.card}", padding: "18px 22px 20px" }
  notice: { backgroundColor: "{colors.surface-2}", textColor: "{colors.ink}", rounded: "{rounded.notice}", padding: "14px 16px" }
  notice-consent: { backgroundColor: "{colors.attention-soft}" }
  notice-error: { backgroundColor: "{colors.danger-soft}", textColor: "{colors.danger}" }
  input-text: { backgroundColor: "{colors.surface}", textColor: "{colors.ink}", rounded: "{rounded.control}", padding: "0 12px", height: "38px" }
  rail: { backgroundColor: "{colors.night-1}", textColor: "{colors.night-ink}", rounded: "{rounded.rail}", padding: "22px 26px" }
  rail-pip: { backgroundColor: "{colors.bg}", padding: "8px 12px 10px" }
  rail-pip-pill: { backgroundColor: "{colors.night-1}", textColor: "{colors.night-ink}", rounded: "{rounded.pill}", padding: "7px 14px" }
---

# Design System: Caldova Sales assistant

## Overview

**Creative North Star: "Instrument Night"**

A working column for the presenter beside an observatory rail. The column follows the system's light or dark setting and stays quiet: ink on cool neutrals, one grotesk family, hairlines and two soft shadows. The rail is always night. In it, the Caldova Sales business plugin is a live three.js constellation (the plugin at the core, four skills on the inner orbit, four Work IQ sources on the middle one, the public web outside) that lights up as the agent's tool calls arrive. Waiting is something to watch rather than a spinner to stare at: the rail shows the context doing the work, and the page's own waiting mark stays small.

Colour is evidence, not decoration. The source hues (violet skills, cobalt Work IQ, amber Web IQ, the plugin's warm starlight) are the only saturated colours, and each appears wherever its source does: a star on the rail, a dot and badge in the tool timeline, a chip in the cited answer. Any claim can be traced from chip to timeline row to star.

Product truth lives in `PRODUCT.md`; this file records only its visual consequences. Two of its principles bind the visuals: the demo has to read on whatever screen is in the room (large question type, rail lettering that steps up in a wide rail, motion kept scarce on the page so the rail's motion reads as meaning), and mode is always labelled (the mock-mode badge never leaves the screen).

**Key Characteristics:**
- Two worlds side by side: a conversation that follows the system theme, and a rail that is always night; on narrow screens a band pinned under the top bar carries its caption and tally in a night pill during runs.
- Source hues carry meaning everywhere; chrome is ink on neutral.
- One sans family; mono only for machine text.
- Tonal surfaces, hairlines and two ambient shadows; only the night goes deep.
- One authored motion moment, the answer unveil, plus the live constellation; reduced motion gets still frames.
- Same-origin everything: the CSP admits no inline styles, external fonts or remote images.

## Colors

Cool neutrals in two themes, plus four source hues that each speak in three voices: a page hue for text, a `-soft` wash behind it, and a night glow on the rail. Keys ending `-dark` are the `prefers-color-scheme: dark` values of the same custom property; `night-*` and `glow-*` never change with the theme.

### Primary
- **Instrument Ink** (`primary`): the only filled button colour (Ask, Sign in, Authorize, the skip link). It equals `ink` and inverts in the dark theme; hover mixes 16% `focus` into it.
- **Focus Blue** (`focus`): 2px focus rings at a 2px offset, the prompt dock's focus border and its 16% halo. The one saturated colour that is not a source, and never a fill.

### Secondary
- **Work IQ Cobalt** (`work`, `work-soft`; rail `glow-work`): W citations, Work IQ dots and badges, the Working dot, the waiting mark's mote, the busy caption beacon and the rail's central haze (16%).
- **Web IQ Amber** (`web`, `web-soft`; rail `glow-web`): Web citations, public-web dots and badges, warning captions on the rail. The page amber is darkened for text contrast; the glow stays bright.
- **Skill Violet** (`foundry`, `foundry-soft`; rail `glow-skill`): the plugin's skills in the timeline, the logo and the with-IQ mark. The same token colours the dormant Foundry IQ marker (F).
- **Plugin Starlight** (`glow-plugin`): the core star, shockwaves, the answer-ready caption and the rail's warm inner haze (12%). On the page the plugin's core is drawn in `ink`.
- **Fabric Teal** (`fabric`, `fabric-soft`): reserved for the Fabric IQ marker (D), which this agent no longer cites; kept so older answers still render.

### Tertiary
- **Done Green** (`ok`, `ok-soft`): the Answered pill; the dot for tools with no known source.
- **Consent Amber** (`attention`, `attention-soft`, `attention-line`): the Needs consent pill and notice, the mode badge.
- **Failure Red** (`danger`, `danger-soft`, `danger-line`): the Not answered pill, error notices, tool errors, a failed call's marker.

### Neutral
- **Cool Paper** (`bg`): the page; the top bar and the pinned band are 84% of it over a blur.
- **Card White** (`surface`): cards, the prompt dock, chips, secondary buttons, the segmented thumb.
- **Recess Grey** (`surface-2`): hovered rows, the segmented track, payload blocks, notices, count pills, inline code.
- **Ink ramp** (`ink`, `ink-2`, `ink-3`): headings and answers; secondary text and tool names; hints, meta and placeholders. Each clears 4.5:1 on every page surface in both themes.
- **Hairlines** (`line`, `line-strong`): card borders and dividers; field, dock and secondary-button borders, and the timeline trace.
- **Observatory Navy to Deep Night** (`night-1` to `night-0`): the rail's sky and the pinned pill. `night-ink` for its titles and counts, `night-ink-2` for labels and text (about 5:1 even at the bright centre), `night-line` for its dividers and the flat orbits.

### Named Rules
**The Colour Means a Source Rule.** Saturated hue is spent on sources: stars, timeline dots and badges, citation chips, the logo's satellites. Beyond that it marks only live state, borrowing a source hue to do so: blue for working (the Working dot, the waiting mote, the busy beacon), starlight for done and amber for warnings on the rail. Buttons, links, headings and backgrounds stay ink and neutral; page status hues stay inside pills and notices.

**The Always-Night Rule.** The rail and the pinned pill are night in both themes. Their light is mixed only from `night-*` and `glow-*` (borders are white at 6 to 8%, shadows and the label halo come from `night-0`), never from page tokens.

**The Soft-Fill Pair Rule.** A source or status marker with text is its `-soft` wash with the full hue as text, never a saturated fill with white text, and never colour alone: chips carry the IQ name in their title, and Sources repeats it as hidden text.

## Typography

**Display Font:** Schibsted Grotesk Variable (with system-ui, Segoe UI, Roboto, Helvetica Neue, Arial)
**Body Font:** Schibsted Grotesk Variable
**Label/Mono Font:** JetBrains Mono Variable (with ui-monospace, Cascadia Code, SF Mono, Menlo, Consolas)

**Character:** A sturdy news grotesk with optical sizing carries everything from the 40px composer label to 11px citation markers, its variable weight axis (500, 600, 650, 700) doing the work of hierarchy. The mono face marks text a machine wrote. Both are self-hosted through `@fontsource-variable` (`wght.css`, imported in `main.tsx`).

### Hierarchy
- **Display** (`display`): the composer label, max 22ch, balanced; 1.875rem on phones.
- **Headline** (`headline`): each exchange's question, max 34ch; 1.375rem on phones.
- **Title** (`title`): the product name in the top bar and the rail's title (at -0.01em). Thread titles use 1rem at 700.
- **Prompt** (`prompt`): the question field; 1rem on phones.
- **Body** (`body`): answers, max 70ch, paragraphs and lists spaced 0.8em.
- **Body small** (`body-small`): hints (max 75ch), tool rows, Sources and Steps, the running line.
- **Label** (`label`): buttons and segmented options; Ask steps up to 0.9375rem. Disclosure summaries and inline emphasis use 650.
- **Meta** (`meta`): footer, thread detail, tool state, legend, character count, the rail's intro. Section labels such as "Sample questions" are this size at 600 in `ink-3`.
- **Micro** (`micro`): pills, badges, and the node labels and tally names of a rail narrower than 380px; IQ badges use 650, the meta line 400.
- **Rail label** (`rail-label`): constellation labels in a rail at least 380px wide; tally names take the same size untracked. The core's label is 0.9375rem at 700 there (0.875rem in a narrower rail).
- **Marker** (`marker`): citation chips, in the sans.
- **Mono** (`mono`): Query and Response payloads; tool names at 0.8125rem, IDs at 0.6875rem, inline code at 0.875em.

### Named Rules
**The One Family Rule.** Schibsted Grotesk sets all prose, headings, labels and citation markers. JetBrains Mono is only for machine text: tool names, Query and Response payloads, response and conversation IDs, inline code.

**The Tight Top Rule.** Negative tracking only at 17px and above, growing with size (-0.01em on the rail title to -0.035em on the composer label); citation markers and node labels take +0.01em. Nothing is uppercased or tracked out.

**The Tabular Figures Rule.** Every number that ticks or compares (character count, timers, durations, the meta line, the rail's tally, the pinned strip's counts) is set in `tabular-nums`.

**The Room-Scale Rule.** The rail's lettering follows the rail's own width through a container query, not the viewport: at 380px and wider it steps up (labels and tally names to 0.8125rem, the core to 0.9375rem) and labels on the far side of the orbit fade by at most 30%, against 55% in a narrower rail, so the constellation reads across a room.

## Layout

A two-column workspace under a 64px sticky top bar (`--topbar`). Spacing is literal rather than tokenised, and mostly even: 4 to 8px inside components, 12 to 16px between controls, 22px card insets, 26px rail insets, 40 to 48px between page sections.

- **Wide (960px and up):** the conversation takes `minmax(0, 1fr)`; the rail column is `clamp(320px, 33vw, 600px)`, sticky 16px below the top bar, as tall as the viewport less the top bar and 32px, with 16px margins except on its left.
- **Below 960px:** the rail becomes a band above the conversation (`order: -1`), `clamp(340px, 54vh, 460px)` tall, with 14px 16px 0 margins; once its caption scrolls under the top bar during a with-IQ run, the pinned strip takes over.
- **Phones (640px and below):** a 344px band with a 20px radius and 12px margins; the rail's intro hides and only the core and lit nodes keep labels; the mode badge stacks under the title; the segmented control takes the full width; page padding becomes 26px 16px 32px and section gaps 32px.
- **Conversation column:** max 1000px, centred, padded 44px 40px 40px, 44px between composer, answers and footer, 48px between exchanges, newest first. It is an inline-size container: from 760px, Ask both sets its two threads side by side.
- **New work:** a new exchange, and each follow-up turn, scrolls to the top of the view on mount, stopping 20px below the top bar (80px below it under 960px, clearing the strip). The newest exchange keeps that room as page space below its card: a viewport less the top bar and 40px, plus the latest follow-up's offset within the exchange (`--reserve`, set when the follow-up arrives). The answer fills the room as it grows.
- **Measures:** composer label 22ch, question 34ch, answer 70ch, hints and notices 75ch, rail intro 40ch.

### Named Rules
**The Rail Stays in View Rule.** The rail is never hidden or collapsed: sticky beside the answers from 960px, a band above them on narrower screens, with the pinned strip carrying its caption and tally while a run is under way.

**The New Work Comes Up Rule.** A new question or follow-up is brought to the top of the view so its timeline and answer play on screen: smoothly, or instantly under reduced motion, and focus never moves.

## Elevation & Depth

Shallow on the page, deep on the rail. Page depth is tonal (`bg`, then `surface`, with `surface-2` recesses) plus 1px hairlines and two ambient shadows defined per theme. The rail is the one deep object: a vertical night gradient, a cobalt haze and a warm core haze, film grain and a long drop shadow. The grain is a desaturated inline-SVG `feTurbulence` tile at 6% opacity with a `screen` blend, which lifts grey grain off the near-black; an `overlay` blend would leave the dark fill unchanged.

### Shadow Vocabulary
- **Rest** (`--shadow-1`: `0 1px 2px rgb(13 18 32 / 0.06)`; dark `0 1px 2px rgb(0 0 0 / 0.4)`): sample chips.
- **Lifted** (`--shadow-2`: `0 1px 2px rgb(13 18 32 / 0.05), 0 14px 36px -18px rgb(13 18 32 / 0.22)`; dark `0 1px 2px rgb(0 0 0 / 0.35), 0 18px 40px -20px rgb(0 0 0 / 0.75)`): the prompt dock and thread cards.
- **Focus halo** (`0 0 0 4px` of `focus` at 16%, over Lifted): the dock while its field has focus.
- **Night drop** (`0 30px 60px -36px rgb(3 5 11 / 0.8)`): the rail only.
- **Strip drop** (`0 10px 24px -16px rgb(3 5 11 / 0.7)`): the pinned pill.

### Named Rules
**The Shallow Page Rule.** No page surface rises above Lifted; anything deeper is night: the rail and the pinned pill.

**The Functional Frost Rule.** Backdrop blur (`saturate(1.4) blur(14px)` over 84% `bg`, with a hairline below) belongs only to the sticky top bar and the pinned band that extends it during narrow-screen runs, there to keep answers legible as they scroll beneath. No glass as decoration.

## Shapes

Soft radii nested by container size: 6px citation chips; 10px controls, fields, tool rows and payload blocks; 12px Ask; 14px notices; 18px prompt dock and thread cards (the field inside the dock takes 18px 18px 0 0); 24px rail, 20px as a phone band. Pills (999px) mark choices and states: the segmented control, sample chips, badges, status and count pills, and the pinned pill. Disclosure chevrons are two 1.5px borders of a 6px square, turning from -45° to 45° when open.

### Named Rules
**The Round Dot Rule.** Sources and live states are round dots: stars, timeline dots, tally and caption dots, the logo's satellites. A failed call loses its roundness and becomes a 2px-radius square in `danger`.

## Components

### Buttons
- **Shape:** gently rounded (10px), 38px tall, `label` type, an 8px gap for an icon.
- **Primary:** `primary` fill and border, `on-primary` text; hover mixes 16% `focus` into the fill.
- **Secondary:** `surface` with a `line-strong` border; hover `surface-2` with an `ink-3` border.
- **Quiet:** transparent, underlined `ink-2` text, 28px tall (Stop); hover `ink`.
- **Ask:** primary at 42px, 12px radius, 0.9375rem, followed by a "→" that slides 3px right on hover.
- **States:** colours ease over 0.15s; press scales to 0.98; disabled is 45% opacity with a not-allowed cursor.

### Prompt dock
The signature input: the question field and its controls in one lifted card (`surface`, 1px `line-strong`, 18px radius, Lifted). The textarea is borderless and transparent (min 6.25rem); focus shows on the dock (`focus` border plus halo), not on the field. The bar beneath holds the segmented control, a tabular character count in `ink-3`, and Ask at the lower right.

### Segmented control
A pill track (`surface-2`, 1px `line`, 3px padding) of three equal options: With IQ, Without IQ, Ask both. A `surface` thumb with a hairline ring slides to the checked option over 0.32s on `--ease-out`; options are `ink-3`, the checked one `ink`. Native radios sit invisibly on top, and the focus ring draws on the option.

### Chips
- **Sample chips:** pills on `surface` with a 1px `line` border and the Rest shadow, weight 500, 36px tall; hover `surface-2` and `line-strong`. An optional note rides inside as a small `work-soft` pill.
- **Citation chips:** 20px tall, 6px radius, `marker` type, the soft-fill pair of their IQ. In answers they are buttons: hover adds a `currentColor` border and a 3px halo at 18%, and a click opens Sources focused on the cited line. A run of chips and the punctuation after it is held on one line (`white-space: nowrap`), so a full stop never wraps alone. The legend under the composer pairs each marker with its IQ name.
- **Badges and pills:** 12px pills. IQ badges use soft-fill pairs (skills in violet, unknown servers neutral); status pills use `surface-2` with `ink-2`, or a status trio; the Working pill leads with a 7px `work` dot that breathes (1.4s).

### Cards / Containers
- **Thread card:** `surface`, 1px `line`, 18px radius, Lifted shadow, content clipped. The header (16px 22px, over a hairline) holds the title, detail and status pill; the with-IQ title is prefixed by a 14px drawn plugin mark (an `ink` core with cobalt and violet satellites). Turns (18px 22px 20px) are divided by hairlines; a follow-up form closes the card.
- **Notice:** 14px radius, 1px `line-strong`, `surface-2`, 14px 16px, actions 12px below; consent and error notices swap in the attention and danger trios.

### Inputs / Fields
1px `line-strong` border, 10px radius, `surface`, `ink` text, `ink-3` placeholder; focus turns the border `focus`. The follow-up field is 38px at 0.9375rem beside a secondary button. The border alone is under 3:1 against `surface` (1.65:1), so a new field needs a second cue as well, such as a visible label or the dock's shadow.

### Navigation
The top bar is the only navigation: the 30px orbit logo (an `ink-3` ellipse tilted -24°, an `ink` core, violet, cobalt and amber satellites), the product name in `title`, the mode badge when it applies (on phones it stacks under the title at 0.6875rem, truncating with an ellipsis, rather than leaving the screen), and the account (name in `ink-2`; Sign out as secondary, Sign in as primary). A skip link drops in at the top left on focus.

### Tool timeline
The signature record of each turn: one stop per tool call or skill, threaded on a 1px `line-strong` trace. Each stop is a grid of a 9px source dot (cobalt, amber, violet, else `ok`) cut out of the trace by a 3px `surface` ring, the IQ badge, the mono tool name, and the state with its duration. A running call shows an 11px spinning ring; a failed one the `danger` square. Rows take `surface-2` on hover or focus and light their star on the rail. Query and Response open as disclosures into `surface-2` payload blocks (max 22rem, scrolling). New stops slide in 6px over 0.28s. While the agent works with no tool running, a waiting mark sits beside the elapsed time: an 18px ring with an `ink` core and a `work` mote orbiting every 1.1s.

### Answer
`body` type with chips inline, then Sources and Steps as disclosures with count pills; Sources rows are focus targets for their chips. A meta line follows in `micro` at 400: response and conversation IDs in mono, and the duration. The answer unveils once, top-down, as the rail draws its sources home: a clip driven by the registered `--reveal` property, from 20% opacity and a 3px blur, over 0.75s on `--ease-out`. At rest the clip sits 8px outside the answer so focus rings and chip halos at its edges still show.

### Constellation rail
A three.js scene on a transparent canvas over the rail's CSS sky, with HTML labels positioned each frame.
- **Map:** the plugin core; skills on orbit 1 (radius 1.18); Mail, Meetings, Documents and People on orbit 2 (2.02); Public web on orbit 3 (2.86). Orbits are lines in `night-line`'s hue (`#a9bce0`) at 20, 15 and 10% opacity; 1,100 dust motes twinkle in the plane and a sparse sky, brighter while running.
- **Stars:** additive point sprites in their group's glow (sizes: core 58, Work IQ 38, skills 34, web 32), with a white-hot centre, a halo and an intensity ring. Intensity rests at 0.3 untouched and 0.58 once used; the core sits at 0.46 idle and 0.66 running; a running call holds its star at full, hover at 0.95.
- **Events:** a running call flares its star; a finished call sends a comet (24 trailing points) along an arc into the core, which flares on arrival; a failed call's comet is `#ff8a7a`. Discover sends plugin and Work IQ shockwaves across the plane. An answer sends every used source home, then the core flares and a plugin shockwave spreads; needs-consent sends an amber ring (`#ffcf7a`).
- **Camera:** 34° field of view; elevation runs from 64° on a tall rail to 24° on a wide band, so the rail looks down on the plane and the band looks across it. Spin eases from 0.035 to 0.12 rad/s while running.
- **Labels:** `micro` in a rail narrower than 380px and `rail-label` from 380px, in `night-ink-2` with a `night-0` halo, fading with depth (to 45% in a narrow rail, 70% in a wide one); lit labels take their glow, hovered ones white, the core's is `night-ink`. They are placed in rank order (the core, the hovered label, lit ones, then the rest front to back): beside the star facing away from the core if that fits 10px inside the rail, else above or below it (nudged sideways to stay inside), else the opposite side. A label keeps its side with 2px of clearance but needs 6px to move or reappear; sizes are measured only when the rail's width changes and once fonts load.
- **Foot:** a caption at 0.9375rem 650 after a status dot (idle `night-ink-2`, busy `glow-work` with a beacon, done `glow-plugin`, warn `glow-web`), then the tally of Skills, Work IQ and Web IQ calls in 1.375rem 700 tabular figures over their names (at `rail-label` size in a wide rail) with glow dots.
- **Restraint:** renders only while on screen, pauses in hidden tabs and halves its frame rate after 3s idle; without WebGL the orbits are drawn flat as CSS ellipses with the labels on them.

### Pinned strip
The rail's stand-in on narrow screens. Below 960px, while a with-IQ run is active and the rail's caption and tally have scrolled under the top bar, a full-width band pins under the top bar in its own tint (84% `bg`, the same blur, a hairline below; 8px 12px 10px) and centres a night pill (`night-1` to `night-0`, a white 8% border, 7px 14px, the Strip drop): the caption's status dot (same tones, same beacon), the caption at 0.8125rem 650 truncating with an ellipsis, then the three tally counts in tabular figures, each after a 6px glow dot. It drops in 6px over 0.32s on `--ease-out`, shows the outcome, and leaves 4s after the answer. It is `aria-hidden`, ignores the pointer and sits one layer beneath the top bar.

### Named Rules
**The Clear Label Rule.** Constellation labels never sit on one another. Lit and hovered labels always show; an unlit label with no clear side fades out in 0.15s and returns at the usual 0.4s once the turning constellation gives it room.

**The One Unveil Rule.** The answer's unveil is the only authored entrance. Everything else on the page is brief state feedback (0.12 to 0.42s) or a loop that means live state (the Working dot, the caption beacon, spinners); the constellation carries the rest.

**The Still Frame Rule.** Under `prefers-reduced-motion: reduce`, CSS animations and transitions collapse to 0.01ms, the tool spinner becomes a still two-tone ring, new work jumps to the top of the view instead of gliding, and the constellation runs no loop: it draws one still frame per change, with no comets or shockwaves.

**The Timeline Is the Record Rule.** The canvas, its caption and the pinned strip are `aria-hidden`; every call they show also exists in the tool timeline and the turn's live announcements.

## Do's and Don'ts

### Do:
- **Do** keep everything same-origin: self-hosted `@fontsource-variable` fonts, all CSS in `index.css`, textures as `data:` URIs. Set per-frame values through the CSSOM (`element.style`, custom properties such as `--depth`, `--nudge` and `--reserve`), which the CSP allows.
- **Do** give a new source all three voices before it ships: a page hue that clears 4.5:1 on its `-soft` wash in both themes, and a night glow; then add the glow to `GROUP_COLORS` in `scene.ts`, which mirrors the `--glow-*` tokens.
- **Do** ease anything settling into place with `--ease-out` (`cubic-bezier(0.16, 1, 0.3, 1)`); keep `linear` for spinners.
- **Do** connect each timeline row to its star: hover and focus light the node.
- **Do** keep rail text in `night-ink` or `night-ink-2`; a glow colour is for a lit label or a dot.

### Don't:
- **Don't** add inline `<style>` blocks, `style` attributes in markup, CDN fonts or remote images: `style-src 'self'`, `font-src 'self'` and `img-src 'self' data:` block them.
- **Don't** set prose, headings or citation markers in mono.
- **Don't** use gradient text, uppercase or tracked eyebrows above headings, or glass as decoration. Gradients belong to the night (the rail's sky, the pinned pill) and the tiny drawn marks; blur belongs to the top bar and its pinned band.
- **Don't** colour chrome with a source hue: no Work IQ blue buttons, violet headings or amber links.
- **Don't** add a second authored animation or a decorative loop to the page.
- **Don't** hide the rail on small screens, or let the rail or the pinned pill follow the page into the light theme.
- **Don't** hide the mode badge to save space: on phones it stacks under the title, because mode is always labelled (`PRODUCT.md`).

// Visual constants shared by every explainer video, in the animation language of 3Blue1Brown's manim
// (3b1b/manim, manimlib/default_config.yml): a very dark ground, thin light strokes, the manim palette.
//
// Colours carry meaning and never change it (see STYLE.md). Each video gives the five meaning tokens
// its own names in src/videos/<key>/colors.ts:
//   C.work    BLUE_C    the main flow or process (timelines, routes, process arrows)
//   C.thread  YELLOW_D  the leitmotif, the one thing to watch (the Thread element, pins)
//   C.agent   TEAL_C    the system, tool or actor under study and what it produces
//   C.paper   GOLD_A    the source's own words (quotes, documents, transcripts)
//   C.limit   RED_C     limits, and the places where a metaphor limps
// Everything else is a neutral or scenery colour, so the meaning colours stay readable.

export const VIDEO = {width: 1920, height: 1080, fps: 30} as const;

/** The manim palette, verbatim from manimlib/default_config.yml (A = lightest, E = darkest). */
export const M = {
  BLUE_E: '#1C758A', BLUE_D: '#29ABCA', BLUE_C: '#58C4DD', BLUE_B: '#9CDCEB', BLUE_A: '#C7E9F1',
  TEAL_E: '#49A88F', TEAL_D: '#55C1A7', TEAL_C: '#5CD0B3', TEAL_B: '#76DDC0', TEAL_A: '#ACEAD7',
  GREEN_E: '#699C52', GREEN_D: '#77B05D', GREEN_C: '#83C167', GREEN_B: '#A6CF8C', GREEN_A: '#C9E2AE',
  YELLOW_E: '#E8C11C', YELLOW_D: '#F4D345', YELLOW_C: '#FFFF00', YELLOW_B: '#FFEA94', YELLOW_A: '#FFF1B6',
  GOLD_E: '#C78D46', GOLD_D: '#E1A158', GOLD_C: '#F0AC5F', GOLD_B: '#F9B775', GOLD_A: '#F7C797',
  RED_E: '#CF5044', RED_D: '#E65A4C', RED_C: '#FC6255', RED_B: '#FF8080', RED_A: '#F7A1A3',
  MAROON_E: '#94424F', MAROON_D: '#A24D61', MAROON_C: '#C55F73', MAROON_B: '#EC92AB', MAROON_A: '#ECABC1',
  PURPLE_E: '#644172', PURPLE_D: '#715582', PURPLE_C: '#9A72AC', PURPLE_B: '#B189C6', PURPLE_A: '#CAA3E8',
  GREY_E: '#222222', GREY_D: '#444444', GREY_C: '#888888', GREY_B: '#BBBBBB', GREY_A: '#DDDDDD',
  WHITE: '#FFFFFF', BLACK: '#000000', GREY_BROWN: '#736357', LIGHT_BROWN: '#CD853F', ORANGE: '#FF862F',
} as const;

export const C = {
  // grounds of the two worlds
  bg: '#101216', // the paper's real world: near-black, neutral (manimgl's own default is #333333; 3b1b films run darker)
  bgRaised: '#181B21', // a panel or window on the dark ground
  night: '#081220', // metaphor world, top of the night sky
  nightLow: '#16293F', // metaphor world, horizon at night
  sea: '#0B1A29', // metaphor world, water body

  // meaning colours (one manim colour each; never used for anything else)
  work: M.BLUE_C,
  workDim: M.BLUE_E,
  thread: M.YELLOW_D,
  threadDim: M.YELLOW_E,
  agent: M.TEAL_C,
  agentDim: M.TEAL_E,
  paper: M.GOLD_A,
  paperDim: M.GOLD_E,
  limit: M.RED_C,

  // neutrals: lines, text, figures
  ink: M.WHITE, // main strokes and text
  ink2: M.GREY_A, // secondary strokes and text
  ink3: M.GREY_B, // labels, quiet text
  mute: M.GREY_C, // ticks, guides, dotted connectors
  faint: M.GREY_D, // grids, inactive things
  ghost: '#2A2F38', // barely-there fills

  // scenery (no meaning; keep it below the meaning colours in saturation and brightness)
  moon: '#E8EEF4',
  lamp: '#E9C88A', // warm cabin light, always used dimmed
  dawn: '#6A4E5C', // horizon tint at dawn
  morning: '#2A4C6E', // sky in the morning (stays dark: the film never turns light)
  wave: '#1B354F',
  waveCrest: '#6F90AE',
  hull: '#1A222C',
  wood: '#3A3029',
  client: M.PURPLE_B, // the client tag on a project folder (not a meaning colour; only on that tag)
} as const;

/** Stroke widths in px at 1080p. manim's default stroke_width 4 renders as 0.04 units ≈ 5.4 px. */
export const STROKE = {bold: 6, regular: 4, thin: 3, hair: 2, border: 2.7} as const;

/** Fill opacity of a shape that has a light outline (manim habit: translucent body, bright edge). */
export const FILL = {body: 0.22, soft: 0.12, solid: 0.85} as const;

export const FONT_SERIF_FAMILY = 'Latin Modern Roman';
export const FONT_SANS_FAMILY = 'Plus Jakarta Sans';
export const SERIF = `'${FONT_SERIF_FAMILY}', 'CMU Serif', 'Times New Roman', serif`;
export const SANS = `'${FONT_SANS_FAMILY}', 'Helvetica Neue', Arial, sans-serif`;
/** The default family of the stage is the serif (LaTeX look). */
export const FONT = SERIF;

// Type sizes in px at 1080p. manim's Tex at font_size 48 has an em of about 65 px; terms sit near it.
// Smallest on-screen text is 30 px so it stays readable on a phone in landscape.
export const TYPE = {small: 30, label: 40, term: 58, quote: 46, display: 88, chapter: 28} as const;

/** manim defaults: Animation.run_time = 1 s, LaggedStart.lag_ratio = 0.05, DrawBorderThenFill = 2 s. */
export const RUN_TIME = {default: 1, borderFill: 2, write: 1, writeLong: 2, focus: 2} as const;
export const LAG_RATIO = {laggedStart: 0.05} as const;

// Layout of the always-present footer (chapter title, progress line, legend chips).
export const FOOTER = {textY: 1036, lineY: 1058, left: 64, right: 1856} as const;
// Content should stay inside this box so it never fights the footer.
export const SAFE = {top: 70, bottom: 990, left: 80, right: 1840} as const;

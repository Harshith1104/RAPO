# Midnight Glass design system — v1

An operational financial workspace, not a marketing page. A fixed left rail and
quiet glass command bar frame an opaque chart/data workspace. On phones the rail
becomes five-item bottom navigation, with secondary destinations in a sheet;
the order ticket opens deliberately from a reachable trading dock.

## Palette and materials

Midnight `#080D18`, data slate `#101A2A`, illuminated edge `#263347`,
teal `#64E6D0`, readable secondary text `#A0AEC0`, primary `#EEF4FF`.
The light theme uses independently selected cool whites and slate text.
Green/rose have explicit signs and status words; violet identifies research,
not model superiority. Glass is reserved for navigation and selected controls;
dialogs, charts, ledgers, price totals and warning messages stay opaque.

Manrope (self-hosted, OFL) supplies restrained geometric typography with tabular
numeric prices. Four/eight-pixel spacing; 12/16/24px surface radii distinguish
controls, data surfaces and elevated sheets. Control feedback 120ms, small
state transitions 200ms, dialog entrance 250ms. Transform and opacity only for
motion; never interpolated financial numbers or animated blur.

## Applied skill workflow

The actual installed UI/UX Pro Max database was searched for `financial trading
dark glass`, then retried with `stock trading dashboard`. Both returned an
off-target Enterprise Gateway marketing layout. No verified terminal-layout
match was found; that recommendation was rejected. This layout is an explicit
product-design choice. Its dark contrast, semantic-color and accessible
navigation guidance was retained. Focus and React rendering searches returned
applicable guidance and informed dialog focus and stable chart identity.

Glassmorphism supplies frost/edge/depth and opaque fallbacks. Micro-interaction
and accessible-animation supply cause-and-effect motion and reduced-motion
tiering. 60fps-animation informs property choices, not an unmeasured frame-rate
claim. Frontend-design informs the original compact terminal composition.
Vercel guidelines are used for the final source and browser accessibility pass.

Financial state, source isolation, B3 sockets and backend accounting remain
outside the design system's authority.

Implementation: `paper_trading/frontend/src/midnight.css` (semantic variables,
spacing, material, radius, motion and chart tokens) and `src/ui/` (shell,
primitives, market/portfolio views, research views and controlled order views).
The control outline has a separate contrast token; decorative dividers are not
mistaken for field boundaries. Eighteen selected contrast pairs passed their
applicable 4.5:1 text / 3:1 control-boundary thresholds; this is not an exhaustive
WCAG audit. See `outputs/b2_5/v1/contrast.json`.

Responsive cut points: phone below 768px, compact rail at tablet widths,
expanded rail from 1024px, relaxed workspace above 1600px. Actual Firefox
captures cover 360/390/768/1024/1280/1440/1920px. Financial numbers are never
tweened; no equity curve, intraday candle, index or live research signal is
fabricated to fill a design space.

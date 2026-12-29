# UrDash v3 specification

**Status · Draft for review**  
**Product · UrDash v3**  
**Dashboard document · Schema version 1**

## 1. Product and scope

UrDash is a single Home Assistant integration that turns a user's request into a complete,
responsive dashboard. It discovers supported readings and operations within an approved entity
scope, plans views and navigation, generates the design, and lets the user preview, revise,
publish, and restore it. The install bundles the renderer, controls, and visual assets.
Creators can publish from the UI without editing YAML or installing dashboard packages.

The same home can have a compact phone dashboard, a wall-tablet overview, and a room-focused
control surface. Users can vary layout, styling, and controls independently. Available Home
Assistant data and device capabilities determine which readings and actions can operate.
UrDash describes unmet requirements in the editor and offers native entity details where suitable.

The initial publishing surface is UrDash's Home Assistant sidebar panel. Each published
dashboard has a stable route within that panel and uses Home Assistant authentication.
Lovelace publication, portable project export, spatial floor plans, and richer data adapters
follow the initial releases. A complete v3 release must generate every card family in the eight
reference dashboards with the bundled renderer. Section 13 defines the acceptance cases.

### Users and permissions

| Role | Access |
| --- | --- |
| Home Assistant administrator | Installs and configures the integration and model provider. Uses ordinary project and entity permissions for daily operation. |
| Project owner | Creates projects, sets the entity scope, generates drafts, edits, previews, publishes, grants viewer access, restores a revision, and deletes the project. |
| Assigned viewer | Opens a published dashboard with their own Home Assistant account. Reads and controls the entities allowed by both the dashboard and their Home Assistant permissions. |

Project ownership and a route identify the project. A user's Home Assistant entity permissions
are checked separately for reads and actions. New projects are private to their owner.

## 2. User workflow

1. **Create.** Open the UrDash sidebar, name the project, describe the outcome, and approve a
   scope of entities. Search and grouping by area, device, and domain help the user select
   entities. The model receives scope only after the user starts generation.
2. **Generate.** UrDash resolves readings, controls, and views from the brief and device
   capabilities. The editor shows progress, allows cancellation, and reports unsupported items.
3. **Preview.** Inspect the full dashboard at phone, tablet, and desktop widths. Live readings
   reflect the creator's permissions. Generated controls run in simulation, with visible
   feedback that the action was simulated.
4. **Refine.** Select the whole dashboard, one view, or one component. Describe the change.
   The result becomes a new draft revision. The editor can reopen an earlier draft and show
   what changed between revisions.
5. **Publish.** Review the selected revision and its warnings. Publishing makes that revision
   available at the stable dashboard route. The owner can choose viewers and restore an
   earlier valid revision through the publication flow.

In 3.0.0-beta.1 the sidebar opens Create (創作). Project library (專案庫)
and Settings (設定) are distinct destinations. Switching between them keeps
unsent creation input in memory. Leaving Settings discards unsaved credentials.
When the endpoint origin changes, require a new key before testing or saving.
A blank name uses the beginning of the brief or a
reference-only title. Only administrators can configure and probe the service
through HA options. Example readings are illustrative. Library covers (beta.20) reuse the current
draft for its owner (otherwise the publication), and only the publication
for shared viewers. Render static banner geometry, weather or scene artwork
using the existing palette. Without illustration, combine the title initial,
primary bundled icon and project colors. Load on approach to the viewport,
cache by connection and revision, and refresh on checkout, revision,
publication or access changes. No model request, camera, uploaded photo,
entity identifiers, readings or animation are required for a cover.
The library supports search, sorting, and draft, publication and share states.
The job status may include a transient phase from the running coordinator
(reference, plan, illustrate, layout, repair, compile). Omit skipped stages
and display no synthetic percentage. See [brand guidelines](brand-guidelines.md).

On narrow screens or when the sidebar is always hidden, the standalone
panel provides a sticky UrDash title and an accessible Home Assistant menu
button. Dispatch the composed, bubbling `hass-toggle-menu` event and leave
drawer state and navigation to HA. Respect kiosk mode. Resizing must not
reset the current form or subscription. Lovelace owns its own header.

Example prompts fill the name when blank and the editable
brief. They do not approve entities or start generation. Entity search keeps
checked selections and displays the approval count. Generation shows the
reported queue or running state without inventing a completion percentage.
Cancellation and retry keep the project. The editor offers fit, phone, tablet
and desktop preview widths, with simulated controls labeled in the preview.
Project tools include refinement, history, approval, sharing, and a Home
Assistant integration settings link for administrators. At narrow widths the
workspace stacks and can jump to project tools by keyboard. The workspace
style does not apply to a published dashboard or its Lovelace card. The UrDash
workspace uses Traditional Chinese for navigation, forms, progress, and system
feedback. Reference-only generation from the workspace defaults to Traditional
Chinese when the author provides no prompt language. Saved dashboard labels and
live entity names retain their own language. Home Assistant integration forms
follow the Home Assistant language selection.

**Example.** A kitchen tablet shows the room temperature beside a lighting panel. On a phone,
the same dashboard stacks those sections with the main light switch near the top. A dimmable
light gets brightness control. A switch-only light gets power control. When a light becomes
unavailable, its control remains visible with an unavailable state. A request to move the
temperature into a secondary view preserves the lighting bindings.

## 3. System boundaries

| Component | Contract |
| --- | --- |
| Home Assistant integration | Registers the panel and authenticated WebSocket commands, stores project state, resolves entities, and enforces authorization. |
| Frontend editor | Collects the brief and entity scope, displays job progress and diagnostics, and manages preview, refinement, and publication. |
| Generation coordinator | Builds a scoped capability catalog, obtains a functional plan and dashboard document from a provider, validates the result, and persists a valid draft. |
| Capability registry | Describes supported readings and operations with typed inputs, constraints, availability, and risk policy. It maps approved operations to Home Assistant calls at runtime. |
| Dashboard renderer | Displays the same document in draft preview and published mode. It subscribes to allowed bindings and dispatches action IDs through the appropriate preview or live route. |
| Model provider | Accepts minimal context and returns structured proposals. UrDash owns prompts, validation, persistence, and device execution. |

The integration and built frontend ship together under the `urdash` domain. Home Assistant
serves the panel and static assets. The frontend uses the existing authenticated Home Assistant
connection. Published dashboards require Home Assistant and their underlying entities to be
reachable. Provider availability affects generation and refinement only.

## 4. Dashboard document

The document is declarative JSON. Every serialized document declares `schemaVersion`.
The backend validates and stores the document. The renderer supports known versions and
exposes an upgrade message for versions it cannot render.

| Field | Contract |
| --- | --- |
| `schemaVersion` | Integer. This draft specifies version `1`. |
| `title`, `defaultViewId` | Visible title and an existing view ID. |
| `views` | Ordered nonempty array of view records. Each has a stable ID, title, and a root node. The array also defines navigation order. |
| `theme` | Typed tokens for color, typography, spacing, radii, surfaces, and motion. Missing optional tokens resolve to renderer defaults. |
| `assets` | Optional map keyed by asset ID. A revision embeds vector artwork and pins immutable references to approved project or bundled images. |
| `bindings` | Named, typed data sources. Entity and adapter bindings declare an entity and field. Clock and derived bindings declare their inputs as described in section 5. |
| `actions` | Named references to entitled operations. Each has an ID, entity ID, capability operation, and typed input contract where required. The capability registry supplies execution policy. |

### Nodes and responsive layout

Every node has a stable `id` and a `type`. Containers have ordered children. A node's type
defines its required properties, optional typed style overrides, and accepted references.
Unknown fields and node types produce diagnostics. IDs are unique within their namespace.
Changing a label, placement, or token preserves that node's identity.

| Type | Required information and behavior |
| --- | --- |
| `stack` | Children laid out in order. The renderer supports vertical and horizontal arrangement and a token-based gap. |
| `grid` | Children placed in document order. The grid defines an integer column count and gap. Optional spans must fit the active column count. |
| `text` | Literal readable text, with an optional semantic heading level and style role. |
| `value` | Label and binding reference. Format using the binding's unit and the user's locale where available. |
| `button` | Accessible label and action reference. Show a pending state while an action is in flight. |
| `switch` | Accessible label, Boolean binding, and a Boolean action. The state reflects the Home Assistant entity. |
| `slider` | Accessible label, numeric binding, and a numeric action. Constrain input and step to current capability limits. |
| `select` | Accessible label, selected value binding, and enumerated action. Display choices provided by the capability registry. |
| `icon` | Fixed asset reference or a typed binding with an asset variant map. Provide a meaningful label when the artwork conveys information on its own. |

Responsive overrides are keyed by `phone`, `tablet`, and `desktop`. They change placement,
sizing, and design tokens for nodes with the same IDs. Apply the base properties first
and the active override second. Derive the profile from the renderer's container width.
The initial breakpoints are below 600 CSS pixels for phone, 600–1023 for tablet, and 1024
or wider for desktop. These are proposed defaults. Essential readings and controls have a
usable presentation in each requested profile. Visual reordering preserves a logical keyboard
and screen-reader sequence.

### Composing the reference cards

The generator builds each card from the same nodes available to every project. A room summary
can combine a photo, a temperature, a count of active lights, and a scene button. Each reading
and action retains its own binding. The same composition can become a single column on a phone.

| Node or property | Renderer contract |
| --- | --- |
| Grid placement and overlays | Support 1–16 columns, explicit row and column spans, alignment, aspect ratio, and per-profile overrides. A `layer` container paints an image or gradient first, then anchored content with edge padding. A side rail can become a top bar or bottom dock and keep the same view targets. |
| Surfaces and controls | Accept typed solid, linear-gradient, radial-gradient, or translucent backgrounds, borders, radii, and up to four inset or outer shadows with color, offset, blur, and spread. Support paired highlights and shadows, pills, circular icon buttons, segmented selectors, and switches or sliders with styled track, fill, and thumb. A vertical slider increases upward. Styling preserves the control’s role, focus indicator, touch target, keyboard input, and visible state label. |
| `image` | Reference a bundled image or an owner-approved project upload by asset ID. Support cover or contain fit, focal point, clipping, overlays, and alternative text or an explicit decorative role. Decode and validate raster uploads, bound file size and decoded dimensions, and retain assets while a restorable revision uses them. Serve private images through project access checks. A missing image keeps its space and a readable fallback. |
| `meter` | Declare numeric `bindingId`, finite `min < max`, and a shape of `bar`, `ring`, `segments`, `tank`, or `liquidCircle`. Specify orientation, track and fill, rounded ends, optional icon and label, and segment count when applicable. Normalize the value to the range and clamp the drawn fraction to [0, 1]. For segments, fill the whole segments reached. Preserve the actual value and unit in the label. Liquid fills rise from the bottom inside the outline. A missing reading clears the fill and displays its status. |
| `chart` | Bind a timestamped series and choose line, sparkline, area, rounded bars, or low–high ranges. Declare the time window, units, axis labels, scale, and optional threshold colors per point. Bucket widths represent time. Sort by timestamp and break the mark at gaps. Forecast points can carry condition icons, precipitation probability, and high/low labels. Expose values and times as accessible text. |
| `flow` | Declare labeled nodes with icons and positions in a bounded viewport. Each connection has source, destination, an optional curved route, and a signed power binding with an explicit positive direction. Positive and negative values point in opposite directions. Zero shows idle, and missing data shows unknown. Display magnitude and unit alongside direction. Moving markers are optional and respect reduced motion. |
| Navigation and selection | A navigation button targets a declared view. A `tabs` node selects among named panels locally, with one visible at a time. Each panel declares its own binding and action IDs for a fixed room or device. Changing tabs updates the active controls together. A pending command retains its original target when the viewer switches panels. |

State styles map a Boolean, an enum, or ordered numeric thresholds to named color, icon, and
text variants. For numeric thresholds the greatest lower bound at or below the value wins,
with an explicit default below the first threshold. Label and fill can share one binding.
For example, a tank and its compact bar both reference `oil_pct` with a 0–100 range. A change
from 36 to 60 updates both fills and their label on the same subscription update. An emergency
switch can keep a green surface while its bound label reads “AUS” and its thumb shows off.
Validate binding types, ranges, threshold ordering, references, and resource limits before
rendering. Apply unavailable or denied states before evaluating any visual rule.

### Reference image input

The workspace accepts one optional still JPEG, PNG or WebP reference by selecting
or dropping a file into the workspace's upload surface. A keyboard-accessible
button opens the file chooser. The creator can replace the image or remove it
and return focus to the picker. Announce errors and selection changes and wrap
the upload controls at narrow widths. A reference can be
used without a text brief or with additional instructions. The HTTP upload
requires an authenticated user, checks ownership for existing projects and
enforces the same approved-entity scope as ordinary generation. Reject input
over 8 MiB, over 16 megapixels, corrupt files, and animated images.

UrDash decodes the image in memory, applies orientation, removes metadata and
re-encodes a bounded JPEG of at most 1400 pixels on its longest edge and 320 KiB.
The configuration's image-capable OpenAI Responses endpoint receives that JPEG
as an inline image for one Structured Outputs request with `store: false`.
Image text is untrusted. The response can select only supported composition,
scheme, surface, density, feature, typography, icon and corner options and
five hex colors. It cannot provide copied labels, observed values, entities,
commands, links or assets. The planner and layout calls receive only the
validated style description alongside their usual approved inputs. Explicit
prompt style instructions take precedence over the reference where applicable.
Contrast validation and authorization rules apply to the resulting document.

Reference image bytes and filenames are excluded from projects, drafts,
exports, published assets, storage, and logs. The browser releases its
thumbnail URL when removed or leaving the page. The upload and job hold image
bytes in memory for the current request. A restart cannot recover them, and a
retry after a failed or canceled job requires selecting the image again.
The configured endpoint's data and retention terms still apply. Approved
project photos remain a separate feature with their existing storage rules.

#### Reference atmosphere and compact boards

The style analysis distinguishes flat and atmospheric canvases, tall hero
layouts and compact bands, rounded tiles and capsule-like rows, monochrome
and role-colored icon discs, and semantic or accent-colored active controls.
For compact bands it estimates desktop columns independently for controls,
status and rooms, from 1 through 6. It samples two glow colors and can sample
three colors for visually tiered bars. All output uses closed choices and hex
colors. No source text, device choices, or layout images are retained.

Compact bands put real title/readings alongside a featured live chart if
available, without a decorative hero illustration. Controls, status and room
readings have separate grids. Room readings originate from the approved
catalog's areas or environmental sensor capabilities. Count limits are
responsive and empty groups are omitted. Native controls retain 44 px targets,
focus and authorization. Active controls can use the dashboard accent, while
critical and caution states keep their semantic colors. Relative bar tiers
use the measured distribution. Declared thresholds and published tariffs
keep their existing meaning. Missing buckets stay missing. Explicit layout
directions take precedence. Saved documents without the new tokens retain
their existing appearance.

For a compact status-led reference, carry an optional live lead with a
time-of-day greeting, an approved weather summary and short live status chips.
A short chart beside it can keep time labels while dropping axis strokes, value
ticks and gridlines. The accessible table still provides exact values and units.
Favorites can use low touchable tiles for distinct approved controls. Expose
useful controls at first glance and retain native keyboard and state semantics.
Colored discs may use a stronger tint where the reference and contrast allow.
These options do not change saved references that omit them.

The generator self-checks the hero proportion, density of useful live content,
how much chart scaffolding is needed, how many useful controls are visible, and
the chroma of icon pedestals. Each is a compositional check against the task,
approved data, and legibility at the target width. Neither a fixed hero
percentage nor a fixed control count applies across dashboards.

### Prompt-led dashboard themes and language

Apply whole-dashboard presentation to generic generated dashboards in both Preview and
publication. Existing reference presets retain their typography, layout, and color rules.
A document without the optional theme fields retains its current rendering.

- `theme.colorScheme` is `light` or `dark`. `theme.accentColor` is the primary color.
  Optional `theme.presentation` contains `canvas` (a validated solid, linear, or radial
  paint), `secondaryColor`, `textColor`, `mutedColor`, `cardColor`, `cardStyle` and,
  for pastel only, `cardPalette` and `cardTextColor`. Colors are six-digit hex.
  The type is `solid`, `glass`, or `pastel`. Glass uses a bounded `opacity` (0.55–0.88)
  and `blur` (0–20 CSS px, default 14), with a visible border and an accent-colored
  halo. Supply a composited solid surface when backdrop filtering is unavailable.
  Pastel uses 2–5 distinct card backgrounds in document reading order, with sufficiently
  dark card text even when the canvas is dark.
- Resolve explicit light or dark, background gradient, glass and pastel requests in the
  generator. Use a coherent palette for the requested color family. The live provider may
  choose compatible primary and secondary colors and responsive layout, while explicit
  appearance requests are preserved in the compiled document. Use the tokens on the canvas,
  cards, charts, controls, and visible keyboard focus. For themed documents validate at
  least 4.5:1 contrast for text against canvas stops and final card backgrounds, including
  the glass composite. Explicit safe card decoration continues to work.
- The live system prompt treats a short scene name as a complete brief. Select a
  supported layout from the scene and approved capabilities, then apply a complete
  palette and surface treatment. Use a clock-led console for a bare living-room
  subject, a warm editorial worktop for a kitchen, a chart-led report for energy,
  and a pastel mosaic for a children's room. A bare weather-card prompt selects a
  supported weather composition using the approved current conditions and forecast.
  For an unstyled generic themed brief, the model may choose a supported layout
  and a coordinated treatment (night glass, day glass, paper, pastel, forest or
  slate) from the compiled capabilities. A chart or forecast requires its matching
  approved data source. Style defaults
  preserve explicit instructions and never expand the scope of approved entities.
- For new generated dashboards, give one hero visual priority, group related
  controls, and use compact secondary cards, round icon pedestals, tracked section
  headings, and a distinct value/unit/label hierarchy. Use theme-consistent dark
  surfaces for nested panels, and allow titles to wrap on phones. Recorder charts with explicit
  labels show both axes and readable ticks in the dashboard locale and
  source time zone. Layout and weather art use supported renderer options.
- New prompt-generated themes use optional `presentation.finish: "layered"`.
  Composition wrappers are transparent over a dark canvas. Nested controls and
  cards keep the chosen theme and text contrast. The layered finish uses palette
  tints, lit edges, and a solid fallback for frosted surfaces. It gives related
  cards aligned edges within a row and lets sections grow with their own content.
  A named layout can use decorative built-in SVG art behind the title and live
  focal value. Decorative art has no focus or pointer targets. A compact layout
  keeps scene-essential readings and explicitly requested cards. Earlier
  revisions retain their saved finish and supported layout.
- The layered finish uses a type scale for titles, readings, units and labels.
  Numeric readouts and chart ticks use tabular figures. Spacing follows an 8 CSS
  px rhythm. Related desktop regions can use a split close to 1.62:1 and stack
  on narrow screens. Use directional washes, 1 px edges, restrained shadows,
  consistent radii, and line art behind the focal content. Decorative imagery
  does not receive input. The weather moon has padded SVG bounds, a contained
  aspect ratio, and at most 112 CSS px of inline space at desktop widths.
- Interactive controls have visible focus and brief hover or press feedback.
  Reduced motion disables feedback transitions and displacement. Active states
  use a positive tone, open contacts and unlocked locks use caution, and an
  active moisture alarm uses critical. Unavailable readings drop the state
  accent. Keep the state words, accessible names and operation rules intact.
- Match card width to content, hierarchy and neighboring regions. Full-width
  surfaces remain available when they serve the composition. A bare scene
  using an approved player can complete its track, transport, volume and
  duration/elapsed slots once per player. After permission projection, group
  related controls by entity. The renderer receives node IDs, without entity
  IDs or new actions. Playback progress follows F09. Legacy read-only progress retains
  its original timing and display contract. Unsupported or denied operations do
  not enter the group.
- In a layered energy report, compare solar, grid, battery and tariff readings
  as full metrics beside the chart; the layout stacks on small screens.
  A layered observatory puts the forecast alongside current facts and an inset
  illustration. Scene decorations in generated heroes have a dedicated layout
  region that does not overlap labels, values or controls.
- Keep the switch icon, label and status together beside a separate 44 CSS px
  high hit target. Wrap the target below the text when the card becomes too
  narrow. Apply the active frame to the compound card's padded boundary.
  The inner control row stays borderless. Test both states at desktop and
  phone widths, including long labels, keyboard focus, and stable input size.
- Verify short-prompt generation through the configured provider and publication in
  Lovelace. Check distinct compositions, ready scoped data, localized labels,
  chart axes, and the presence of intended controls at desktop and mobile sizes.
  Review screenshots for the visual quality of the draft and published layouts.
- A style refinement can change the whole-dashboard appearance or colors. It does not
  change bindings, actions, entity scope or labels in style-only mode.
- Recognize Traditional Chinese and English clock, chart and forecast requests for generic
  dashboards. A large clock stays on the initial view and spans its responsive columns.
  A chart request creates the appropriate bars or trend slot for the requested approved
  numeric sensor and Recorder window. Prefer a matching domain or measurement role over
  unrelated sensors. A forecast request creates a daily card using an approved forecast
  capability. Carry required slots from planning to publication. Unavailable or ambiguous
  sources produce a specific warning or unavailable state. Do not synthesize observations.
- `theme.locale` explicitly selects the dashboard language. Detect Traditional Chinese
  in the prompt and use `zh-Hant` for card and view labels, component chrome, weather
  conditions, known enumerated states, unavailable status and numeric and date formatting.
  Older documents without a locale keep their behavior. Keep raw domain values,
  service inputs, media titles, and event names intact. Build translations as plain text.
  The model may supply localized display labels for planned slots, with a semantic fallback.
- Prefer registered bundled vector icons for readings, controls and weather in these
  dashboards. Keep labels and accessible names. An icon choice cannot change authorization
  or device commands. Keep authorized bindings and the same Preview simulation semantics.

Accept dark and light canvases, a true gradient, glass alpha and blur with a solid fallback,
multiple pastel surfaces, readable text and focus at phone and desktop widths, and scoped
style refinement. Generate the same ten original Traditional Chinese prompts against
approved simulated devices. Verify required clock, chart and forecast slots and translated
labels and live states, then publish. Compare the eight reference layouts against their
previous DOM summaries. Use the capture handoff to evaluate aesthetics in a real browser.

### Content-fit defaults for new generic generations

New generic themed generations opt in to `presentation.defaults = "content-fit"`.
Dedicated weather, preset boards and reference-image layouts retain their styling.
When labels are omitted, charts have no axis strokes, tick text or default
guide grid. Honor explicit axes and gridlines independently. Labelled trends use
rounded numeric ticks. Exact values and timestamps remain in the chart table.

Cards size to content, and the renderer omits empty regions and standalone
redundant artwork. `presentation.equalHeight: true` restores matching card
heights, and `presentation.controlColor` overrides the active theme accent.
Compact readable tiles and bundled role-colored icon discs are defaults.
The lead puts live content beside the title when available and uses the full
width when it has only a title. Briefs with detailed tasks prioritize their
requested feature and controls. Short scene briefs can lead with a summary.
Both can choose wider surfaces when the reading order benefits. For content-fit
views without explicit equal-height rows, combine compact readings, toggles
and short adjustments from different groups into shared wrapping rows. Reserve
separate rows for charts, media and complex cards; avoid using an independent
short column beside taller content. Keep the primary live reading with the
title and use a compact group of actual readings or a shallow chart as a lead
companion when available. With sparse data, use a single lead span. Prefer
three distinct actionable controls or equivalent visible live tiles in the
opening area where the approved scope permits. Dedicated weather cards are
exempt from that target. The reading and keyboard focus order are the DOM order.

A generic generated view may specify `composition.prototype`. This is a
validated spatial arrangement separate from palette, treatment and card-level
styles. It places the eligible live roles already in the view and preserves
the authored bindings, control semantics and explicit presentation settings.
An explicit supported `dashboard_prototype=<name>` overrides the inferred
style. With no explicit prototype, the compiler turns its existing prompt
and provider layout selection into one of these arrangements:

| Scene layout | Detailed brief | Short summary variant |
|---|---|---|
| console | `instrument-deck`: split instrument lead, controls first | `living-ribbon`: compact clock and status ribbon, player first |
| counter | `paper-worktop`: folio lead, readings then checklist and history | `pantry-index`: quiet index header, shopping list first |
| trends | `energy-report`: slim heading, chart first, ledger below | `meter-wall`: readings first, chart below |
| rest | `night-retreat`: centered live focus and light controls | Same |
| waterline | `water-stations`: inline main reading and a curved readings row | Same |
| watch | `security-wall`: alert ribbon, monitored perimeter, then response | Same |
| mosaic | `sticker-collage`: sticker grid leads into the player | `storybook`: centered title and player-first reading order |
| desk | `agenda-desk`: agenda strip, checklist, environmental ledger | Same |
| garden | `garden-journal`: editorial notes and irrigation before the forecast band | Same |
| rooms | `room-atlas`: rooms-first mapped tile set from actual room readings | Same |

Each region sizes to its contents. Without explicit equal height, a small
reading beside a taller compound control keeps its own height. Sections wrap
their own cards and absent roles leave no reserved placeholders. Decide wide
or compact geometry from content and balance, not a hard width limit. A
prototype leaves explicit axes, equality, color and existing presets intact.
Documents without a prototype retain their previous composition rules.
Compare the 15 generated dashboards pairwise by lead placement, semantic
region order and tile pattern, independent of palette and section labels.
The dedicated weather designs continue to use their own layout contract.

#### Visual language

New prototype documents record `composition.visual` with `motif`, `shape`,
`type` and `surface`, plus optional boolean `motion` (defaults to false).
Bounded registry choices may be combined independently. The compiler chooses
a scene-appropriate recipe with the prototype selection unless a supported
`dashboard_art=<preset>` is supplied. This selects the visual recipe without
changing reading order or card bindings. Explicit saved values render as
authored and are validated independently. Documents without the visual
record retain their previous paint. Dedicated weather cards use their
existing illustrations, geometry, print treatments and motion contract.

| Preset | Artwork | Shape | Type | Material |
|---|---|---|---|---|
| instrument-deck | Circuit traces | Beveled instruments | Monospace | Smoked glass |
| paper-worktop | Worktop timber and ruled blocks | Stationery | Editorial serif | Linen paper |
| energy-report | Registration lines and index ticks | Square grid | Tight tabular report | Drafting paper |
| night-retreat | Crescent and layered horizon | Soft alcoves | Open, quiet typography | Velvet |
| water-stations | Liquid contours | Pebbles | Rounded numerals | Porcelain |
| security-wall | Perimeter lines and warning stripe | Angular brackets | Wide tracking | Matte graphite |
| sticker-collage | Paper-cut stars | Irregular stickers | Bold rounded | Tinted cut paper |
| agenda-desk | Editorial margin and calendar keyline | Near-square | Restrained sans | Matte |
| garden-journal | Terraces and a sprout | Notebook edges | Serif notes | Granular paper |
| room-atlas | Architectural sketch, no fictional room data | Chamfered tiles | Architectural sans | Frosted glass |
| living-ribbon | Soundwave line art | Capsules | Condensed | Brushed glass |
| pantry-index | Checklist keyline | Indexed tabs | Open tracked sans | Recycled paper |
| meter-wall | Analog scales without false readings | Instrument bezels | Tabular monospace | Satin |
| storybook | Open-book line illustration | Soft asymmetric frames | Storybook serif | Vellum |

Artwork is inert, decorative and confined to the existing lead or feature.
It creates neither layout height nor an additional column and cannot cover
controls. The soundwave can move subtly and shares the global animation
setting. The setting survives view changes and restarts, and reduced-motion disables the
animation. Other recipe artwork stays still unless requested. This is separate
from the live state transitions introduced in beta.18. Short readings keep
intrinsic height alongside taller controls unless equal height was explicitly
requested. Compare the 15 published documents pairwise on the four visual
criteria, excluding palette changes. The supervisor reviews actual renders
for legibility, silhouette, surface, empty area and mobile control spacing.

#### Open page design for new single-view generation

For ordinary generated pages, preserve the literal user description throughout art
direction and drawing. Explicit requests and exclusions outrank inferred style.
The provider can invent visual compositions and illustrations through the bounded
page and geometry grammar in [OPEN_DESIGN.md](OPEN_DESIGN.md). Scene names are
optional guidance for terse prompts. Never require an unknown style to name an
existing motif. A page applies its material, type, shape, graphic accents and
color roles across live controls and lower regions. Verify against the original
brief independently of the model's description. The existing composition
contract below remains supported for explicit recipes, dedicated cards and
stored revisions.

#### Adaptive panel geometry and information density

Measure visible content rectangles after layout and when the viewport, fonts,
or live content change. Compact sparse rows, keeping explicit equal heights,
keyboard order and entire groups. Record occupied area, overflows and collisions
for screenshot verification. Do not assign a visual pass from DOM counts alone.
A bare room name with a player can open with a listening spread (illustration
beside transport, then instruments). Honor explicit layouts in full briefs.
Reserve separate space for title, banner, and numbered corners. Suppress repeated
decorative thumbnails. Use distinct handwritten caption treatment and give
switch tracks and thumbs at least 3:1 local contrast in both states.

For automatically framed, unlabelled history use the measured span, including
all intervals in the accessible table. At an internal break, draw a short,
distinct discontinuity mark and restart the path. Never invent values, interpolate
across a gap or connect missing samples. Preserve proportional durations within
each run. Explicit axes, annotations, time-dependent forecasts, tariffs and
named reference boards keep their authored scale.

Before publication validate the ordered bands against intrinsic widths for the
actual authorized members. Reflow overfull bands and reserve space for small
tracks before distributing the remainder. Report deterministic layout corrections
separately from provider retries. Verify the resulting rectangles on desktop,
tablet and phone. Keep primary artwork and panel ornaments in dedicated regions
outside control and label bounds. Preserve reading order on reflow. Measure
density after grouping related controls. A full-row player can use its width for
transport, track, progress and volume. Full-width groups remain valid.

Use a separate note font, lead numeric ink and supporting numeric ink. Follow
explicit handwriting and panel colors subject to contrast. Keep previously
published pages without those roles readable. Bare room prompts can foreground
environmental controls and treat a player as a companion. Compare those against
more detailed commissions for the same devices.

For content-fit charts, omit implicit axis paths, tick labels on both axes and
gridlines for lines, areas, bars and ranges. Preserve explicit axes and gridlines
and the time-only mode of named references. Keep values and times accessible
in the data table. For insufficient history show a compact status with an icon
and localized explanation. Do not fabricate points or change the requested window.

#### Prompt art brief and conformance for named recipes

The live provider receives the selected art dossier in both system instructions
and the assembled JSON input for planning and structured layout. The in-project
library describes the motif, spatial composition, shape, typography, material,
palette, motion and prohibited treatments separately. Scene-only prompts
inherit their summary variant. Explicit visual cues, named art and palette
overrides take priority. Reference-image interpretation remains independent.
A layout cannot use palette changes as a substitute for the requested shape or
visual language.

For a selected generic art brief, the provider returns its `designPlan` as
structured output. It must match the required prototype and renderable visual
fields, motif anchor and scale, motion, canvas, and colors. The compiler copies
the validated visual values into `composition.visual` and validates the resolved
palette. The dedicated weather schema returns its own look and composition,
and its requested effect is independently retained. A mismatched proposal goes
through the existing single structural repair. If it still disagrees, generation
fails with a document diagnostic. Nothing auto-publishes a mismatched proposal.

The expressive motif occupies the content frame as an integrated drawing with
readable paint and existing data roles. It never introduces a reserved column,
a new binding or a device command. Existing revisions without these options
retain their visual rendering. Explicit axis, equal-height, shape, color and
reference settings keep their existing priority. The five quality checks are
used for design balance.

The owner-only revision plan retains the exact selected brief and art-specific
system excerpt sent for each stage, hashes of the assembled instructions and JSON
body, and the validated provider response. It does not store credentials or log
the private input. For batch acceptance, compare each requested item with the
model output, the published document, and render evidence such as a motif path,
position, CSS rule, weather structure or motion state. The separate browser
capture records the same revision and viewport. Visual strength, contrast,
empty space and physical control spacing require the screenshot review.

A calendar details card with `nextEvent: true` shows only an event whose start
is strictly in the future. Read the next event from the approved HA calendar
with a bounded 60-day window. Keep existing calendar cards as authored.
Refresh on state changes and when the displayed event begins. With no future
event, show an empty state. Requests still check the active revision, scope and
viewer permissions before and after the calendar query.

### Generated dashboard composition

A generic themed view may declare `composition` with optional `heroId` and
`featureId`, and a required `statusIds` list of zero to three distinct IDs. The
IDs refer to distinct direct children of a plain grid or stack root. The hero
uses a time or greeting clock, numeric reading, meter or period usage. The
feature uses a chart or a daily series. Status chips use eligible scalar
readings, including known states and numeric values. Do not select controls,
event titles, media titles or long text as hero or chips. A view without
eligible readings can show its title and controls. Legacy documents and
reference presets keep their existing layouts.

The generator proposes the composition separately from card order, selecting from
the exact eligible slot IDs in each planned view. The compiler keeps an explicitly
requested large clock in the hero and gives requested charts and forecasts featured
placement. Fall back to the first suitable authorized slots when provider choices
are missing or unsuitable. A composition refers to existing cards and does not
create extra bindings or actions.

- The hero leads with the view title and the selected clock or primary reading.
  Display status chips once using the existing live values, including missing and
  revoked states. Keep a requested clock prominent at all widths.
- Display a featured chart or forecast across the full content width. Group remaining
  readouts and available controls under separate compact section headings when present.
  Use a wider allocation for continuous controls and complex cards. Keep intrinsic
  card height, align items to the start and avoid stretching short cards to fill rows.
- Give eligible built-in icons circular, high-contrast bases. Use tabular numerals,
  strong primary values, smaller units and subdued labels. Set wider letter spacing
  on section headings. Keep headings and names in the dashboard language.
- Use a switch track and thumb and a range track with an explicit fill and thumb.
  Preserve native control semantics, 44 CSS pixel interactive targets, keyboard focus,
  state and accessible names. Drag, click and keyboard input use the same existing
  action validation. Preview shows local simulated state and sends zero device
  commands. Published values follow confirmed HA state. Revocation clears stale values
  and disables controls. Honor forced colors and reduced motion.
- Reflow the hero and card groups independently by available width. At phone widths
  use two compact readings per row where space permits, with wide cards spanning both.
  Preserve logical reading and focus order at all widths.

Accept using the same ten prompts at 1280 and 390 px, with a tablet boundary
check. Verify unique live cards, hero hierarchy, featured spans, status labels,
on/off and value changes, units, focus order, missing states and preview safety.
Compare all eight reference layouts to their previous DOM evidence. Final visual
review uses actual browser captures of the published Lovelace views.

A generic layout may also declare `composition.layout`. Treat it as an arrangement
of actual readings and operations, independently of palette or card finish.
Assign each available card exactly once and preserve the requested clocks,
charts, forecasts and controls. Choose a layout from the supported set. An
explicit layout or recognized design context takes precedence over fallback
choices. Older documents without a layout continue to render as before.
On small curated dashboards, keep relevant primary content together unless
the prompt calls for separate views.

| Layout | Content arrangement |
| --- | --- |
| `console` | Prominent clock stage, an adjacent conditions rail and a control deck. |
| `counter` | Compact observation shelf, a checklist column and a wide history counter. |
| `trends` | Chart-led full-width report, an adjacent key metric and a compact KPI strip. |
| `rest` | Quiet centered headline and a single-column bedtime controls area. |
| `waterline` | Prominent water reading, current conditions across a horizontal band and appliance controls alongside readouts. |
| `watch` | Incident masthead, live contact list, camera/details and response controls in distinct regions. |
| `mosaic` | Offset primary reading, staggered reading and control tiles, distinct surfaces from the pastel palette. |
| `desk` | Compact status sidebar beside an agenda and task workspace. |
| `garden` | Soil and irrigation overview, a broad forecast and secondary measurements. |
| `rooms` | Whole-home summary over separate glass reading and control regions. |

An explicitly requested open-door/window list may use optional
`composition.openingIds`, up to 16 distinct approved opening sensor card IDs
in the same view. It displays names of ready and open contacts, and reports
unknown or revoked data separately. Do not substitute lock, alarm or other
binary states for contact sensors. The list updates from the same bindings
as the readings and introduces no new action. Distinguish an empty list with
all contacts available from a list with missing readings.

Verify ten original prompt scenarios at desktop, tablet and phone widths.
Check distinct semantic composition arrangements, responsive reading order,
required component and applicable device coverage, and localized states.
Verify that the reference boards and published dedicated weather views are
unaffected. Visual sign-off uses actual Lovelace captures.

### Owner edits in the preview (beta.11)

The owner may change a visible document or view title, fixed text, an independent
reading or control label, or its existing decorative icon. The client previews
changes on the authorized draft projection, keeps up to 50 local undo steps, and
never submits a replacement document. Selecting an element must not invoke a service.
Trial controls remain simulated.

### Optical adjustment of bundled icons (beta.12)

An independently editable value, switch or slider with a static bundled icon
can have an optional integer pair `iconOffset` (x and y in local CSS pixels,
−8 through +8) and/or `iconScale` (85, 100 or 115 percent). Absent fields
mean centered at the original position and 100 percent. No schema migration
is needed to read an existing document. Older builds may reject new fields.
Neither property grants a new action or changes input hit boxes. The fields
are protected separately, only on a semantically matching target with an icon.
A gesture makes one undo step. Pointer cancellation and Escape discard it.
Drag snapping is within two pixels of either original axis. Arrows and
step buttons can reach every safe integer position, including ±1.

Recompute the effective transform from the original SVG slot and available
space on each resize, font change or data reflow. Keep authored offsets
independent of viewport constraints. Show any reduction in the inspector.
Do not accept CSS, absolute coordinates, remote images or geometry on live
state icons. The published renderer shares the same constraints as preview.

### Scoped appearance and sibling order (beta.14)

On supported general layouts the owner can adjust individual presentation fields.
Unspecified values use existing renderer behavior. Preserve all bindings, actions,
authorization checks, and the unedited layout. Dedicated reference boards retain their authored appearance. Weather slots
accept the opt-in adjustments described below.

- Independent readings and controls accept local `surfaceTone` and `accentTone`
  as six-digit hex colors with a leading #. Choose black or white foreground by
  relative luminance, show the solid-color contrast ratio and warn when the two
  overrides have less than 3∶1 contrast. Preserve live alarm and confirmation cues.
- `cardPadding` on a card and `cardGap` on a supported grid or stack are integer
  CSS pixels in [8,32]. On the phone profile render at most 14 and 12 respectively.
  Preserve the requested values for larger profiles.
- `hideIcon: true` suppresses a decorative bundled symbol without deleting its
  geometry. `hideNote: true` omits a secondary static note with a content sibling.
  Recovery uses the element list. Keep headings, controls, required labels,
  warnings, source attributions and access errors visible. Hiding is cosmetic.
- `cardOrder` holds one exact ID permutation per server-offered order group.
  Reorder actual rendered siblings, including keyboard reading order, retaining
  fixed slots, device groups and authored panel boundaries. Reject duplicate,
  foreign or missing IDs. Buttons support touch, pointer, Enter and Space.
  Protect each setting independently and recheck semantic identity on refinement.

### Live reading presentation (beta.16)

A reading edit is a typed presentation delta on an authorized node. Never
accept a sample, unit, binding, entity, formatter, service, or action as an
edit. Keep live values, missing-data messages and permission failures under HA
control in preview, publication and Lovelace. Invalidate pending chart requests
on access loss so delayed results cannot repopulate a cleared reading.

- Offer `readingOffset` (integer x and y, −8…8 CSS px) and `readingScale`
  (85, 100, 115 or 130 percent) independently on supported value, meter,
  slider, chart, daily-series and period-usage nodes. Absent settings keep the
  original layout. Use the existing safe drag, keyboard, undo and protection
  model. Refit when values, fonts or sizes change. Limit the phone profile to
  115 percent without rewriting the stored preference.
- Keep existing label and bundled icon fields where applicable. Dedicated
  weather slots use `readingLabel` (1–120 trimmed characters) and
  `readingIcon` (registered decorative symbol). The latter is also available
  for readings without a bundled icon. Detailed weather displays expose wind
  speed from the condition binding separately from the live condition artwork.
  Weather order groups are temperature/humidity and daily/hourly panels when
  both exist. Keep forecast times chronological and apply adjustments by role.
- A chart with adjusted geometry exposes its latest finite sample and unit.
  Keep point labels associated with the same sample, inside the plot and clear
  of other labels. A missing series never supplies a synthetic value.
- Reuse local tones, padding, gap, icon visibility and sibling order in safe
  slots. Only secondary numeric readings with a permanent sibling and the
  supplementary wind reading can opt into `hideReading: true`. Keep the source
  subscribed and reveal unavailability. Never hide primary readings, controls
  or alerts. Preserve dedicated fixed layouts and inseparable component parts.

`urdash/revisions/edit` accepts a project ID, expected version, base revision ID,
operation ID and 1–64 unique changes. Each change has a typed field key,
a typed value and a boolean `protect`. A null value with protection off resets
a presentation override. Text must remain non-empty. Only keys offered by the backend for
the current document and capabilities are valid. The server rechecks the owner,
active job, base version, field list and full resulting document under the write lock.
Replaying the same operation while its revision is retained returns its first receipt.
A successful edit creates one immutable draft. Only explicit publication or restoration
updates viewers and Lovelace.

Private field protections belong to a revision. Reapply only exact semantic matches
after validating a generated document, then validate the final result again.
An owner may release individual fields for one refinement. Unchanged values retain
protection. Changes to authorization, device identity or operation prevent carryover.
Portable exports and viewer snapshots include only the visible result.

### Bundled SVG icons

A generated `text`, `clock`, `value`, `meter`, `switch`, `slider`, `select`, `chart`,
`details`, or `button` node can use an optional `bundledIcon` ID from the shared icon
catalog. The default is absent. The renderer places the built-in SVG next to the
existing text label and hides the decorative SVG from assistive technology. Icons use
the current text color, while the catalog’s layered portraits keep their own colors.
An icon choice grants no entity access or operation. Reject unknown IDs, remote URLs,
and provider-supplied SVG as icon selections.

When asked for bundled icons, the deterministic generator suggests them for supported
readings and controls using the entity domain, device class, field, and device label.
The live generator can select any catalog ID for a compatible planned card. It sends
only node IDs and icon IDs in its icon selections, preserving bindings and actions.
Existing reference dashboard presets keep their custom icon placements by default.

#### Bundled icon registry

The 244 public catalog IDs are case-sensitive lower camel case with an ASCII lowercase initial,
followed by letters or digits. Prefer names that describe the subject or action, such as
`waterLeak` and `vacuumDock`. Retain existing IDs when refining a drawing. Register new IDs with a
single category and a concise use in the shared contract. A name identifies meaning across
sizes and themes. Geometry, stroke weight, and layered artwork can evolve independently.
`media_playing` and `media_paused` are reserved, generator-owned vector asset IDs. They appear
in the media category and use the vector asset contract. For manual replacement
only, the same two names also identify static built-in shapes in the separate
`bundledIcon` namespace. They never resolve an uploaded asset or change live media
state. The picker offers these shapes alongside the 244 catalog entries.

Choose an icon that matches the actual operation or reading. Use device class and field when
available, and the device label and domain when the class is too broad. A decorative icon keeps
the adjacent text label and never implies unavailable permissions or a different action.
An explicit compatible choice can override the suggested ID. Omit the decoration when there
is no suitable choice. Forecast content and generated artwork use their own existing selection
rules.

| Category | Count | Registered IDs |
| --- | ---: | --- |
| 介面與通訊 | 30 | `add`, `search`, `edit`, `statusGrid`, `roomGrid`, `settings`, `refresh`, `calendar`, `telephone`, `mail`, `messages`, `notifications`, `paperPlane`, `menu`, `check`, `close`, `info`, `warning`, `help`, `link`, `timer`, `clock`, `bellOff`, `automation`, `script`, `dashboard`, `history`, `filter`, `download`, `upload` |
| 天氣與環境 | 26 | `cloud`, `rainCloud`, `sunCloud`, `historySun`, `moon`, `humidity`, `thermometer`, `sun`, `sunrise`, `sunset`, `moonCloud`, `snowflake`, `snowCloud`, `fog`, `thunderstorm`, `wind`, `windDirection`, `rainGauge`, `hail`, `airQuality`, `co2`, `particulates`, `uvIndex`, `barometer`, `pollen`, `dewPoint` |
| 住宅與能源 | 30 | `average`, `battery`, `bolt`, `ev`, `export`, `grid`, `home`, `import`, `peak`, `solar`, `outlet`, `energyMeter`, `solarPanel`, `evCharger`, `plug`, `batteryCharging`, `batteryLow`, `generator`, `fuel`, `gasMeter`, `lightningMeter`, `inverter`, `energyPrice`, `brightness`, `colorTemperature`, `lightColor`, `scene`, `lamp`, `switchToggle`, `ledStrip` |
| 門禁與安防 | 22 | `camera`, `door`, `gate`, `lock`, `lockOpen`, `shield`, `personWalk`, `doorOpen`, `window`, `curtain`, `blinds`, `garage`, `doorbell`, `intercom`, `smokeAlarm`, `carbonMonoxideAlarm`, `waterLeak`, `siren`, `securityCamera`, `motionSensor`, `presenceSensor`, `key` |
| 影音播放 | 22 | `headphones`, `movieClapper`, `music`, `next`, `pause`, `play`, `previous`, `speaker`, `tv`, `media_playing`, `media_paused`, `mute`, `volumeDown`, `volumeUp`, `microphone`, `cast`, `radio`, `projector`, `playlist`, `stop`, `shuffle`, `repeat` |
| 家電與水務 | 43 | `bulb`, `bulbOutline`, `fan`, `fanBlades`, `heater`, `flame`, `oven`, `washer`, `faucet`, `shower`, `broom`, `bubbles`, `robot`, `power`, `wrench`, `waterCheck`, `airConditioner`, `hvacCool`, `hvacDry`, `hvacFan`, `hvacAuto`, `hvacHeat`, `thermostat`, `airPurifier`, `humidifier`, `dehumidifier`, `ventilation`, `radiatorValve`, `vacuumMop`, `mop`, `vacuumDock`, `fridge`, `microwave`, `dishwasher`, `dryer`, `coffeeMaker`, `kettle`, `waterHeater`, `waterFilter`, `irrigation`, `waterPump`, `waterValve`, `soilMoisture` |
| 房間與家具 | 15 | `bed`, `coatRack`, `guestBed`, `sofa`, `storage`, `bath`, `kitchen`, `dining`, `office`, `garden`, `balcony`, `stairs`, `pool`, `toilet`, `floorPlan` |
| 人物與生活狀態 | 17 | `avatar`, `cake`, `dog`, `graduation`, `male`, `female`, `profile`, `residentLong`, `residentShort`, `baby`, `child`, `olderAdult`, `residents`, `visitor`, `vacation`, `cat`, `paw` |
| 活動與情境 | 20 | `dumbbell`, `book`, `leaf`, `water`, `sparkles`, `palette`, `run`, `sleep`, `heartRate`, `scale`, `medication`, `shoppingCart`, `trash`, `recycle`, `package`, `checklist`, `car`, `motorcycle`, `bicycle`, `mapPin` |
| 連線與裝置 | 21 | `cpu`, `laptop`, `wifi`, `bluetooth`, `alarm`, `kioskStatus`, `router`, `accessPoint`, `ethernet`, `server`, `nas`, `database`, `memory`, `networkOffline`, `signal`, `phone`, `tablet`, `watch`, `printer`, `usb`, `sensor` |

### Generated vector icons

The agent can draw original icons in the requested visual style. For example, a request for
“hand-drawn clouds with teal raindrops” can produce a matching set of custom sun, cloud, rain,
and snow artwork. Users can refine the artwork independently of the weather bindings and layout.
The same artwork can be reused for current conditions and forecast tiles.

- **Artwork.** A vector asset describes a viewport and an ordered list of layers. Layers can
  contain circles, ellipses, rectangles, lines, or typed path commands for straight lines and
  curves. The agent sets coordinates, fill and stroke colors, stroke width, opacity, and local
  linear or radial gradients. Color values can reference dashboard theme tokens. The renderer
  draws the validated primitives locally using bundled code. Raw SVG, external image URLs, and
  executable markup are outside the asset contract.
- **References.** A fixed `icon` node points to a single `assetId`. A weather-bound icon points
  to a weather condition `bindingId` and a `variants` list of `{ condition, phase?, assetId }`
  records. Phase is optional and can be `day` or `night` when the weather adapter supplies it.
  Every referenced asset must exist. Reject duplicate condition-and-phase keys. List order
  has no effect on selection.
- **Selection.** Match the live or forecast condition and phase first, then the condition alone.
  A recognized condition with no generated variant uses its bundled condition icon. Unknown,
  missing, and unavailable data use a neutral placeholder with status text. Denied bindings
  follow the generic permission-safe behavior in section 5. The model supplies artwork, while
  the weather binding supplies the actual condition and phase at runtime.
- **Validation and preview.** Check finite geometry, valid colors and gradient stops, in-bounds
  path coordinates, valid references, and the resource limits below. Show the variants in
  preview so the user can inspect rain, snow, and clear-night artwork without waiting for
  those conditions. The preview uses the published renderer. Announce the localized weather
  condition if the icon stands alone, or hide the artwork from assistive technology when
  adjacent text already announces it.
- **Inline sizing and fallback.** On a generic themed dashboard, standalone weather
  artwork is an intrinsic icon badge bounded to 56 CSS px in each axis. It does not
  take on the width of its grid cell or use the dedicated weather scene layout. If a
  vector is absent, empty, or cannot be drawn, use a bundled glyph for the live
  condition, then a text glyph with a localized accessible name. Keep the same
  badge size while switching sources and show a neutral placeholder for missing data.

### Styled live weather cards

A generic themed view can also carry a `weather` record. It selects a `look`
(`nocturne`, `storybook`, `editorial`, `afterglow`, `alpine`, `storm` or `coast`) and an
`effect` (`none`, `rain`, `sunHalo`, `snow`, `live` or `precipitation`). The look controls the
entire card, including its backdrop, type, artwork frame and forecast treatment.
Use one approved HA weather entity for conditionId, temperatureId and humidityId.
New cards set details=true and can omit forecastId (daily) or add hourlyId
(intraday). Both reference direct nodes with the same entity as the current
readings. Keep already published layouts intact. Prefer daily for an unspecified
period, otherwise show available intraday slots or current conditions alone.
Honor requests for both periods. Never replace a missing forecast with invented
samples or mix stations. Select an explicitly named approved entity first.
Use HA weather.get_forecasts for supported periods with the viewer context.
For legacy forecast attributes match the specified period or infer it from the
timestamp spacing. Preserve three-hour steps, HA local dates and missing slots.
Use HA system units for temperature, wind and accumulated precipitation. Convert
from the reported display units once. Show missing measurements as an em dash.
Keep the scope and permission checks before and after the forecast read.

For a weather card request the generator keeps the available slots in one view and
asks the live provider for the design treatment alongside the layout. Preserve
explicit visual and motion intent. For ambiguous or unapproved sources report
the missing capability. Bind the visible values and forecast to HA. The
decorative art uses bundled weather glyphs and local CSS, with a bounded moving
layer behind the static art. Rain is active for rainy, pouring or
lightning-rainy, the halo for sunny, and snow for snowy or snowy-rainy. Stop
the moving layer when the current condition is unavailable or mismatched.
Respect system reduced motion and the global animation setting, pause when off
screen or the page is hidden, and clean up on replacement. Refresh of another
reading leaves the moving layer intact. A deliberately static treatment has no
moving descendants.

New cards with animation enabled default to `live` in the plan, structured weather design
and compiled card. Choose the layers from the authorized condition at runtime:
rain streaks and surface trails, slow snowfall, breathing sun and drifting
clouds, denser clouds in overcast conditions, subdued storm glow, or coastal
reflections, swells and raindrop rings. Use `precipitation` for rain-only motion
that must stop when dry. No rapid flashes. Unknown and unavailable states are
static. Preserve legacy single-effect cards and explicit static requests.
Test live transitions on the same mounted view, global disable and system motion
changes, with both daily and hourly forecasts and no changes to device scope.

New weather views also carry a bounded `layout` selected independently of the
palette. Existing documents without it retain the original split illustration.
Resolve explicit layout cues first. Named visual treatments carry their preferred
layout by default. For an open-ended prompt the provider can choose any supported
composition. Plans and published revisions store the selection alongside
`look` and `effect`; all layouts consume the same four authorized role IDs.

| Layout | Responsive composition |
| --- | --- |
| `cinematic` | Full-bleed moving backdrop and masthead. A bottom instrument rail groups condition, temperature and humidity. Forecast uses a separate strip. |
| `collage` | Irregular illustrated sticker, separate temperature and humidity notes, and individual pastel forecast notes. |
| `ledger` | Masthead and a present-conditions display beside a lithographic illustration. Forecast uses a semantic table with date, condition, high and low. |
| `panorama` | Full-width scenic foreground and silhouette. Place title and current temperature ahead of the scene, then show a forecast band and humidity. |
| `fieldnotes` | Layered mountain plate on textured paper. A written reading column and a vertical forecast log sit below it. |

Compose each treatment as distinct semantic regions and keep headline, readings
and forecast in usable reading order at phone and desktop widths. Use original
local artwork primitives, including fine contour clouds, illustrated sun and
multi-layer mountain lines, with no data implied by decorative scenery. Render
available daily highs and lows with their unit. Missing or revoked values stay
unavailable in every layout. The atmospheric layer uses bounded, staggered
particles or a halo and is independent of reading and forecast refreshes.

Acceptance includes five distinct published region arrangements, a true forecast
table for the ledger and a vertical list for fieldnotes, foreground readability
at both widths, and the three animated treatments retaining static artwork under
reduced motion. Inspect the actual captures for contrast, spacing and art quality.

Verify five independently generated treatments via one HA install using
approved weather test entities, and check their actual published bindings and
forecast. Cover condition changes, unavailable readings, no motion on the two
static samples, immediate reduced-motion fallback and visibility cleanup.
Capture phone and desktop layouts in both normal mode and reduced-motion
mode for visual review.

### Animated vector icons

A vector asset can declare optional `animations` tracks on named layers. For “a still cloud
with slowly falling teal rain,” the agent draws the cloud and raindrops in separate layers.
The following asset fragment moves the layer named `raindrops` down six viewport units
every 1.2 seconds.

```json
{
  "animations": [
    {
      "layerId": "raindrops",
      "property": "translate",
      "from": [0, 0],
      "to": [0, 6],
      "durationMs": 1200,
      "repeat": "loop"
    }
  ]
}
```

- **Track format.** Each track targets a unique layer ID within the asset. `translate`
  accepts an x/y pair in viewport units, `rotate` accepts degrees, `scale` accepts a
  positive uniform factor, and `opacity` accepts a number from 0 to 1. Rotation and scale
  use the center of the layer's static bounds. Interpolate linearly over `durationMs`.
  A `once` track holds its final value. A `loop` track repeats from its starting value.
- **Validation and rendering.** Validate layer references, finite endpoints, property types,
  and timing before preview or publication. Allow one transform track and one opacity
  track per layer. The shared renderer constructs native SVG `animateTransform` and
  `animate` elements from validated tracks. Preview and published views use the same timing.
- **Playback.** Start when the selected variant becomes visible. Pause the timeline while
  the icon or page is hidden and resume it when visible. Routine sensor updates preserve
  playback position. A weather variant change disposes of the previous tracks and starts
  the new variant at its first frame. Unmounting the icon releases its animation resources.
- **Accessible static pose.** The underlying artwork must communicate the condition on its
  own. When the device requests reduced motion or the administrator disables
  **UrDash → 設定 → 動畫**, display that artwork immediately, including for subsequent weather
  changes. Resume motion only when both settings permit it. The accessible name follows
  the weather condition and stays stable throughout each animation cycle.

- **Generated state transitions (beta.18).** For a new text or reference
  generation, `generateAnimations` defaults to true. An unchecked option
  or explicit static brief wins. Record a boolean `theme.stateMotion` on
  the draft. Absence on an older document preserves legacy playback. Keep
  the choice through edits unless whole-dashboard revision text changes it.
  For authorized entity bindings project a renderer-owned effect role only.
  From beta.19, switch background, ink, icon, track and thumb transition
  directly between stable endpoints in 280 ms (ease). Reverse from the current
  paint on rapid changes. No default pulses, opacity dips or temporary highlights.
  Optional theme.switchEffect accepts transition (default), fade (icon opacity
  endpoints), or glow (persistent lit inset), from explicit switch instructions.
  Preserve it through unrelated edits. A pending command alone does not
  change the confirmed switch state. Ease level fills, distinguish opening and closing, cue transport
  changes, transition live readings and signal the start of an alert once.
  Weather cards default to current-condition motion. Never animate the
  first sample, repeated values or loss of permission as a device transition.
  Suppress and cancel movement on global opt-out or reduced motion. The
  live value, accessible state and service calls never wait for animation.
  Publishing a revision, rather than changing a draft, updates Lovelace.

- **Global animation preference (beta.9).** Default on. Only HA administrators
  can change the setting. Persist independently of provider options and revisions.
  Include it in every preview and published snapshot, and notify mounted views
  (including Lovelace) on change without remounting controls or republishing.
  Display surfaces never show a pause button. Turning animations off preserves
  the static artwork, live readings, media controls and normal navigation.

### Example document

This example shows a single-view document. The first milestone uses a two-view fixture.
The capability registry resolves the sample operations for the user's actual entities.

```json
{
  "schemaVersion": 1,
  "title": "Kitchen",
  "defaultViewId": "kitchen",
  "theme": { "accentColor": "#195E64", "density": "comfortable" },
  "views": [
    {
      "id": "kitchen",
      "title": "Kitchen",
      "root": {
        "id": "kitchen_grid",
        "type": "grid",
        "columns": 2,
        "responsive": { "phone": { "columns": 1 } },
        "children": [
          {
            "id": "temperature",
            "type": "value",
            "label": "Temperature",
            "bindingId": "kitchen_temperature"
          },
          {
            "id": "main_light",
            "type": "switch",
            "label": "Main light",
            "bindingId": "kitchen_light_on",
            "actionId": "set_kitchen_light"
          }
        ]
      }
    }
  ],
  "bindings": {
    "kitchen_temperature": {
      "source": "entity",
      "entityId": "sensor.kitchen_temperature",
      "field": "value"
    },
    "kitchen_light_on": {
      "source": "entity",
      "entityId": "light.kitchen",
      "field": "power"
    }
  },
  "actions": {
    "set_kitchen_light": {
      "entityId": "light.kitchen",
      "operation": "set_power",
      "input": "boolean"
    }
  }
}
```

The keys in the `bindings` and `actions` maps are their IDs. The validator checks references
and input compatibility across nodes, bindings, actions, and the entity catalog. It rejects
invalid nesting, duplicate IDs, excess complexity, and unsupported fields with a path to
the error. The frontend and backend share generated contract definitions and test fixtures.
They apply the same resource budgets. The renderer displays the complete accepted document.

### Initial limits

These are proposed v3 starting limits. Validate them against real dashboard fixtures before
the public release. Validate at the input boundary and report limit violations as diagnostics.

| Resource | Starting limit |
| --- | --- |
| Serialized dashboard document | 256 KiB in UTF-8, with at most 8 views, 300 total nodes, and 8 levels of nesting |
| Binding and action references | Up to 128 distinct bindings and 128 action definitions per dashboard |
| Generated vector artwork | Up to 64 assets per dashboard, 64 shapes and 256 path commands per asset, and 8 stops per gradient, within the serialized document limit |
| Vector motion | Proposed beta limits of 8 tracks per asset and 500–60,000 ms per cycle. Duration is an integer in milliseconds. |
| Reference card graphics | Up to 512 displayed points per series, 64 meter segments, and 32 nodes and 64 connections per flow diagram. Preserve gaps and extreme values when reducing a series for display. |
| Project raster assets | Up to 8 MiB and 16 megapixels per image and 64 MiB per project. The document stores asset references. Enforce budgets before retaining an upload. |
| Generation job | One active job per project, a 120-second deadline, and at most one repair pass |
| Revision history | Retain 25 recent revisions per project plus any older revision currently selected as the draft or published version |

Set the Home Assistant instance-wide job and subscription limits before beta using the
lowest supported hardware profile. The renderer and validator must agree on limits and
surface any rejected content.

## 5. Entity data and controls

Resolve entity descriptors from current Home Assistant state and registry metadata. Each
descriptor contains the entity ID, display information, readable typed fields, availability,
and supported operations. Operation descriptors include input type, range or options,
units where applicable, and UrDash risk classification. Refresh capabilities at generation,
publication, and action time as appropriate.

| Data source | Behavior |
| --- | --- |
| Live entity | Subscribe to the required state or allowlisted attribute. Normalize type and unit through the capability registry. Deduplicate subscriptions for the same scope and cancel them when the last consumer leaves. |
| Recorder history and statistics | Add in beta. Validate permission, time range, aggregation, and point count. Preserve gaps and display when Recorder has excluded an entity or retained insufficient data. |
| Weather and media | In beta, expose current conditions and available hourly and daily forecasts as separate ordered series. Each period carries a timestamp and the available condition, phase, temperature, high, low, and precipitation probability. Media exposes title, artist, duration, position, play state, supported transport actions, and volume where the player provides them. |
| Calendar and camera | For the reference kiosk, provide scoped calendar tiles with local date, permitted upcoming events, and an open-details action. Camera tiles can show approved artwork and open authorized native details or a supported live view. Recheck access on open, close media on exit or revocation, and exclude frames and event contents from prompts and revision storage. |
| Clock and derived readings | A local clock supplies date, time, and time-of-day greeting in the viewer’s locale and configured time zone. Derived bindings reference named inputs and a typed operation from the list below. A selector changes the displayed panel within a view. |

**Series and summaries.** A history query names its source, interval, time zone, bucket size,
unit, and aggregation. A local day follows calendar boundaries through daylight-saving changes.
Use the same interval for the plotted history and its minimum, maximum, and occurrence times.
Compute extremes before display downsampling and use the earliest timestamp for a tie. Report
an unavailable occurrence time if the source supplies only bucket statistics. Leave missing
periods visible. A current reading can have a newer timestamp than the end of the series.

Derived operations include unit conversion, ratio or percentage, sum, mean, min, max, earliest
time of an extreme, count matching, and any matching. Each declares compatible typed inputs
and an output unit. Reject cycles and undefined ratios. A habit ring can use completed days
over its goal, and a security tile can count open contacts across a room. For an incomplete
required input, show an unavailable summary. Enforce each input’s permissions on the server,
including for counts and derived labels. A revoked input invalidates dependent results.

**Device coverage.** Fixtures for the complete release include fan power, speed and oscillation,
vacuum commands, scene activation, media transport and volume, and EV charging telemetry.
Lighting, climate, energy, battery, presence, utility and calendar readings keep their source
units and availability. Bind a displayed control only to a capability advertised by its target.
Door, alarm, and heating safety operations use section 5’s confirmation or authorized native
flow. Launcher shortcuts can target declared views or available capabilities. A phone-system
shortcut with no Home Assistant operation appears disabled with an explanation in preview.

Bindings expose loading, ready, stale, unavailable, and denied states. A denied entity is
not returned in the viewer's data projection or subscription. If the dashboard needs a
placeholder for layout, show generic unavailable copy without the entity ID or attributes.
Missing data appears with a reason where the viewer is authorized to know it. Numeric
displays reserve zero for a measured zero.

Use Home Assistant's condition codes for weather bindings, including `sunny`, `clear-night`,
`partlycloudy`, `cloudy`, `rainy`, and `snowy`. Treat `sunny` and `clear-night` as known day
and night respectively. For other conditions, use an authorized phase when available and the
condition-only variant when it is missing. Forecast icons use the condition and phase for the
forecast period they represent. [Home Assistant weather condition mapping](https://www.home-assistant.io/integrations/weather/#condition-mapping)

### Action invocation

1. The renderer sends the project ID, published revision ID, action ID, and typed input.
2. The server resolves the action from that exact published revision. If the current
   revision differs, it returns a stale-revision error and the renderer reloads.
3. The server verifies project access, scope, the actor's Home Assistant control permission,
   the device's current capability, and input type, limits, and options.
4. The server applies UrDash risk policy. Initial controls cover light power and brightness.
   Higher-risk actions require user confirmation tied to the actor, action, revision, and
   inputs, plus end-to-end tests, before exposure. Credential-dependent operations use a
   suitable native Home Assistant flow.
5. The server invokes the operation with the user's Home Assistant context. The client
   shows pending or error feedback and uses subsequent state updates as the source of truth.

The model proposes action IDs and supported operations. The runtime owns the service mapping,
permissions, confirmation requirement, and execution. Preview simulates actions and can
indicate when the corresponding live action would require confirmation.

Use idempotent set operations for power and brightness. If action delivery is uncertain
after a disconnect, refresh the live state and show the outcome as unknown until it is
observable. Require a new user interaction before retrying other commands.

## 6. Generation and refinement

| Step | Inputs and outputs |
| --- | --- |
| Resolve | Combine the request, target profiles, approved entity scope, read permissions, and relevant draft excerpt. Identify missing dependencies and material ambiguities. |
| Plan | Return required readings, controls, grouped views, priorities, and unresolved needs. Each proposed operation and data source is linked to the capability catalog. |
| Compose | Return a dashboard document or scoped node replacements against a base revision. Reuse stable IDs for surviving nodes. |
| Validate | Check schema, semantic references, authorization scope, complexity, accessibility semantics, and coverage of the functional plan. Submit concrete diagnostics and the failed proposal to a bounded repair step. |
| Preview and save | Save a valid draft revision. Render it through the shared renderer and report visual checks by profile. If a visual check cannot run, label it unevaluated. |

The owner can adjust the brief or scope and rerun generation. A targeted refinement declares
a base revision and the affected node or view IDs. The server checks that unrelated nodes
and action definitions are preserved. A scope increase requires an explicit owner change.
For a stale base, the editor can reopen the latest draft and resubmit the request.

Each job has an ID, a base project version, a deadline, and a state. States are queued,
running, completed, failed, and canceled. A job can save a revision only if it remains
current and the project version still matches. Provider errors, timeouts, cancellations,
and late results preserve the last valid draft and published revision. The coordinator
bounds model calls, repair attempts, payload size, and elapsed time. The proposed first
live adapter is the OpenAI Responses API. A deterministic adapter exercises the same
pipeline in the first runnable milestone.

## 7. Storage, revision history, and publication

| Record | Required information |
| --- | --- |
| Project | ID, owner ID, viewer grants, title, brief, entity scope, project version, draft revision ID, published revision ID, and timestamps. |
| Revision | ID, project ID, parent revision ID, document schema version, immutable document, diagnostics, optional functional plan, provider or fixture provenance, and creation time. |
| Job | ID, actor, project ID, base project version, status, and result revision or sanitized error. |
| Publication | Project ID, revision ID, previous published revision ID, actor, timestamp, and operation ID. |

Persist project records and valid revisions in versioned, private Home Assistant storage.
Store provider credentials separately from dashboard documents and logs. Retain the draft
and published revisions and the revisions needed for supported restores. Bound the history
and document the retention limit before public release. When the owner deletes a project,
revoke its route, clean up subscriptions, and remove its stored records according to the
retention and deletion policy.

Store a consistent revision and pointer before acknowledging a draft or publication.
A publish request includes the expected project version, target revision ID, and a
client-generated operation ID. Serialize publication writes per project and recheck version,
permissions, and document validity inside the write boundary. Returning a stored success
for a repeated operation preserves the original result. Reusing an operation ID with
different inputs is a conflict. A failed save leaves the previous published pointer usable.
Restore republishes an earlier revision through the same boundary. Each restore has a new
publication record. Changes to a draft become visible to viewers only on publication.

## 8. Home Assistant command contract

Command names below are the proposed `urdash/` WebSocket contract. Use the authenticated
connection's user identity on the server. Caller-supplied project and entity IDs are inputs
to authorization. Responses expose only the fields permitted for the caller.

| Commands | Request and response behavior |
| --- | --- |
| `capabilities/list` | Returns the permitted entity catalog and an optional page cursor. Query inputs can filter by area, entity domain, or search text. |
| `projects/library`, `projects/covers` | Subscribe to authorized library rows or fetch static cover recipes for up to eight projects. The server selects each visible revision. |
| `projects/create`, `projects/list`, `projects/get` | Create a project or return authorized metadata and the current version. A viewer retrieves only the permitted published projection. |
| `projects/update`, `projects/delete`, `projects/share` | Owner operations with expected project version. Apply changes, delete the project, or replace its viewer grants. |
| `generation/start`, `generation/status`, `generation/cancel` | Start from a brief and base version, optionally with selected nodes. Return a job ID, status, diagnostics, and a result revision ID when complete. |
| `revisions/list`, `revisions/get`, `revisions/checkout` | Return authorized draft history and revision details. Checkout updates the owner's active draft pointer to an existing revision using the expected project version. |
| `publication/publish`, `publication/restore` | Accept target revision, expected project version, and operation ID. Return the active revision and stable route. |
| `dashboard/subscribe` | Stream a permitted projection and state changes for the current published revision or an owner preview. Recheck access when a revision or permission changes. Remove subscriptions on disconnect. |
| `actions/invoke` | Validate the published revision, action, input, and access before dispatch. Return a sanitized result, confirmation requirement, or actionable error. |

Expected errors include `invalid_document`, `not_found`, `forbidden`, `stale_revision`,
`operation_conflict`, `capability_unavailable`, `confirmation_required`, and
`provider_unavailable`. Return validation diagnostics as code, severity, document path,
and message. Use a consistent access-safe response for missing and undisclosed projects.
Frontend state changes should distinguish retryable failures, reload-required conflicts,
and intentional cancellations.

A subscription starts with a dashboard snapshot that includes the revision ID and permitted
bindings. Subsequent events identify the revision and changed binding IDs. On access or
revision change, replace the projection or end the subscription. The client resubscribes
after reconnect and discards events that do not match its current snapshot.

## 9. Renderer and accessibility

Use the same renderer in preview and production, with mode-specific bindings and action
adapters. Reconcile nodes by stable IDs. A frequent sensor update should patch its bound
value and related properties while preserving focus, scroll, and input state elsewhere.
Unsubscribe when a view unmounts or the connection closes. Handle reconnect with a fresh
authorized snapshot and discard obsolete subscription events.

Use native controls where possible. Interactive nodes need accessible names, programmatic
state, logical focus, keyboard operation, and adequate touch targets. Text needs readable
contrast in each supported theme and state. Motion follows the user's reduced-motion setting.
Verify each profile with long labels and localized units. Dynamic status changes must
remain understandable without relying on color alone.

## 10. Security and privacy

- Filter entity context to the intersection of user-approved scope and Home Assistant read
  permissions. Limit provider requests to the prompt, scoped capability data, and needed draft
  excerpts. Keep Home Assistant credentials, raw history, and camera streams local.
- Validate all model output as data. Render text as text and resolve styles, expressions, and
  assets through typed, bounded primitives. Reject raw executable code, arbitrary URLs, and
  undeclared actions in documents.
- Authorize every project read, subscription, publication, and device operation on the server.
  Recheck after permission changes, and revoke dependent subscriptions and actions.
- Bound document complexity, input sizes, subscription count, model job concurrency, and
  history requests. Collect safe diagnostic codes, timings, and outcomes without logging
  credentials or full provider payloads by default.

## 11. Failure and recovery

| Condition | Required behavior |
| --- | --- |
| Entity unavailable or removed | Keep the layout usable, show an unavailable reading, and disable the corresponding control. |
| Permission revoked | Remove affected data and stop updates. Reject further control attempts under that user's session. |
| Provider offline or invalid result | Keep the last valid draft visible and the published dashboard operational. Show generation status and retry guidance. |
| Concurrent edits or publishes | Reject stale writes without replacing an accepted revision. Offer reload and retry against the new version. |
| Restart or connection loss | Reopen the stored project and published revision. Resume dashboard state subscriptions after reconnect. Resolve incomplete jobs without automatically publishing. |
| Unsupported document version | Show an actionable version error and preserve the stored document for a supported migration. |

## 12. Installation and upgrade

Ship the local integration package with all required frontend assets and a config flow.
Test supported Home Assistant versions and companion browser clients against the packaged
release. The panel should open after installation with a stable dashboard route. Generation
setup requires provider configuration. A provider error leaves published dashboards accessible.

v3 starts with its own dashboard schema and storage namespace. Preserve existing Home
Assistant configuration during upgrade. Exercise upgrades and rollback between v3 packages.

**Scope decision, Chi, 2026-12-11.** The previous v2 compatibility and restore requirements
and HACS staging and release requirements are canceled for this delivery. v2 was a local test
release, and UrDash has not been published through HACS.

## 13. Milestones and acceptance

| Milestone | Acceptance |
| --- | --- |
| 1. First runnable dashboard | Install the packaged integration in disposable Home Assistant. Use the normal prompt UI and a deterministic adapter to produce two responsive views with live temperature, light power, and brightness for a dimmable light. Preview in simulation, publish, restart Home Assistant, and operate the controls. Verify owner and viewer permissions and stale publication rejection. |
| 2. Live generation and refinement | Use a live provider to generate distinct phone and tablet layouts for the same scope. Request a style-only change and verify unchanged bindings. Refine one node, restore a prior revision, and verify that canceled or failed generation preserves the last valid revision. |
| 3. Coverage and beta | Exercise climate, covers, scenes, media, weather with generated vector icons, and Recorder-backed charts using representative Home Assistant devices and data. Verify accessible controls, revoked permissions, unavailable devices, history gaps, and fresh install, upgrade, and rollback. |
| 4. Broader layout and publication | Verify floor plans and spatial interactions on touch, keyboard, and narrow layouts. Evaluate the Lovelace adapter and project export with safe publication and recovery tests before offering them. |

### Reference dashboard acceptance

All eight cases are required for complete v3 coverage. Milestone 1 remains the first runnable
slice. Use the normal generation, preview, and publication flow on one UrDash install. Give
the generator a reproducible brief, an authorized fixture catalog, and any approved photos.
Capture the generated dashboard at the reference composition and at phone width. Compare
grouping, proportions, styling, legibility, and control states. For cropped or promotional
images, score the visible dashboard or widget area only. Each case must also pass the live
check below. A screenshot embedded as a card cannot pass these interaction checks.

| Reference | Visual target | Required change in fixture and expected result |
| --- | --- | --- |
| 001 · Energy and lighting | Gradient header, environmental readings, history bars, connected power nodes, and independent light tiles. | Reverse grid import to export, then set it to zero. The connection reverses and then goes idle. Operating one light updates only its target. |
| 002 · Activity and system | Pale raised surfaces, seven rounded bars, segmented battery, habit rings, and focus sparkline. | Change Water from 5/7 to 6/7. Only its arc and label change. Change one activity day and insert a gap in focus history. Check the bar and the line break. |
| 003 · Sculpted mobile controls | Recessed vertical tracks, paired shadows, weather and media panels, round shortcuts, and bottom dock. | Pause playback and set volume to 35%. The media icon and speaker track follow the player. The adjacent level stays independent. Check vertical adjustment by keyboard and touch. |
| 004 · Mobile sensors and dimmers | Clock and greeting, paired sensor cards with filled sparklines and timestamped extrema, and wide light controls. | Load two known histories with different extrema and times. Verify values, times, units, and gaps for each, then set one light to 10% while its neighbor stays off. |
| 005 · Wide weather and rooms | A 16-column composition with a photo-backed weather panel, hourly curve, daily ranges and icons, media, and room photos. | Change one hourly point and one daily low. Verify the two positions and local labels. At phone width the hourly and daily series remain distinguishable. |
| 006 · Room and EV kiosk | Three columns with a room photo, shortcut pills, EV charge bar, calendar and camera tiles, and tabbed device controls. | Select one of two fans and change speed. Only the chosen fan receives the command. Update EV charge to 76%, open permitted details, and check the camera’s unavailable state with a restricted viewer. |
| 007 · Dark home overview | Translucent favorites and status cards, room summaries, and hourly electricity bars colored by thresholds. | Move one hourly value across a threshold and open the kitchen window. Check the bar’s height and color, the kitchen tile, and the security summary. Other rooms retain their states. |
| 008 · Heating and utilities | Clock rail, heating temperatures, tank and bar fills, battery list, liquid water meter, and localized equipment switches. | Raise oil level from 36% to 60%. Both fills and the label agree. Check annual m³ and daily liters separately, toggle the heating light, and verify the green emergency switch still reads “AUS” when off. |

Record the brief, fixture version, renderer version, screenshots, and the visual and functional
outcome under each reference ID. Also exercise reduced motion, permission loss, missing data,
and narrow-screen reflow across the suite. See [M3 evidence](M3_VISUAL_EVIDENCE.md) for results and pending device checks.

Release evidence includes schema and contract tests, layout checks at representative widths,
integration tests with users who have different grants, a concurrent-publish test, and a
provider failure or cancellation test. Measure successful generations, repair rate,
generation latency, active subscriptions, and update responsiveness before setting
final performance limits. Publish supported Home Assistant versions, device coverage,
and known gaps with each release.

| Verification | Required result |
| --- | --- |
| Contract | The sample and two-view fixtures validate. Unknown types, mismatched action input, dangling references, and over-budget documents return specific diagnostics. The renderer displays every accepted node. |
| Device interaction | A permitted user can switch the light and set brightness on a dimmable fixture. A switch-only fixture has no brightness control. Preview issues no Home Assistant device calls. |
| Access lifecycle | An unassigned Home Assistant user cannot open the project. An assigned viewer sees only permitted bindings. Revoking a grant stops the subscription and prevents later actions. |
| Revision conflicts | Two publishers using one expected version produce one accepted write. A retry with the same operation ID gives the same result. Restore activates the selected prior version. |
| Recovery | Restart restores published content and viewers. A timed-out or canceled generation leaves existing revisions available even if a provider response arrives late. |
| Responsive behavior | At representative phone, tablet, and desktop widths, controls are usable by touch and keyboard. Updating a live value during a slider drag preserves the interaction. |
| Generated weather icons | Generate two visually distinct icon sets for the same weather entity. Verify current and forecast variant selection, day and night behavior, missing and denied data fallbacks, accessible names, and rejection of invalid or over-budget artwork. A style-only edit preserves the weather binding. |
| Animated weather icons (beta) | Preview and publish falling rain beneath a stationary cloud. Change a temperature reading mid-loop and verify continuity. Switch the weather fixture to snow and verify rain stops and snow starts. Exercise hidden-view pause/resume, the global animation setting, and a live reduced-motion preference change. Verify a readable static snow icon, cleanup on unmount, and validation errors for a missing layer or excess tracks. |

## 14. Decisions for review

| Decision | Current proposal |
| --- | --- |
| Initial home for published dashboards | UrDash sidebar within Home Assistant. Evaluate a Lovelace adapter after the runtime is proven. |
| Provider and sign-in | Start with one documented structured-output provider. Confirm credential UX and whether an officially supported subscription connection is available. |
| Supported versions | Set minimum Home Assistant and browser versions from the first real integration and release-package tests. |
| Runtime and storage limits | Fix initial schema and job budgets before implementation ships. Set resource and retention limits using representative dashboard measurements. |
| High-risk actions | Introduce only after the confirmation flow, permission checks, and device-specific failure behavior pass integration tests. |

The [design brief](urdash-v3-design.md) gives the product overview. The
[rewrite plan](urdash-next-stage-plan.md) records the repository review and implementation order.

## 15. Phase 2 · Reference dashboard gaps

This backlog records follow-up design work from the [eight reference dashboards](v3-dashboard-examples/README.md).
Sections 4, 5, and 13 define the current contracts and acceptance scope. Phase 2 is separate
from delivery milestone 2. Where a reference shows a value or an icon, the gap below states
the condition under which reproducing its behavior would require an additional contract.

### Implemented Phase 2 functional contracts

#### F06 · Phone-system shortcuts

A published project exposes a user-initiated Companion navigation link
`homeassistant://navigate/urdash/<projectId>` and a selectable dashboard path
for manual shortcuts. Construct only from a local project ID, never a prompt,
arbitrary URI, credential or service name. There is no automatic invocation.
The OS decides whether an app is installed and the destination HA checks
access. Preview never launches native actions from generated shortcuts.
Neither browser nor Companion supplies this panel with an authenticated
per-phone capability and consent contract for Wi-Fi, Bluetooth, alarms,
app launching or settings writes. Show unsupported targets disabled with an
explanation. An approved HA switch reports and changes that entity only.
See [device acceptance](M3_DEVICE_CHECK.md) for platform sources and checks.

#### F09 · Playback progress and seeking

New read-only position nodes select `playback: true`. Seek sliders use the
`seek_media` action. Existing unmarked value nodes retain their layout.
The media_position reading carries duration in seconds, media_position_updated_at
as epoch milliseconds when trustworthy, a track change token and rate 1 for
playing, 0 otherwise. Use the sample without extrapolation if its timestamp is
absent, future or invalid. Clamp to duration. Replace the sample on player
reports, pause, stop or track change. Never infer a seek from volume support.
Only a readable and controllable media_player with SEEK, a finite position,
positive duration and playing or paused state can seek. Use a native range,
whole seconds from zero to floor(duration). Input previews locally, change
commits once, cancel discards. Preview only simulates. Recheck publication,
scope, access, track, bounds and capabilities at invocation. Call only
media_player.media_seek with seek_position. Acceptance is not confirmation:
the current HA sample remains authoritative until a new report arrives.
Missing permission or capability leaves a read-only track, missing timing an
indeterminate one. Test touch, keyboard, stale events and revocation.

#### F13 · Independent readings on flow nodes

For every flow, keep up to three ordered numeric vertex readings separate
from directed edges. Each has a label, an approved binding and optional W/kW
target, precision and signed display. Preserve measured sign, never infer or
sum edges. In 001 use grid_import= and grid_export= for separate readings,
optionally alongside grid= for the signed net measurement and edge. Do not
create a net edge from gross values. Redact and mark missing readings
individually, including after revocation. Verify three rows inside the same
circle and independent updates in a standard flow.

#### F02 · Viewer name in greetings

Set `viewerName: true` on a greeting clock, sensor greeting, or dark greeting. At render
time read the active Home Assistant account’s display name from the signed-in client. Trim
whitespace and fall back to the unpersonalized greeting if the name is blank, absent, or
withdrawn. A greeting with no viewer binding keeps its previous behavior. Determine the
greeting from the local hour in the configured HA zone with morning before 12:00, afternoon
before 18:00, and evening thereafter. Support English, Dutch, German, and Traditional
Chinese, with English for unsupported languages. Render the name as plain text. Re-evaluate
on viewer-context changes and the clock tick. Keep viewer identity out of documents, exports,
provider inputs, and shared subscription snapshots.

Accept when two viewers of the same revision see their own name, a missing name produces
a generic greeting, and a context change removes the old name. Preview and publication use
the same client runtime context and send no device command.

#### F04 · Relative step buttons

Use `stepButtons: true` on a numeric slider or enum select to show minus and plus with
a live readout. The kiosk’s existing `kioskSteps: true` uses the same behavior. For a numeric
range, choose the nearest strictly higher or lower supported value, including the upper
endpoint for a fan with a partial final step. For enum controls, step through the currently
advertised order without wrapping. Disable the impossible direction at a boundary and both
directions when reading or control is unavailable. Keep the buttons keyboard reachable.

Preview moves an isolated value, announces **Simulated**, and makes zero device calls.
A published press targets one declared action and direction. The server checks the current
published revision, scope, permissions and capability, takes a lock for that entity, and
derives the target from a fresh HA reading. It waits for HA to confirm the new reading before
advancing a queued press. Bound the pending queue, stop it on failure or unavailable state,
and clear unsent presses on view change or revocation. A request already in flight remains
bound to the original action. A step at a boundary does not dispatch a service.

Accept rapid +/− presses, discrete and decimal steps, off-grid readings, enum boundaries,
withdrawn permissions, tab changes, and stale or unconfirmed values with no extra dispatch.

#### F12 · Power and brightness in one dimmer row

A brightness slider may name `dimmerPowerId`, a live Boolean power binding for the same
light. An optional `dimmerToggleId` names that light’s approved Boolean power action and puts
a native toggle in the same row. An existing paired power control can serve the row without
this optional action. Require the brightness slider to bind the same light’s normalized
0–100 percent reading and use its approved brightness operation. Keep a non-dimmable light
as a power control only.

Power off overrides retained brightness and shows **Off** with zero fill. If power is
unknown or denied show **Unavailable** and disable control. If power is on but brightness
is unknown, keep the available power toggle and show an unavailable level. Committing zero
turns the light off. Committing a positive level from off turns it on at that level in one
HA command. Treat a drag as local until committed, preserve native keyboard and pointer
operation, and let authoritative readings settle the published display. Preview updates
both indications locally and announces **Simulated** with zero service calls.

Accept a retained level while off, a dim from off, the zero endpoint, missing levels,
read and control revocation, and no change to adjacent lights.

#### F01 · Next matching event and local-day countdown

A live `calendar_event` binding may include `eventFilter: { contains, days? }`. Match the
trimmed title using a Unicode-normalized, case-insensitive literal substring of 1–80
characters. Query one approved calendar for overlapping events from now through the next
60 local days by default. Allow horizons from 1 through 90 days. Include an ongoing event
until its exclusive end. Use the HA zone for date-only and naive timestamps. Choose by
start instant, then end instant, then normalized title and original title. Return only the
selected title and its start plus the nonnegative difference between local dates. Calendar-day
arithmetic works across daylight-saving boundaries. Distinguish no matching event from
unavailable data. Treat ongoing events as **Today**.

Use `calendarCountdown: true` on a value card bound to that filtered result. Recheck on
calendar changes, a bounded periodic refresh and local midnight. Cancel outstanding rendering
on unmount and clear results upon revocation. Refresh and selection are read-only in both
modes. Check current access again after fetching calendar data.

Accept skipping an earlier nonmatching event, stable ties, all-day and ongoing events,
spring and autumn time changes, local midnight refresh, empty and unavailable states,
and no disclosure after access is withdrawn. The prompt form accepts
`calendar_contains="GFT"` for an approved calendar, with `calendar=calendar.example`
to disambiguate when several are approved.

#### F03 · Select and name one matching entity

A `selectMatching` derived binding accepts 1–16 distinct live Boolean or enum entity
bindings with a same-type literal `match` and an empty unit. Input order is priority.
The generator sorts eligible entity IDs for stable priority and can place a named authorized
`prefer=domain.entity` first. At runtime evaluate only visible, ready inputs. Return only the
first match’s current approved display name and area together with the number of matches.
The visible name may fall back to the entity ID if its display name is blank. Never include
unselected or inaccessible names or areas in the result.

A value card shows **No matches** when visible inputs are ready and no match exists, the
selected name and optional area for one match, and **+N more** for additional matches.
When no ready authorized input exists show **Unavailable**. Re-evaluate on state, scope,
and permission changes. This is a read-only summary in preview and publication.

Accept ordered selection among two or more matches, clearing the chosen name on
revocation or state change, and never including denied inputs in the count. A prompt
requesting a matching summary of open contacts uses authorized door and window contacts
and leaves the existing numeric count recipe available. A matching summary can use another
scoped Boolean or enum field through `match_field=hvac_mode match_value=cool`.

#### F05 · Liquid gauge full scale

A meter keeps its existing fixed `max` in the reading unit, or uses
`fullScale: {target?, capacity?, bindingId?}` with no fixed `max`. A fixed target and a
rated capacity are records of `{value, unit}`. The range binding must be a distinct live
numeric binding. Resolve the owner target first, then rated capacity, then the range reading.
Evaluate only the first configured source. A missing or incompatible selected source leaves
the scale unavailable. An empty configuration explicitly represents an unspecified scale.
Support equal units and compatible length (mm, cm, m), volume (L, m³), energy (Wh, kWh) and
power (W, kW) conversions. The resolved upper bound must be positive and above `min`.

Keep the raw reading visible when the scale is unavailable and hide proportional artwork.
Clamp only the displayed fill. Distinguish a measured zero, a reading above the scale, an
unavailable reading and a revoked range or measurement. Accept live changes and permission
revocation without producing a fill from stale data. The prompt accepts `gauge=sensor.tank`
with `gauge_target=500:L`, `gauge_capacity=600:L` or `gauge_scale=sensor.rated_capacity`.

#### F10 · Interval usage from a cumulative meter

A `consumption` binding targets an approved numeric `sensor` with HA state class
`total_increasing`, a `window` of `localDay`, `previousLocalDay`, `localYear`, or
`previousLocalYear`, and an output `unit` compatible with the counter (Wh/kWh or L/m³).
A `periodUsage` card fetches this result through the read-only data API. Compute boundaries
in the HA time zone and compare UTC instants. Current periods explicitly show Partial
and an as-of time. Never extrapolate beyond the last accepted sample.

For daily `method: states` use the last fresh value at or before the start and state changes
following it through the end or observation time. The discrete increase is the positive
difference, or the new reading after a decrease that denotes a reset to zero. A missing
baseline, unit change, unknown/negative sample or stale boundary (over 120 minutes by
default, configurable with `maxGapMinutes` from 5 to 1440) makes the result unavailable.
A silence between valid HA state changes is a held value. For `method: statistics`
use complete Recorder hourly cumulative sum records with sum metadata and compatible units.
The baseline is the sum at the end of the hour immediately before the window. Require UTC
hour-aligned endpoints and contiguous finite nondecreasing sums. A year uses this method,
avoiding raw-year scans. An unaligned or incomplete baseline remains unavailable. Partial
statistics may use the last consecutive complete hour and expose its as-of timestamp.

Convert after computing the increase. Accept days with 23 or 25 hours, a year boundary,
resets, missing/stale data, incompatible units, and unauthorized retrieval. Examples
`usage=sensor.water,localDay,L,states` and
`usage=sensor.water,localYear,m³,statistics` can appear in the same prompt.

#### F11 · Published hourly tariffs

A `tariff` binding reads a single approved sensor's `raw_today`, `prices`, or `tariffs`
attribute. Arrays contain timestamped records with an offset-aware `start` and `end`, and a
finite `value` or `price`. Use the sensor's declared unit. Never infer timestamps from array
positions, change currency, or substitute a current scalar or Recorder observation.
Accept 60-minute half-open intervals aligned to the HA local day's hourly slots. Build the
day by UTC instants between consecutive local midnights. Preserve both repeated-hour slots,
skip nonexistent hours, leave absent or conflicting slots missing, and ignore off-day rows.
Prices may be negative or zero. Distinguish elapsed, current and upcoming tariffs and label
all three as published schedules.

A chart reads the series on state changes and a periodic refresh. Its data table distinguishes
repeated local hours by offset. Accept unpublished gaps, fall and spring transitions, edits
to future prices and scope removal. Generate with `tariff=sensor.energy_price,raw_today`.

#### F14 · Calibrated tank volume

A derived `tankVolume` or `tankPercent` recipe uses the provided numeric live input IDs.
`calibration` may include a published aggregate volume `totalId`, an explicit
`capacityLiters`, and up to eight `tanks` with `{bindingId, points}`. Each table provides
2–32 [millimeters, liters] pairs from zero volume through full capacity. Heights must
strictly increase, volumes must not decrease and the last volume must be positive.
Use piecewise linear interpolation at the measured level (mm, cm or m). Outside the
declared range or missing any tank, no calibrated total is available. Require distinct
tanks and declared inputs. Use the authorized finite nonnegative aggregate sensor in
L or m³ when available, otherwise use the sum of all authorized calibrated volumes.
Percentage is total liters divided by explicit positive capacity, or the sum of the
individual calibrated capacities if no explicit capacity is configured. Do not average
tank percentages or guess missing volume. Expose an over-capacity reading without
extending the fill. A published volume alone can show liters when capacity is unknown.

Accept differently shaped tanks, mixed level units, interpolation at an interior knot,
unavailable or revoked input, and aggregate fallback. The prompt accepts repeated
`tank=sensor.oil_a,0:0;400:300;1000:1200`, optional `tank_total=sensor.oil_liters`
and `tank_capacity_l=2400`.

#### F07 · Daily series children

A read-only `seriesDay` node binds a daily forecast or seven daily Recorder buckets.
Declare `item: {anchor, offset, count, field, display, min?, max?}`. The anchor is the HA
local `today`, `seriesStart` (the first returned local date), or `previousWeek`
(the previous Monday for Recorder, even when the returned data is empty). Offset is
0–13 and count is 1–14 with offset + count ≤ 14. Each independent child has a stable
local ISO-date key and a localized date label. Choose the earliest bucket on the date
and retain a missing tile when that sample or field is absent. Numeric zero is data.
Use `value` for either source and forecast `low`, `high` or `precipitationProbability`
when available. Displays are `value`, `meter` with finite ordered bounds, or `weather`
with condition and temperature. Forecast probability is expressed in percent.

Accept one tomorrow tile and a seven-day row, rollover, DST, missing dates, and revocation.
Use `daily_series=weather.home,1,1,value,weather` (offset, count, field, display);
a sensor uses the previous completed Monday–Sunday Recorder week. Meter prompts may
append `,min,max`.

#### F08 · Source-date chart annotations

Extend the existing U02 annotation rule with `timestamp` (an offset-aware RFC 3339
instant in one measured half-open bucket) and `interval` (an ordered
`{from,to}` pair of offset-aware instants, with inclusive start and exclusive end for
bucket start times). First, last, minimum and maximum operate on valid source samples;
equal extremes choose the earliest timestamp. `index` continues to count original bucket
positions, including gaps, and never moves a gap's label to its neighbor. Every visual
annotation retains its source timestamp. Evaluate selectors before collision handling;
if a label does not fit, omit it while preserving the complete value table. Do not
resample a time selector by viewport size.

Accept timestamp boundaries, repeated local hours, changing windows, extreme ties,
missing samples and resize. Generate timestamp rules from `annotation_at=<instant>`
or intervals from `annotation_between=<from>,<to>`. When several chart inputs are
present, disambiguate with `annotation_chart=sensor.example`.

All six features are read-only in Preview and publication. They reuse the project scope,
current HA read permissions and revision pointer. Fetches may query data sources.
They send zero device-control commands and never replace a missing sample with simulated data.

### UI detail gaps

| Item | Reference | Visual detail left open | Definition to add in Phase 2 |
| --- | --- | --- | --- |
| U01 · Horizontal dotted gridlines | 001 | Axis labels and scale do not specify the dotted guides behind the energy bars. | Give horizontal and vertical gridlines independent visibility, tick alignment, stroke color, thickness, and solid, dashed or dotted patterns. |
| U02 · Point and bar label placement | 001, 005 | The highlighted number above one bar and the temperatures and icons around hourly points lack positioning rules. | Anchor an annotation selected by F08 to a bar tip or a point. Define above/below/side alignment, offset, badge fill and text, stacking of icon and number, edge clipping and collision priority on narrow cards. |
| U03 · Smoothed lines and endpoint dots | 002, 005 | The Focus sparkline ends in an outlined dot. The hourly forecast starts with a dot. The line contract leaves smoothing and endpoint geometry open. | Specify linear or bounded smooth interpolation, continuity at gaps, and start/end markers with independent size, fill and outline. Preserve visible extrema. |
| U04 · Letter spacing for small headings | 002 | The widely spaced small capitals in the widget headers cannot be requested precisely with a generic typography role. | Add bounded letter spacing relative to font size and a casing option per text role or node. Define inheritance and wrapping at narrow widths. |
| U05 · Independent area-fill gradient | 004 | Each sensor trace has a colored outline and a fill that fades toward the card baseline. Card background gradients do not describe the area under that trace. | Give the area its own baseline, clipping, gradient direction, stops and opacity, independently of the line stroke. |
| U06 · Gradient along the forecast line | 005 | Point threshold colors do not specify the continuous green-to-cyan stroke on the hourly curve. | Define stroke gradients with ordered color stops and a declared coordinate space such as the plotted time axis. Apply the stroke to visible segments while preserving gaps. |
| U07 · Liquid surface contour | 008 | A circular meter clips the fill to a disk, but leaves the gently wavy upper edge unspecified. | Add flat and shallow-wave contours with bounded amplitude and wavelength. Clip the wave at the circle and define empty and full poses. A static wave suffices for this sample. |
| U08 · Activity tracks and stepped battery segments | 002 | Rounded bars and a segment count leave two geometries open: the full-height pale track behind every activity bar and the progressively taller battery segments. | Specify shared track extent, track/fill widths, corner radii and gap for repeated bars. For segments define equal or individually specified heights, baseline alignment, spacing, and active/inactive paint. |

### UI detail contract and acceptance

These optional presentation fields extend Schema 1. Omitted fields preserve the existing
rendering, readable data table, entities, actions, and missing or revoked states. Colors use
validated hex paint. Charts use a 320 × 112 SVG coordinate space by default. Annotated charts can reserve extra height to keep their labels legible at narrow card widths.

| Item | Parameters and defaults | Acceptance |
| --- | --- | --- |
| U01 | Chart `gridlines.horizontal` and `.vertical` independently accept `ticks` (2–8, default 4), `pattern` (solid, dashed, dotted; default solid), `color` (theme text paint), and `width` (0.5–3, default 1). An absent axis is hidden. | Draw behind data, equally spaced at the same plotted value or time ticks, including the bounds. Check each axis independently in 001. |
| U02 | Chart `annotations` holds up to four ordered rules. A rule selects `max`, `min`, `first`, `last`, `all` or a zero-based `index`. `position` is above, below, left or right (default above), `offset` 0–16 (default 4), `size` 8–14 (default 10, minimum CSS px as the card narrows), `unit` none (default), series or degrees (compact ° for °C or °F), `content` value, icon or both (default value), `stack` horizontal or vertical (default vertical), and optional `fill` and `color` set badge and foreground. | Anchor to the actual value at the bucket center, including negative bars. Skip missing samples. Keep badges inside the plot's SVG, and prefer earlier rules and earlier points on collision. Forecast icons use authorized conditions and their existing asset mappings. Keep all values in the data table. |
| U03 | Chart `interpolation` is linear (default) or smooth. Optional `markers.start` and `.end` independently accept `radius` 1–6 (default 3), `fill`, `outline` and `width` 0–3 (default 1). Endpoints are hidden by default. | Smooth runs stay between adjacent samples, preserve extrema and stop at missing buckets. Render first and last measured markers independently. |
| U04 | Text, value, meter and chart nodes accept `typography.letterSpacing` 0–0.24 em and `typography.casing` natural, uppercase or lowercase. Omitted values inherit existing styles. | Style the visible heading or label and allow wrapping. Preserve accessible wording and numeric readings. |
| U05 | Area chart `areaFill` accepts `baseline` zero (default, clamped to scale) or plotMin, `direction` down (default), up or time, `opacity` 0–1 (default 0.18), and ordered `stops`. Each stop is `{offset,color,opacity?}` with normalized offset 0–1 and opacity default 1. Supply 2–6 strictly increasing offsets starting at 0 and ending at 1. | Independently fade the area inside each run to its baseline, with optional independent trace paint in `lineColor`, without tinting the line or crossing missing buckets. |
| U06 | Forecast line, sparkline and area charts accept `strokeGradient` using the same stop contract, with a shared time-axis coordinate space. Omitted paint uses the existing stroke. | Colors progress left to right over all visible segments. Missing buckets do not restart the gradient or connect runs. |
| U07 | Circular liquid meter `liquidSurface` accepts `shape` flat (default) or wave, `amplitude` 0–5 (default 2) and `wavelength` 20–100 (default 65), in percent of disk diameter. | Clip a static wave inside the circular meter, taper near empty or full, and show exact empty and full poses. |
| U08 | Bar chart `barTrack` accepts `trackWidth` and `fillWidth` (0.1–1 of a bucket, defaults 0.78 and 0.56), `trackRadius`, `fillRadius` (0–10, defaults 4 and 3), `gap` (0–0.5 of a bucket, default 0.1) and `color` (theme muted paint). The gap limits both widths. Segment meter `segmentStyle` accepts `heights` (one 0.15–1 entry per segment, default equal), `gap` (0–12 CSS px, default 5), and `active` / `inactive` paints (existing meter colors). | Tracks use a shared plot extent, including missing buckets. Center the bars over their tracks. Segments with a style align to the bottom in a horizontal meter, or to the leading edge in a vertical meter. The segments keep a compact width as the card grows. Keep the existing value-to-segment-count rule. |

U02 specifies label placement on rendered samples. F08 defines additional source-time selection. Neither inserts synthetic values or arbitrary per-item text.
The generator maps natural-language detail requests to these fields. The live layout
stage identifies a planned node by ID and can select a named preset in `uiDetails` or
set an exact presentation field in `uiOverrides` with the field's JSON value. Overrides
are limited to the node's supported fields. Both routes validate the result before save
and publish. Unrequested documents retain their existing defaults.

### 001 environment readouts and status tiles

Reuse the Schema 1 layer, grid, value and switch nodes. A layer with
`appearance: "environmentReadouts"` has a small heading and a three-column readout
grid in document order. A value's optional `readout` has a bundled `icon`
(`cloud`, `humidity` or `thermometer`), optional `digits` (0–2; default locale
format), `compactUnit` (default false) and optional `locale` (`en` or `nl-NL`; default
viewer locale). Its value comes from an approved numeric live or derived binding.
Readouts use a deep blue-violet surface, large white icons, large values and smaller
labels. Maintain three columns on phones, allow labels to wrap and render missing
values as unavailable.

A switch's optional `switchTile` has a bundled `icon` (`cake`, `dog`, `graduation`,
`shield`, `washer`, `ev`), optional `onText` / `offText` (default On / Off),
and optional `captionBindingId` for an approved numeric live or derived caption.
`captionUnit` can override the caption's displayed unit (up to 24 printable
characters). State text is the fallback for an absent or unavailable caption.
Arrange the six switches in a three-column grid with two rows. Keep approximately
square rounded tiles, a violet-to-pink gradient and white icon for true, and a dark
surface and violet-pink outline for false. Bind the stable accessible label to the
node's label and use the displayed text as its description. A native button has
switch semantics and a visible focus outline. Space and Enter activate it.
Disabled, unavailable and read-only states cannot dispatch. Published state follows
the authorized Home Assistant reading. A pending command prevents another press.
In preview, locally show the simulated switch state and label it Simulated. It
never calls an HA service. A new primary reading replaces the local simulation.

Generation recognizes a weather readout and/or status tiles request. The Dutch
preset uses Welkom, Temperatuur Buiten, Luchtvochtigheid Binnen and Temperatuur
Binnen. Briefs can bind exact approved entity IDs using `outdoor=`, `humidity=`,
`indoor=`, `cake=`, `dog=`, `graduation=`, `shield=`, `washer=`, `ev=`,
`dog_minutes=` or `graduation_minutes=`. Without an explicit target, prefer one
unambiguous compatible label. Leave incomplete groups uncomposed and report
missing slots. Live generation receives the same scoped groups and places them
without changing their bindings. Ordinary switches and input booleans can use
`set_switch_power` on their own entity after the usual permission checks. An icon
does not grant alarm, car, appliance or other domain-specific actions. 001 uses
disposable boolean helpers and live numeric sensors. Keep the current readout
and all six controls testable in preview and publication at 1280 px and 390 px.

### 001 full energy dashboard

An explicit “001 energy dashboard” or “Dutch energy dashboard” brief selects
the compact board preset. The generator uses approved slot assignments from the
brief and assembles Schema 1 components. Live generation places the assembled
board as a single layout slot and preserves its bindings. Missing slots are
reported and render without invented readings or actions.

- The board uses a navy-violet frame, a purple-to-pink banner, and two desktop
  rows with columns of approximately 37%, 24% and 37% of the usable width.
  The banner spans all columns. Weather is above the six status tiles.
  Energy spans the two right columns on top. Calendar and lights/doors occupy
  those columns beneath. At narrow widths use one readable page column and
  retain the three-column weather and status tile grids. Existing dashboards
  opt in through the `energyBoard` theme and named container appearances.
- The banner has an original bundled avatar vector, typed presence and
  countdown lists, and a 24-hour clock with a local date. A presence item
  consumes an authorized Boolean. A countdown item uses an approved
  `calendar_event` next-event reading. Use the difference between local
  calendar dates in the dashboard time zone, including across DST. Render today,
  a future day count, or unavailable for missing or past entries. Recompute as
  the local day changes. Preview and publication use the clock, never a stored
  time string. Capture evidence may fix the browser clock to 13:59 on the
  fixture's test day.
- A compact energy reading combines a bundled icon, an approved number, locale,
  precision and optional W/kW conversion. Four kWh readings and two peak/mean
  readings remain independent. The energy bars use timestamped Recorder data,
  dotted value guides, value/time labels and an anchored peak annotation.
- F13 is enabled for this board. A `flow` vertex may declare an icon, hex paint
  and up to three ordered `readings`, each with an approved numeric binding,
  short accessible label, optional unit, precision and explicit positive-sign
  display. Conversions are limited to compatible W/kW units. Readings maintain
  their own units and missing states. Render circular vertices and signed curves;
  never infer a vertex reading from incident edges or send unauthorized data.
  Energy connections can declare up to eight ordered absolute route points,
  with optional cubic control points per segment, followed by a line to the
  target. Route colors and readouts remain independent. The reference preset
  uses a shared horizontal bus with dropping curves and a horizontal battery
  branch. The peak badge may show a short, fixed square tag selected by the
  chart rule. Its bar, axis and data table continue to show the measured value.
- A calendar list consumes the next event of each explicitly approved calendar.
  Sort visible entries by start time, then document order; show local dates,
  times and event titles. Calendar details without a valid start remain
  unavailable. Format dates in a compact left column, group same-day entries
  visually and separate date groups with a rule. A banner countdown and the
  list can reuse the same binding.
- Six compact bulb switches reuse the Boolean action contract, native focus and
  preview isolation. Three door icons use approved Boolean contact readings and
  never acquire a device action. Distinguish open, closed, read-only and
  unavailable. Compact icon-only presentations retain accessible names and
  states. Narrow layouts retain minimum 44 px interactive targets.

The preset accepts `role=entity_id` in the brief. Meteorology and left tile
roles follow the prior section. For the rest of the board use `home1`, `home2`,
`gft`, `pmd`, `rest`, `paper`, `import_kwh`, `export_kwh`, `solar_kwh`,
`ev_kwh`, `trace`, `solar`, `grid`, `car`, `battery`, `house`, `peak`,
`average`, `event1`–`event5`, `light1`–`light6` and `door1`–`door3`.
Slots are explicit and respect normal read/control permissions. A sample
calendar or address stays inside the isolated fixture. A filtered calendar card uses the
F01 contract independently of the preset’s existing calendar display.

Acceptance at 1280 × 720 measures the full frame, banner, both rows, at-rest
icon proportions, labels, chart and topology. Verify preview simulation,
published single-light action, independent vertex readings, contacts, and date
handling. Keep 390 px usable and run the existing seven comparison cases.

### 002 minimal activity widget board

The explicit “minimal activity widgets” brief selects an opt-in Schema 1 board
with the reference's pale gray canvas, sage-green art, rounded raised surfaces,
measured type hierarchy, opening title and closing caption. At 1024 × 1280
the upper pair has equal widths, the lower pair gives Habits approximately
62% of its row, and the cards align to the same outer margins. At narrow widths
stack the four cards in reading order. Opening copy and the static footer are
presentation text in the preset. The four card bodies remain live.

- **Activity** uses seven fixed Monday-to-Sunday slots. A seven-bin
  `previousCalendarWeek` history query uses the last completed local
  Monday-to-Monday interval with daily Recorder statistics, including DST.
  Draw missing bins as empty tracks and use a declared positive scale maximum
  (100 by default). Weekday labels come from the timestamps in the HA zone.
  Active days uses a numeric completed count and goal, and average steps uses
  an approved numeric sensor. Both pairs of numbers and captions align with
  the leading edge of their columns. The second column starts with a thin rule
  just left of the card's center and has an inset for its text.
- **System** reads online and Wi-Fi status from approved Booleans and uses
  numeric battery %, storage and CPU readings. Existing stepped segments can
  declare one strictly ascending activation threshold per segment (fractions
  0–1), preserving default equal thresholds when omitted. The preset uses
  eight capsule segments, and shows five active at the fixture's 78%. It
  does not change the displayed battery value.
- **Habits** shows Water, Move, Read and Self Care in that order. Each ring
  uses approved completed and goal bindings with the existing live ratio
  recipe. The widget style halves the standard ring's stroke and uses a pale
  track. The caption preserves numerator and denominator. The four center
  icons are bundled line or vector artwork. An explicitly approved
  `water_toggle` Boolean action can make Water a native switch with visible
  keyboard focus and state. Real readings update the ring after the device
  responds. Preview shows Simulated and sends no device command.
- **Focus** shows a large live percent, On Track when at least 70%, and an
  alternate caption below the target. The smooth widget trend blends slopes
  through successive rises and falls without overshooting each pair of
  recorded values. A larger sage outline with a card-colored center marks
  the final recorded point. Missing intervals stay disconnected and the data
  table retains the raw values. The bottom rule and caption are presentation
  elements.

The generator assembles this board as one scoped layout slot, also used by the
live planner. Brief role assignments use `role=entity_id`. The roles are
`activity`, `active_days`, `active_goal`, `average_steps`, `battery`,
`online`, `wifi`, `storage`, `cpu`, `focus`, `water`, `water_goal`,
`move`, `move_goal`, `read`, `read_goal`, `selfcare`, `selfcare_goal`
and optional `water_toggle`. History uses the activity and focus entities.
Presence, network, power and control meaning comes from their typed approved
sources. Unavailable bindings retain placeholders, and redaction removes
unapproved auxiliary references. Preview and published snapshots resolve the
same chart and measurement scope with existing permission checks.

### 003 sculpted controls dashboard

“Sculpted mobile controls” selects a Schema 1 board with a near-white gray
canvas, lighter card faces, soft raised and recessed shadows, light gray
artwork, blue active Wi-Fi and amber levels and playback. At 720 × 1280 use a centered content
area of roughly 560 px. The time and status strip and split weekday/date row
sit above two offset square cards for quick controls and playback. Below,
the condition and temperature squares and short outlook stack to the left
of two recessed levels. The five-icon dock and an optional plain-text
credit follow the content. Use proportional spacing at smaller widths
with at least 44 px interactive areas. All glyphs are bundled line or solid
vectors.

- A `sculptedHeader` displays 24-hour HH.MM time, weekday and month/day in the HA
  timezone. Time, weekday, bell and paper-plane use light gray, and the
  month/day uses bold near-black. Its four colored dots, bell and paper-plane
  are decorative.
- A `sculptedQuick` grid pairs native Boolean switch tiles with Wi-Fi,
  Bluetooth, alarm and bell icons. Only explicitly assigned, approved HA
  controls are operable. An unavailable icon is disabled with an
  explanation. Phone and mail in the dock are likewise disabled. The center
  dock icon returns to the board and the message icon can open the approved
  forecast view. Unsupported system settings remain disabled.
- The playback card uses the selected player's title, artist and
  position/duration. With an approved SEEK action use the F09 track.
  Otherwise the existing amber meter shows the observed percentage. Use an unavailable track
  for a missing or invalid ratio. `sculptedTransport` shows previous and
  next around the central play/pause button. Center artwork and operation
  reflect player state and each action must be supported and approved.
- The weather area shows a labeled, thin-outline icon for the current condition
  and a compact degree reading. The short outlook displays the current
  condition and the daily forecast record whose date is tomorrow in HA's
  timezone. Missing or revoked forecasts show an unavailable label. It
  uses the same authenticated forecast read as the forecast chart.
- A vertical slider can specify `sculptedLevel: "percent" | "speaker"`.
  The amber fill follows the bound value or simulated value, with a visible
  white percent or speaker glyph. The same native range retains its label,
  keyboard handling, pointer/touch and focus indication. Only its approved
  action can write the bound device. Preview announces Simulated and issues
  no device command.

Use `role=entity_id` to select `weather`, `temperature` (numeric sensor),
`player`, `level` (dimmable light) and optional `wifi`, `bluetooth`,
`alarm` and `notifications` (HA Boolean entities). Omitted, incompatible or
unapproved assignments leave placeholders. The deterministic composer and
live planner share these slots. The capture fixture fixes the clock for
the reference time and sets its labels, media and weather through test HA
entities. The preset supports F09 when the selected player advertises seek.
Native phone settings remain outside this preset. F06 provides user-initiated
navigation to the published project from the workspace.

### 004 mobile sensor history dashboard

The explicit “mobile sensor history” brief selects a compact Schema 1 board
with a dark Home header, a pale gray canvas and white rounded, shadowed
cards. At 575 × 1280 the greeting spans the canvas, two sensor cards split
the next row equally, and the room heading and two light rows stack beneath
it. Keep the history pair side by side at 390 px, with legible labels and
44 px control targets. Use a dark bottom edge and short decorative home
indicator. Header symbols are decorative and represent dashboard chrome.
Do not present synthetic battery or network telemetry from the host phone.

- `sensorGreeting` accepts an optional bounded literal `name`, an approved
  weather condition binding and an optional numeric `temperatureId`. The
  HA timezone sets the greeting, 12-hour clock and weekday/date. Show the
  weather icon and available temperature. Partly cloudy layers a yellow sun
  behind a pale cloud. A missing temperature uses the
  reference's degree-only mark with an unavailable accessible label. A
  literal name is shared with the revision. It does not come from the viewer.
- An area chart with `sensorCard: {readingId, icon, digits}` uses a current
  reading and a Recorder history for the same approved sensor. Icons are
  `thermometer` or `humidity`; `digits` accepts 0–2, default 0. Render the
  current value and unit, then Min/Max with each actual occurrence time in
  the HA timezone. Use orange for the temperature trace and blue for the
  humidity trace. Give each an independent fade to the baseline and retain
  all gaps and the keyboard-accessible data table. For missing data use a
  placeholder and never attribute an occurrence time to an aggregate.
- A light row shows a native switch tile with dark, start-aligned name
  and state beside its icon and a full-width amber or gray track.
  Power takes precedence in the summary (`Off` beats a retained
  brightness). A dimmable light has a native horizontal range connected to
  its own brightness action. It can turn the light on when moved above
  zero, using HA's existing brightness operation. A pure on/off light has
  a gray resting track and toggles through its native switch. Preview
  simulates controls without device calls. An unavailable light keeps a
  disabled placeholder and missing values must never look like measured 0%.

Use `temperature=`, `humidity=`, `weather=`, `weather_temperature=`,
`dimmer=` and `sconce=` with explicitly approved role-specific entity IDs,
plus optional `name="..."` and `room="..."` literals (room defaults to
“Living Room”). Select compatible live bindings and use separate rolling
24-hour Recorder state histories. Keep this grouped board together through
the deterministic composer and live planner. Unsupported roles show
placeholders, without redirecting a control to another device.

### 005 wide weather and rooms dashboard

“Wide weather and rooms” selects a Schema 1 board with an optional editorial
introduction, a dark blue frame and Home greeting, a landscape weather
panel, a media panel, four compact home controls and a three-card room
row. At 1280 × 1280 the feature row uses a 16-column grid with 13 columns
for weather and 3 for media. The shortcut and room rows follow the visible
proportions of the reference. Keep the rightmost elements within the
dashboard. At tablet width keep forecast types side by side wherever the
card has room. Stack them and keep the photo readable on phones.

- `wideWeather` has an optional authorized current-condition binding and
  `temperatureId`, `hourlyId` and `dailyId` references. The compact current
  reading and first applicable daily high/low sit on the approved background.
  At most nine alternate hourly buckets plot a bounded smooth green-to-cyan curve
  with an outlined first marker that stays circular when the plot scales.
  Retain gaps, local times, weather icons and
  the accessible reading table. At most four daily buckets show local
  day, condition, optional precipitation and separately bound high/low
  values. Missing readings or unapproved sources have clear placeholders.
- The media card shows the approved player's live title, artist, playback
  state and compact speaker/volume readout in the playback row. The volume
  readout opens the native range control using Enter, Space or a pointer.
  Escape closes it and restores focus. Reuse the approved previous,
  play/pause, next and volume operations. Missing actions leave disabled or
  unavailable controls.
- Hallway and Garden tiles use native switches when their explicit role
  assignments have authorized power actions. Bathroom is a read-only
  humidity tile. Scenes uses the selected approved scene's named action.
  Preview simulates commands locally. The stage uses a literal optional
  greeting name and room labels. It does not use viewer identity.
- Each `wideRoom` has a label and bundled icon for living, kitchen or
  bedroom, optional numeric temperature and humidity readings, and an
  optional approved background in its layer. A dark top scrim separates
  the text from the photo. With no approved photo the labeled readings
  remain visible on the card fallback.

Role assignments use `role=entity_id`: `weather`, `temperature`, `player`,
`hallway`, `garden`, `bathroom`, `scene`, plus `living_temp`/`living_humidity`,
`kitchen_temp`/`kitchen_humidity` and `bedroom_temp`/`bedroom_humidity`.
Photo role assignments `weather_photo="..."`, `living_photo="..."`,
`kitchen_photo="..."` and `bedroom_photo="..."` match the selected project's
approved image labels. `name="..."` sets a literal greeting. The optional
`intro=true` includes the reference's layout annotation. Both generators
retain the complete layout and its approved dependencies. Photos are served
through the existing authenticated asset endpoint.

### 006 room and EV kiosk dashboard

“Room and EV kiosk” selects a single Schema 1 dashboard view. At 1280 × 800
use a pale canvas, a full-width German clock and status strip, and three
columns of comparable width with 32 px outer margins and gutters. The
left column is a tall approved room photo with a top status strip and
bottom pill shortcuts. The middle column contains paired media/vacuum
cards, Wallbox, access and mode pills, paired camera/calendar cards, and
a short utilities strip. The right column contains room-light tabs
above equipment tabs and controls. In narrow profiles place columns in
reading order and maintain 44 px touch targets. Raised white cards taper
into a pale gray lower edge.

- `kioskHeader` optionally references current condition, outdoor
  temperature, and up to two approved presence Booleans. Its German live
  local clock shows seconds and a weekday/date. Resident glyphs display
  the presence indicator when the source is available.
- A project-approved still can be assigned to each room or product card.
  The room photo uses its focal point. The TV, vacuum, two-EV art, bulb,
  fan and camera can use an approved image or a built-in outline.
  Static device artwork does not imply a live camera or device connection.
- Wallbox uses approved charge, charging power, optional remaining
  minutes, a second charge reading and a clock label. The green fill
  follows its own charge reading and distinguishes unavailable data.
- Native tabs keep lights and equipment tied to each selected target.
  `kioskSteps: true` on an authorized fan-speed slider presents −/+.
  The “Andere” room chips toggle their separately approved lights when bound.
  Each speed press uses the advertised step and bounds. A published control
  awaits live state before another press, with a timeout fallback.
  An in-flight action retains its original fan when tabs change.
  Preview simulates without device calls.
- Camera and calendar open the existing authorized native details and
  use its visibility and revocation rules. The calendar shows the
  month/day of the next event when available. Unsupported controls
  are disabled with a reason.

Both generators retain the board in one view. Use explicit `role=entity_id`
assignments for `weather`, `outside`, `resident1`, `resident2`, `room_temp`,
`room_lights`, `room_power`, `room_music`, `light1`, `ambient`, `window`,
`balcony`, `player`, `vacuum`, `charge`, `wallbox`, `remaining`, `secondary_charge`,
`entry`, `night`, `camera`, `calendar`, `guest`, `bath`, `other_light`,
`other_temp`, `fan1`, `fan2`, and optional `vent`. Approved still-image
labels use `room_photo="..."`, `media_photo="..."`, `vacuum_photo="..."`,
`ev_photo="..."`, `lamp_photo="..."`, `fan_photo="..."` and `camera_photo="..."`.
The individual lighting tabs can read optional `living_temp` and `bath_temp`
bindings. The six room chips use `place_sleep`, `place_children`, `place_wc`,
`place_hall`, `place_storage` and `place_kitchen` respectively. The optional
literal `charge_time=HH:MM` annotates Wallbox. German number formatting uses
`kioskNumber` with `digits` (0–2, default 0), `compact` (default false)
and an optional bulb, bolt or music glyph beside the reading.
Missing or incompatible bindings do not fall back to another device.

#### 006 compact room controls and information cards

The kiosk room photo is shown in grayscale, with a left-aligned focal
point by default. Present live readings directly on the photo with
bundled colored decorative glyphs at the right. Stack its seven
shortcuts in rows of four and three. Their labels stay on one line.
The visible pill is compact inside a 44 px target. Read-only contacts
remain non-interactive and retain their state text for assistive
technology.

Use `kioskPill` on a readout or button for compact presentation.
Allowed values are `plain`, `lock`, `door` and `moon`. The named icons add the
corresponding bundled glyph. Read-only values retain an accessible
reading. `kioskActionIcon` chooses an icon-only, named button using
`headphones`, `tv`, `broom` or `bubbles`. These presentation fields
keep the same action, permission and simulation behavior. Entrance,
entry request and night controls use three equal-width pills. A
contact does not imply an entry command.

The camera details button uses two decorative face emoji. Camera state
remains available to assistive technology, and unavailability stays
visible. The calendar displays an uppercase three-character month
label and a day, with the event title available to assistive technology.
The fan power readout can include `kioskSpeedId`, which must be speed
from the same bound fan. Format valid power and speed as `Ein · 10`.
The calendar puts its heading in the upper left and the month/day in
the upper right. Its details button spans both columns in a bottom pill.
A fan with speed steps uses one row of four equal-height text pills for
+, −, night mode and oscillation when those controls are present.
Oscillation retains its checked state with a white pill in both states.
The Wallbox art uses most of the card width between the readouts and
charge bar, keeping the bar and text in their existing positions.

### 007 dark home overview

“Dark home overview” selects one dashboard view with native tabs for
Home, the six room summaries, Energy, Security and Weather. Home
contains a greeting and three status badges, an hourly electricity
chart, Favorites, Status and Rooms. At 1280 × 800 the upper band uses
roughly one-third for the greeting and two-thirds for the chart. The
three lower groups use three, five and six columns respectively.
Use a dark blue and plum glow behind warm translucent cards, subtle
borders, pale text and compact bundled status icons. Favorites buttons
use the warm card surface, with the existing hover and checked
highlights. The 1280 px layout targets an 800 px canvas and allows
20 px of height variation in captures. At narrower widths the cards
wrap and the tab names remain accessible.

The dark overview tab bar displays named Add, Search, Messages and Edit
glyphs outside the tab list. The Status and Rooms group headings use
small grid glyphs and display Status markers (Fan and Gate) or Rooms
markers (Living Room, Kitchen, Bedroom and Hallway). These bundled
glyphs have accessible names and stay out of the tab order. Existing
tab navigation and approved card actions provide the interactive controls.

A `darkCard` has a short label, a bundled icon, an optional visual tone
(neutral, amber, red, blue or violet) and up to three lines. A line is
an in-order series of local text and approved live fields. Each field
can set precision (default is the locale's normal precision), compact
unit formatting, Boolean wording or a short prefix/suffix. Missing data
shows a dash and never gets replaced with a different device. A
`greeting` card uses local time and a literal optional name. A badge
uses one line. An optional approved Boolean switch or no-input action
keeps its native role, authorization and preview simulation. The home
and light counts can use already-supported matching recipes on explicitly
assigned entities. Kitchen and Security render the state of the same
selected contact. A dark overview price chart adds local six-hour time
labels, with optional bounded thresholds for off-peak, regular and high
tariffs. The daily Recorder query defaults to the local current day;
`price_previous_day=true` selects the last complete local day. Future
tariff publication is outside this layout's scope.

Use explicit `role=entity_id` assignments. Header roles are `weather`,
`outside`, `high`, `low`, `home`, `price` and `lights1` through `lights7`.
Favorites use `all_lights`, `home_mode`, `guest`, `movie`, `good_night`
and `night`. Status uses `heating`, `price`, `contact`, `presence` and
`player`. Bath / Laundry can also read an approved washer switch. Each room reads optional `<room>_temp` and `<room>_humidity`
and an optional `<room>_note` or `<room>_lights`. Room IDs are `living`,
`kitchen`, `bedroom`, `hallway`, `bath` and `guest_room`. A generator may
set `name="..."`, `price_title="..."` and `price_peak=...`. The price
defaults are 0.70 for regular pricing and 2.20 for peak. Both generators
keep approved bindings with the selected layout.

### 008 heating and utilities

“Heating and utilities board” composes one German utilities view from
explicit `role=entity_id` assignments. Both generators can select the
whole `utilitiesBoard` slot. The desktop canvas targets 1280 × 889.
A narrow status strip shows local German date and time and an optional
approved device battery reading. Below it, a fifth-width clock and
navigation rail precedes four equal content columns. The default
Heizung tab uses two columns for central heating and oil storage, the
next column for humidity and energy, and the last for batteries and
water. Six equipment cards fill a three-column, two-row area below
the first three columns. Tablet uses two content columns and phone
uses one, with the rail above the content at both widths.

The rail uses native labelled tabs with visible focus, arrow keys,
Home and End. Home and Übersichten show utility summaries. Flur, HWR,
Garage and Werkstatt show their explicitly assigned devices when
available. The clock, date and greeting follow the configured time
zone. Up to two named residents can have approved home/away readings
and bundled avatar artwork. Display the live presence above each
portrait and the resident name below. The device battery and resident readings
become unavailable when their bindings are revoked.

The board reuses the live card fields, meters and approved actions.
Utilities cards support reading, badge, statistic, battery, resident
and equipment styles. An optional short eyebrow groups equipment and
provides secondary text. A battery percentage uses a green NORMAL
status from 20% upward and a low status below 20%, with the percentage
available to assistive technology. Numeric fields may use German
grouping or the dot-decimal display in the reference. A missing input
shows a dash and keeps its position without selecting another entity.

Roles `supply`, `return_temp`, `hot_water` and `heating_active` feed
central heating. `oil_percent` drives both fills on a 0–100% range.
`oil_liters`, `oil_level`, `oil_tank1` through `oil_tank3`,
`oil_price`, `oil_year` and `oil_normal` provide separate readings.
There is no inferred conversion from individual tank levels to volume.
The oil section places its single-line heading beside the status badge.
`humidity` and `warm` feed the deep red climate card. `power`, `heating_energy`
and `light_energy` feed energy. The six battery roles are
`battery_burner`, `battery_pump`, `battery_circuit`,
`battery_hot_water`, `battery_water` and `battery_thermostat`.
`water_percent` drives the circular fill, while `water_year`,
`water_day` and `water_temp` are independent readings. The circular
fill uses a shallow wave and only the explicit percentage controls it.
`meter_year` is an optional four-digit display label and defaults to
an undated annual label.

`burner`, `ignitions`, `pump`, `light`, `circuit`, `emergency`
and `water_sensor` supply the equipment cards. Compatible, approved
pump, light, circuit and emergency switch controls use native Boolean
switch semantics, AN/AUS state text and preview simulation. Emergency
keeps its green card surface even when its state is AUS. Read-only
sensors never gain a command. `hall_light`, `garage_light`,
`workshop_light` and `vacuum` are optional tab devices. Vacuum start
retains the existing confirmation requirement. The rail accepts
`resident_one`, `resident_two`, `resident_one_name="…"`,
`resident_two_name="…"` and `device_battery`. Graphics use bundled
vector symbols and CSS gradients.

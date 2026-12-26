# Delivering HTML reports, kinship charts and optional PDF exports

Open when creating or updating `<case>/report.html`, generating SVG charts with `scripts/kinship_charts.py`, or exporting `<case>/report.pdf`. Skip for plain-text or Markdown replies.

## Standalone HTML report (default deliverable)

Deliver a standalone, readable HTML report, e.g. `<case>/report.html`. Use the editorial layout in `assets/report.template.html` by default, with a family tree in the header and links from displayed relationships to their evidence. Adapt the tree and sections to known facts using the template comments. For a reader's connected-family-only tree follow `references/evidence-protocol.md` (`## Connected tree for the reader`). Fill the document language, text direction and all visible and accessible text in the output language, including navigation, legends, alternative text and chart descriptions. Preserve names in their original scripts and choose suitable system fonts. Other available tools may generate the HTML. Text or Markdown suffices for a short answer. Honor an explicitly requested format.

- Retain archival references and links. Include photos, military service, repression and other topics as the case warrants; missing photos or an incomplete answer need not delay the report.
- Retain original images. Crop or downsize working copies only when useful, preserving legibility.
- A detailed family report may separate the narrative from the work plan. Select a timeline, tree locating the reader, map, record images, glossary or ready-to-send letters according to the task and evidence.

Check HTML readability, links and images and give the user a link to the file. If HTML generation is unavailable, deliver useful results in an available format, explain the limitation and continue research.

## Optional SVG kinship charts (`scripts/kinship_charts.py`)

For a conventional chart, optionally use `scripts/kinship_charts.py --case-dir <case> --root <person_id>`. It writes local landscape/portrait ancestor charts, fans, hourglasses and descendant lists in SVG. Pass `--lang en` or `--lang ru` for those languages; the default is `ru`. For chart selection, generations, focus, links and output folder see the README or `--help`. For any other output language, localize the generated SVG titles, labels and evidence notes before delivery.

- Parent branches are neutral. Do not infer sex, father/mother roles or biology from names or assign Ahnentafel numbers.
- Show relationship types and statuses from the register, including limits and omissions.
- Save SVGs outside the skill folder.
- Names remain visible and dates are hidden for living people and people of unknown living status. These private working files supplement the HTML evidence. Apply normal privacy rules (`references/privacy-and-safety.md`) before sharing.

## PDF export

PDF собирается по умолчанию вместе с готовым HTML. Порядок сборки и постраничной проверки — `SKILL.md`, шаг 12.

**Windows.** [Chromium reports](https://issues.chromium.org/issues/562403601) describe failed Windows logons when some builds start with a fresh profile. Repeated launches can [lock the account](https://issues.chromium.org/issues/541310282). This exporter uses a temporary profile. If a browser launch coincides with a failed logon, avoid retrying that browser. Keep the HTML and use another available local renderer for a requested PDF. To check the HTML without launching a browser, run `python3 scripts/build_pdf.py --html /path/to/report.html --check-only` from the skill directory. This check creates no PDF.

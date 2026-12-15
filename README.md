# Varun Jakkampudi | Engineering Portfolio

A responsive, dependency-free site for GitHub Pages. Only public project evidence is included. No contact form, tracker, third-party fonts, personal contact details, employer claims, or project credentials.

**Live site:** [Engineering Portfolio](https://varunjakkampudi-tech.github.io/portfolio/)

## Site preview

![Portfolio homepage with a navigation bar and an engineering diagram that connects web interfaces, APIs, and storage.](docs/portfolio-preview.png)

Screenshot of the actual homepage served locally. Start with [Selected work](index.html#work), then follow the [case studies](case-studies.html) for design decisions and public source references, or open the [printable engineering brief](engineering-brief.html) for a shorter overview.

## Local preview

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1` and open http://127.0.0.1:8000/. No build is required. The site uses relative asset URLs, so it can live at either a domain root or a repository subpath.

## Repository map

- [index.html](index.html) holds the project summaries, navigation, and page structure.
- [case-studies.html](case-studies.html) walks through three design decisions, failure modes, trade-offs and pinned public source references.
- [engineering-brief.html](engineering-brief.html) is a printable summary of public project evidence, not a copy of a private résumé.
- [styles.css](styles.css) controls the responsive layout and presentation.
- [favicon.svg](favicon.svg) is the local site icon.
- `.nojekyll` keeps the deployment static.

## How this portfolio is served

GitHub Pages serves files from this repository as-is. Project source links leave the portfolio; the case studies' pinned GitHub links are evidence, not runtime dependencies. The portfolio has no backend.

```mermaid
flowchart TD
    accTitle: How the portfolio is served
    accDescr: A visitor requests a static page from GitHub Pages. The home page, case studies, and printable engineering brief share a stylesheet and favicon. Case studies link to pinned sources in public GitHub project repositories.
    browser["Visitor's browser"] -->|Requests a page| pages["GitHub Pages · static files"]
    pages --> home["Portfolio home"]
    pages --> brief["Printable engineering brief"]
    pages --> cases["Case studies"]
    home --> assets["Shared CSS and SVG favicon"]
    brief --> assets
    cases --> assets
    cases -.->|Links to pinned sources| github["Public GitHub project repositories"]
```

## Before publishing

Run `python -B .github/scripts/check-site.py` from the repository root. GitHub Actions runs the same offline check for local pages, assets, fragment links, and the focusable skip target. It also verifies the homepage’s [Open Graph](https://ogp.me/) URL and tracked screenshot metadata. It does not check outbound sites, visual layout, or social-platform crawler caches.

The browser smoke check serves all three routes under a local `/portfolio/` path. At 320, 390, and 1440 CSS pixels, Chromium verifies that the shared stylesheet loaded, the page has no horizontal overflow, and the keyboard skip link moves focus into the main content. It runs with page JavaScript disabled and reduced motion enabled. The engineering brief also generates an A4 PDF and checks that print styles hide site navigation while retaining the three project cards.

```sh
python -m pip install -r .github/scripts/browser-requirements.txt
python -m playwright install chromium
python -B .github/scripts/check-browser.py
```

On Linux, use `python -m playwright install --with-deps chromium` if the system dependencies are missing. GitHub Actions runs the browser check separately from static navigation. These checks do not visit outbound links or certify native browsers, assistive technology, or physical printing.

## Publish after reviewing

1. Check the spelling, project summaries, and outbound links. Do not add private details or uploads.
2. Put the contents of this folder at the repository root on the chosen source branch. Include the empty `.nojekyll` file.
3. In GitHub, select **Settings → Pages → Deploy from a branch**, then the approved branch and **/(root)**. Verify the deployed URL shown by GitHub. [GitHub Pages source instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
4. Check the public URL in an incognito browser including a narrow viewport.

## Evidence

The feature and status notes come from the public README files for [CareerScope](https://github.com/varunjakkampudi-tech/careerscope), [OraOne](https://github.com/varunjakkampudi-tech/OraOne), and [FixHub24](https://github.com/varunjakkampudi-tech/FixHub24). Refresh those notes before adding launch, adoption, or performance claims. No claim of customer adoption or employment is made.

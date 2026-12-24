#!/usr/bin/env python3
"""Rebuild the shared parts of every page: the <head>, the top bar, the footer
and sitemap.xml. Page bodies stay hand-written.

    python3 tools/build.py          rewrite the pages and the sitemap
    python3 tools/build.py --check  exit 1 if a page or the sitemap is stale
    python3 tools/indexnow.py --all  send every URL to IndexNow (CI sends changes after each deploy)

To add a page, write its <main> into <path>/index.html and add it to PAGES.
A file without <body> is taken as the <main> alone and gets the full frame.
"""
import datetime, hashlib, html, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://skiff.solutionscay.com/"
ANALYTICS = "WBND0Nn9GdlmCPxIRT8H3Q"
PUBLISHER = {"@type": "Organization", "name": "Solutions Cay LLC", "url": "https://solutionscay.com/"}

APP = {
    "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Skiff",
    "description": "The multi-agent coding terminal. Run Claude Code, Codex and other agents in parallel on Linux and macOS. They send each other tasks and report back.",
    "applicationCategory": "DeveloperApplication", "operatingSystem": "Linux, macOS",
    "license": "https://opensource.org/licenses/MIT", "url": SITE, "downloadUrl": SITE + "download/",
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": PUBLISHER,
}

def article(path, headline, description, published, modified=None):
    return {
        "@context": "https://schema.org", "@type": "TechArticle", "headline": headline,
        "description": description, "datePublished": published, "dateModified": modified or published,
        "author": PUBLISHER, "mainEntityOfPage": SITE + path,
    }

def webpage(path, name, description, kind="WebPage"):
    """A plain page about the app, with its place under the home page."""
    return {
        "@context": "https://schema.org", "@type": kind, "name": name, "description": description,
        "url": SITE + path, "about": {"@type": "SoftwareApplication", "name": "Skiff", "url": SITE},
        "publisher": PUBLISHER,
        "breadcrumb": {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Skiff", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": name, "item": SITE + path},
        ]},
    }

# path: the folder under the site root ("" is the home page).
# og_title and og_desc default to title and desc.
# The home page has its own bar and footer (frame=False), and its own styles and
# scripts in place of site.css (each stamped ?v=<hash>). The other pages share
# its look: site.css takes the fonts and the art from assets/home/, and the bar
# has the same day and evening switch (look.js).
HOME = "assets/home/"
LOOK = HOME + "look.js"
THEME = ('<meta name="theme-color" content="#fbfcfd" media="(prefers-color-scheme: light)">\n'
         '<meta name="theme-color" content="#0c1422" media="(prefers-color-scheme: dark)">\n')
PAGES = [
    dict(path="", title="Skiff: the multi-agent coding terminal for Claude Code, Codex and more",
         desc="Run Claude Code, Codex and other agents in one window on Linux or macOS. See which session needs you and send work across projects with Admiral.",
         ld={**APP, "description": "Run coding agents side by side in one desktop window. Skiff groups their terminals by project and Git worktree."}, frame=False, styles=[HOME + "home.css"],
         scripts=[(HOME + "look.js", ""), (HOME + "crew.js", " defer"), (HOME + "panes.js", " defer")],
         head_more='<meta name="theme-color" content="#99bbfb" media="(prefers-color-scheme: light)">\n'
                   '<meta name="theme-color" content="#0465b4" media="(prefers-color-scheme: dark)">\n'
                   f'<link rel="preload" href="{HOME}fonts/inter-latin-vf.woff2" as="font" type="font/woff2" crossorigin>\n'),
    dict(path="download/", title="Download Skiff", desc="Download Skiff for Linux x86_64 (.deb, .rpm, AppImage) and macOS on Apple Silicon (.dmg). Free and open source under the MIT license.",
         og_desc="Skiff for Linux x86_64 (.deb, .rpm, AppImage) and macOS on Apple Silicon (.dmg).", ld=APP),
    dict(path="gallery/", title="Skiff screenshots and videos",
         desc="Screenshots and videos of Skiff by version, newest first."),
    dict(path="support/", title="Skiff support",
         desc="Get help with Skiff. Report a bug, ask a question, or suggest a feature."),
    dict(path="claude-code/", title="Run multiple Claude Code sessions on Linux and macOS | Skiff",
         og_title="Run multiple Claude Code sessions on Linux and macOS",
         desc="Run Claude Code sessions side by side in Git worktrees on Linux and macOS. Each flags when it waits for approval. Free and open source.",
         og_desc="A free, open-source desktop app for Claude Code. Sessions side by side in Git worktrees, approval and finished flags, and sessions that keep running after you close the window."),
    dict(path="codex/", title="Run Codex CLI sessions side by side on Linux and macOS | Skiff",
         og_title="Run Codex CLI sessions side by side on Linux and macOS",
         desc="Run Codex CLI next to Claude Code and other agents on Linux and macOS. Sessions sit in Git worktrees and flag when they need approval. Free and open source.",
         og_desc="A free, open-source desktop app for Codex CLI and other coding agents. Sessions in Git worktrees, approval and finished flags, and sessions that keep running after you close the window."),
    dict(path="gemini-cli/", title="Run Gemini CLI and Antigravity CLI side by side | Skiff",
         og_title="Run Gemini CLI and Antigravity CLI side by side",
         desc="Run Antigravity CLI or Gemini CLI next to Claude Code and Codex on Linux and macOS. Sessions sit in Git worktrees and flag approvals. Free and open source.",
         og_desc="A free, open-source desktop app for Google's Antigravity CLI, Gemini CLI and other coding agents. Sessions in Git worktrees, approval and finished flags, and sessions that keep running after you close the window."),
    dict(path="grok-cli/", title="Run Grok Build CLI sessions side by side on Linux and macOS | Skiff",
         og_title="Run Grok Build CLI sessions side by side on Linux and macOS",
         desc="Run xAI's Grok Build CLI next to Claude Code and Codex on Linux and macOS. Sessions sit in Git worktrees and ring when they need approval. Free, open source.",
         og_desc="A free, open-source desktop app for Grok Build and other coding agents. Sessions in Git worktrees, approval flags, and sessions that keep running after you close the window."),
    dict(path="opencode/", title="Run OpenCode sessions side by side on Linux and macOS | Skiff",
         og_title="Run OpenCode sessions side by side on Linux and macOS",
         desc="Run OpenCode next to Claude Code, Codex and other agents on Linux and macOS. Sessions sit in Git worktrees and flag approvals. Free and open source.",
         og_desc="A free, open-source desktop app for OpenCode and other coding agents. Sessions in Git worktrees, approval and finished flags, and sessions that keep running after you close the window."),
    dict(path="guides/", title="Skiff guides: running coding agents",
         desc="The Skiff user guide, and guides to running Claude Code, Codex and other coding agents: Git worktrees, parallel sessions and sessions that keep running.",
         ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": "Skiff guides", "url": SITE + "guides/",
             "publisher": PUBLISHER, "mainEntity": {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": SITE + "guides/" + slug + "/"} for i, slug in enumerate(
                     ["skiff-user-guide", "run-coding-agents-in-parallel", "keep-agent-sessions-running", "git-worktrees-for-coding-agents"])]}}),
    dict(path="guides/skiff-user-guide/", title="Skiff user guide | Skiff", og_title="Skiff user guide", css="guides/skiff-user-guide/guide.css",
         desc="How to set up Skiff and run coding agents in it: Admiral and the Skippers, projects and fleets, sessions and groups, diffs and files, Mission control, the Ledger, workspaces, Settings, schedules and Hosts. Includes Linux and macOS shortcuts.",
         ld={"@context": "https://schema.org", "@type": "CollectionPage", "name": "Skiff user guide", "url": SITE + "guides/skiff-user-guide/", "dateModified": "2026-12-24",
             "publisher": PUBLISHER, "mainEntity": {"@type": "ItemList", "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": SITE + "guides/skiff-user-guide/" + slug + "/"} for i, slug in enumerate(
                     ["set-up-admiral", "projects-and-fleets", "sessions-and-groups", "side-panel-diffs-and-files", "focus-mode-and-mission-control", "drop-images", "ledger", "workspaces", "settings", "schedules", "hosts"])]}}),
    dict(path="guides/skiff-user-guide/set-up-admiral/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Set up Admiral, Skippers and task types | Skiff user guide", og_title="Set up Admiral, Skippers and task types",
         desc="How to name the Skiff agent, pick its agent and model, set the project and fleet Skippers, and tell Admiral which agent runs each kind of task.",
         ld=article("guides/skiff-user-guide/set-up-admiral/", "Set up Admiral, Skippers and task types", "How to name the Skiff agent, pick its agent and model, set the project and fleet Skippers, and tell Admiral which agent runs each kind of task.", "2026-10-29", "2026-12-24")),
    dict(path="guides/skiff-user-guide/projects-and-fleets/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Projects, fleets and the first start | Skiff user guide", og_title="Projects, fleets and the first start",
         desc="How to add projects to Skiff, make worktrees, put projects in fleets, and start Admiral, project Skippers and fleet Skippers.",
         ld=article("guides/skiff-user-guide/projects-and-fleets/", "Projects, fleets and the first start", "How to add projects to Skiff, make worktrees, put projects in fleets, and start Admiral, project Skippers and fleet Skippers.", "2026-10-29")),
    dict(path="guides/skiff-user-guide/sessions-and-groups/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Sessions, groups, tiles and themes | Skiff user guide", og_title="Sessions, groups, tiles and themes",
         desc="How to start agent sessions in Skiff, put them side by side in groups, lay out the panes, and give projects and sessions their own theme.",
         ld=article("guides/skiff-user-guide/sessions-and-groups/", "Sessions, groups, tiles and themes", "How to start agent sessions in Skiff, put them side by side in groups, lay out the panes, and give projects and sessions their own theme.", "2026-10-29", "2026-12-24")),
    dict(path="guides/skiff-user-guide/side-panel-diffs-and-files/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Side panel, diffs and files | Skiff user guide", og_title="Side panel, diffs and files",
         desc="How to read the Skiff side panel, review a change in the peek, and browse and open the files of a worktree.",
         ld=article("guides/skiff-user-guide/side-panel-diffs-and-files/", "Side panel, diffs and files", "How to read the Skiff side panel, review a change in the peek, and browse and open the files of a worktree.", "2026-10-29")),
    dict(path="guides/skiff-user-guide/focus-mode-and-mission-control/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Focus mode, maximize and Mission control | Skiff user guide", og_title="Focus mode, maximize and Mission control",
         desc="How to hide the chrome with focus mode, fill the window with one pane, and see every agent in Mission control: the hierarchy in Crew, a timeline in the Recorder.",
         ld=article("guides/skiff-user-guide/focus-mode-and-mission-control/", "Focus mode, maximize and Mission control", "How to hide the chrome with focus mode, fill the window with one pane, and see every agent in Mission control: the hierarchy in Crew, a timeline in the Recorder.", "2026-10-29", "2026-12-01")),
    dict(path="guides/skiff-user-guide/drop-images/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Drop images | Skiff user guide", og_title="Drop images",
         desc="How to give an agent an image or a file in Skiff: drop or paste it on a pane, and find it again in the Files library.",
         ld=article("guides/skiff-user-guide/drop-images/", "Drop images", "How to give an agent an image or a file in Skiff: drop or paste it on a pane, and find it again in the Files library.", "2026-10-29", "2026-12-24")),
    dict(path="guides/skiff-user-guide/ledger/", type="article", css="guides/skiff-user-guide/guide.css",
         title="The Ledger and result files | Skiff user guide", og_title="The Ledger and result files",
         desc="How to follow the tasks Admiral and the Skippers run in the Ledger panel, and open the result files they write.",
         ld=article("guides/skiff-user-guide/ledger/", "The Ledger and result files", "How to follow the tasks Admiral and the Skippers run in the Ledger panel, and open the result files they write.", "2026-10-29", "2026-12-24")),
    dict(path="guides/skiff-user-guide/workspaces/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Workspaces | Skiff user guide", og_title="Workspaces",
         desc="How to show only some projects and fleets in Skiff with a workspace: new, edit, save, save as, open and close.",
         ld=article("guides/skiff-user-guide/workspaces/", "Workspaces", "How to show only some projects and fleets in Skiff with a workspace: new, edit, save, save as, open and close.", "2026-10-29")),
    dict(path="guides/skiff-user-guide/settings/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Settings | Skiff user guide", og_title="Settings",
         desc="The Skiff Settings pages: Agents, Usage, Sessions, Disk use, Files, Appearance and themes, Open with, and Hosts over SSH.",
         ld=article("guides/skiff-user-guide/settings/", "Settings", "The Skiff Settings pages: Agents, Usage, Sessions, Disk use, Files, Appearance and themes, Open with, and Hosts over SSH.", "2026-10-29", "2026-12-24")),
    dict(path="guides/skiff-user-guide/schedules/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Schedules | Skiff user guide", og_title="Schedules",
         desc="How to send a prompt to Admiral or a Skipper at set times with a Skiff schedule, and follow each run in the Ledger.",
         ld=article("guides/skiff-user-guide/schedules/", "Schedules", "How to send a prompt to Admiral or a Skipper at set times with a Skiff schedule, and follow each run in the Ledger.", "2026-11-10")),
    dict(path="guides/skiff-user-guide/hosts/", type="article", css="guides/skiff-user-guide/guide.css",
         title="Hosts: agents on your servers | Skiff user guide", og_title="Hosts: agents on your servers",
         desc="How to add a server to Skiff over SSH, pass its check list, and work with agents on several Hosts at once from one window.",
         ld=article("guides/skiff-user-guide/hosts/", "Hosts: agents on your servers", "How to add a server to Skiff over SSH, pass its check list, and work with agents on several Hosts at once from one window.", "2026-12-01", "2026-12-24")),
    dict(path="guides/git-worktrees-for-coding-agents/", type="article",
         title="Git worktrees for coding agents: a practical guide | Skiff",
         og_title="Git worktrees for coding agents: a practical guide",
         desc="How to use git worktrees to run Claude Code, Codex and other coding agents in parallel without edits colliding: the commands, the pitfalls, and how to clean up.",
         ld=article("guides/git-worktrees-for-coding-agents/", "Git worktrees for coding agents: a practical guide",
                    "How to use git worktrees to run Claude Code, Codex and other coding agents in parallel without edits colliding: the commands, the pitfalls, and how to clean up.",
                    "2026-10-05", "2026-12-24")),
    dict(path="guides/run-coding-agents-in-parallel/", type="article",
         title="Run coding agents in parallel: a practical guide | Skiff",
         og_title="Run coding agents in parallel: a practical guide",
         desc="How to run Claude Code, Codex and other coding agents in parallel: pick tasks that don't overlap, give each agent a worktree, know which one needs you, and merge the results.",
         ld=article("guides/run-coding-agents-in-parallel/", "Run coding agents in parallel: a practical guide", "How to run Claude Code, Codex and other coding agents in parallel: pick tasks that don't overlap, give each agent a worktree, know which one needs you, and merge the results.", "2026-10-06", "2026-11-02")),
    dict(path="guides/keep-agent-sessions-running/", type="article",
         title="Keep coding agent sessions running after you close the terminal | Skiff",
         og_title="Keep coding agent sessions running after you close the terminal",
         desc="How to keep Claude Code, Codex and other agents running when the terminal closes: tmux, non-interactive modes, what a reboot ends, and how to resume.",
         ld=article("guides/keep-agent-sessions-running/", "Keep coding agent sessions running after you close the terminal", "How to keep Claude Code, Codex and other agents running when the terminal closes: tmux, non-interactive modes, what a reboot ends, and how to resume.", "2026-10-06", "2026-11-02")),
]

# The pages without their own JSON-LD: the agent pages, the gallery and support.
for _p in PAGES:
    if "ld" not in _p and _p["path"] in ("gallery/", "support/", "claude-code/", "codex/", "gemini-cli/", "grok-cli/", "opencode/"):
        _p["ld"] = webpage(_p["path"], _p.get("og_title", _p["title"]), _p["desc"],
                           "ContactPage" if _p["path"] == "support/" else "WebPage")

def a(s):
    return html.escape(s, quote=False).replace('"', "&quot;")

def filehash(rel):
    return hashlib.sha1(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]

def head(p, up, css):
    og_title = p.get("og_title", p["title"])
    og_desc = p.get("og_desc", p["desc"])
    url = SITE + p["path"]
    extra = ""
    if p.get("css"):
        extra = f'<link rel="stylesheet" href="{up}{p["css"]}?v={filehash(p["css"])}">\n'
    if p.get("styles"):
        styles = p.get("head_more", "") + "".join(f'<link rel="stylesheet" href="{up}{s}?v={filehash(s)}">\n' for s in p["styles"])
    else:
        styles = (THEME + f'<link rel="preload" href="{up}{HOME}fonts/inter-latin-vf.woff2" as="font" type="font/woff2" crossorigin>\n'
                  f'<link rel="stylesheet" href="{up}site.css?v={css}">\n')
    scripts = "".join(f'<script src="{up}{s}?v={filehash(s)}"{attrs}></script>\n' for s, attrs in p.get("scripts", [(LOOK, "")]))
    ld = ""
    if p.get("ld"):
        ld = '<script type="application/ld+json">\n' + json.dumps(p["ld"], separators=(",", ":"), ensure_ascii=False) + "\n</script>\n"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(p["title"], quote=False)}</title>
<meta name="description" content="{a(p["desc"])}">
<meta property="og:title" content="{a(og_title)}">
<meta property="og:description" content="{a(og_desc)}">
<meta property="og:type" content="{p.get("type", "website")}">
<meta property="og:site_name" content="Skiff">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}social-preview.png?v=9">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta property="og:image:alt" content="Skiff: the multi-agent coding terminal">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="{up}favicon.png">
{styles}{extra}{scripts}<script src="https://analytics.ahrefs.com/analytics.js" data-key="{ANALYTICS}" async></script>
{ld}</head>
"""

# The same as in index.html. The skip link's target and look.js's marker are in it
# too: look.js watches a ".get .main" on every page, and not every page has one.
def bar(up):
    links = f"""<a href="{up}guides/">Guides</a>
        <a href="{up}gallery/">Gallery</a>
        <a href="https://github.com/solutionscay/skiff/wiki">Wiki</a>
        <a href="https://github.com/solutionscay/skiff">GitHub</a>"""
    return f"""<header class="bar">
  <a class="skip" href="#content">Skip to the content</a>
  <div class="wrap">
    <a class="word" href="{up or './'}" aria-label="Skiff home">SKIFF</a>
    <nav class="wide" aria-label="Main">
        {links}
    </nav>
    <div class="end">
      <button class="look" type="button" role="switch" aria-checked="false" aria-label="Evening look" title="Day or evening" hidden>
        <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.5 1.5M17.2 17.2l1.5 1.5M18.7 5.3l-1.5 1.5M6.8 17.2l-1.5 1.5"/></svg>
        <svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.2A8.3 8.3 0 0 1 9.8 4a8.3 8.3 0 1 0 10.2 10.2z"/></svg>
      </button>
      <a class="btn main" href="{up}download/">Download</a>
      <details class="menu">
        <summary aria-label="Menu"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 8h16M4 16h16"/></svg></summary>
        <nav aria-label="Main">
        {links}
        </nav>
      </details>
    </div>
  </div>
  <span class="get" hidden><i class="main"></i></span>
  <span id="content" tabindex="-1"></span>
</header>"""

def footer(up):
    return f"""<footer>
  <div class="wrap">
    <span>Skiff · MIT license · © 2026 Solutions Cay LLC</span>
    <a href="https://github.com/solutionscay/skiff">GitHub</a>
    <a href="https://github.com/solutionscay/skiff/wiki">Wiki</a>
    <a href="https://www.youtube.com/playlist?list=PLFZ-W0mLJPqY">YouTube</a>
    <a href="https://github.com/solutionscay/skiff/issues">Issues</a>
    <a href="{up}support/">Support</a>
    <a href="{up}gallery/">Screenshots</a>
    <a href="https://buy.stripe.com/6oU4gz5Ejb4hgsm9mRcZa04">Tip</a>
  </div>
</footer>"""

def render(p, old, css):
    up = "../" * p["path"].count("/")
    if "<body>" not in old:
        old = f"<body>\n\n{bar(up)}\n\n{old.strip()}\n\n{footer(up)}\n</body>\n</html>\n"
    body = old[old.index("<body>"):]
    if not p.get("frame", True):
        return head(p, up, css) + body
    body = re.sub(r'<header class="bar">.*?</header>', lambda m: bar(up), body, count=1, flags=re.S)
    body = re.sub(r"<footer>.*?</footer>", lambda m: footer(up), body, count=1, flags=re.S)
    return head(p, up, css) + body

def main_of(text):
    m = re.search(r"<main\b.*?</main>", text, flags=re.S)
    return m.group(0) if m else text

def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout

# The sitemap date is the last commit that changed the page's <main>.
# Head, bar and footer restamps (CSS key, og:image) are not content changes.
def lastmod(rel, text):
    today = datetime.date.today().isoformat()
    log = [l.split() for l in git("log", "--format=%H %cs", "--", rel).splitlines()]
    if not log or main_of(git("show", f"{log[0][0]}:{rel}")) != main_of(text):
        return today
    for (_, date), (older, _) in zip(log, log[1:]):
        if main_of(git("show", f"{older}:{rel}")) != main_of(text):
            return date
    return log[-1][1]

def main():
    check = "--check" in sys.argv
    css = hashlib.sha1(open(os.path.join(ROOT, "site.css"), "rb").read()).hexdigest()[:8]
    stale, urls = [], []
    for p in PAGES:
        rel = p["path"] + "index.html"
        f = os.path.join(ROOT, rel)
        old = open(f, encoding="utf-8").read()
        new = render(p, old, css)
        if new != old:
            stale.append(rel)
            if not check:
                open(f, "w", encoding="utf-8").write(new)
        urls.append((SITE + p["path"], lastmod(rel, new)))
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls)
    sm += "</urlset>\n"
    smf = os.path.join(ROOT, "sitemap.xml")
    if open(smf, encoding="utf-8").read() != sm:
        stale.append("sitemap.xml")
        if not check:
            open(smf, "w", encoding="utf-8").write(sm)
    for s in stale:
        print(("stale: " if check else "wrote: ") + s)
    sys.exit(1 if check and stale else 0)

if __name__ == "__main__":
    main()

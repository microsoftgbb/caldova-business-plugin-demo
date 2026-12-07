#!/usr/bin/env python3
"""Generate small Playwright scripts that build the Caldova Sales plugin in the Microsoft IQ portal.

Run each generated file with the Playwright MCP tool browser_run_code_unsafe (filename=...).
Texts are read from plugin/spec.md §3 at run time, so they're pasted exactly.

  python scripts/iq_js.py summary T-02 "Discount approval (company default, FY27)"
  python scripts/iq_js.py open-add "How we sell"            # open a group's Add context picker
  python scripts/iq_js.py pick "How we sell" Files "Caldova Selling Method"
  python scripts/iq_js.py wait                               # wait until no item is still generating
  python scripts/iq_js.py group "Live numbers"               # add a group with this title
  IQ_PATH="Caldova Sales/Annterra Pharma" python scripts/iq_js.py group "QBRs"   # work in a section
  python scripts/iq_js.py rename "New group" "Market"        # rename a group and confirm after a reload
  python scripts/iq_js.py summaries "T-10=Cassandra Dunn" "T-11=David Power"   # paste spec texts, in sequence
  python scripts/iq_js.py verify "T-10=Cassandra Dunn"       # reload, then compare saved texts with the spec
  python scripts/iq_js.py suggest "Emails"                   # start Copilot's finder (searches all work content)
  python scripts/iq_js.py suggestions "Emails"               # wait for it and list what it suggests
  python scripts/iq_js.py accept "Emails" "Subject A" "Subject B"   # keep only these suggestions and accept
"""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def load_items() -> dict:
    """Read every item's Summary and When-to-use from plugin/spec.md §3, so pasted texts always match the spec."""
    spec = (ROOT / "plugin/spec.md").read_text(encoding="utf-8")
    items = {}
    for block in re.split(r"\n(?=#### )", spec):
        m = re.match(r"#### ([A-Z]{1,2}-\d{2}) · (.+)", block)
        if not m:
            continue
        def field(label):
            r = re.search(rf"- \*\*{label}[^:]*:\*\* (.+)", block)
            return r.group(1).strip() if r else None
        items[m.group(1)] = {"title": m.group(2).strip(), "summary": field("Summary"), "when": field("When to use")}
    return items


ITEMS = load_items()
OUT = ROOT / ".playwright-mcp/iq"
FRAME = '[data-testid="iframe-page-ms-iq"]'
J = lambda v: json.dumps(v, ensure_ascii=False)
# Node the scripts work on: the plugin root, or a section, e.g. IQ_PATH="Caldova Sales/Annterra Pharma".
IQ_PATH = os.environ.get("IQ_PATH", "Caldova Sales")
PLUGIN_URL = "https://app.iq.microsoft.com/workloads/ms-iq/home?path=" + quote(IQ_PATH, safe="")

HEAD = f"""async (page) => {{
  const f = page.frameLocator('{FRAME}');
  const sleep = (ms) => page.waitForTimeout(ms);
  const PLUGIN_URL = {J(PLUGIN_URL)};
  const groupItem = (group) => f.getByRole('listitem').filter({{ has: f.getByRole('textbox', {{ name: 'Description for ' + group }}) }}).last();
  async function openAdd(group) {{
    const dialog = f.getByRole('dialog', {{ name: 'Add context' }});
    // An open picker belongs to whichever group opened it, so always start from a fresh one.
    for (let i = 0; i < 3 && (await dialog.count()); i++) {{ await page.keyboard.press('Escape'); await sleep(700); }}
    const li = groupItem(group);
    // "Add content to <group>" only exists in the DOM while the group is hovered.
    const add = f.getByRole('button', {{ name: 'Add content to ' + group, exact: true }});
    const emptyAdd = li.getByRole('button', {{ name: 'Add context' }});
    for (let i = 0; i < 20 && !(await add.count()) && !(await emptyAdd.count()); i++) {{
      await li.scrollIntoViewIfNeeded(); await li.hover(); await sleep(1000);
    }}
    if (await add.count()) {{
      await li.hover();
      try {{ await add.click({{ timeout: 4000 }}); }} catch (e) {{ await add.focus(); await add.press('Enter'); }}
    }} else {{
      await emptyAdd.first().click();
    }}
    await dialog.waitFor({{ state: 'visible', timeout: 10000 }});
    return dialog;
  }}
  async function settle() {{
    // After a navigation the list renders, re-fetches and renders again; wait until the item count holds steady.
    let last = -1, same = 0;
    for (let i = 0; i < 30 && same < 2; i++) {{
      await sleep(1500);
      const n = await f.getByRole('button', {{ name: /^Details for / }}).count();
      if (n > 0 && n === last) same++; else same = 0;
      last = n;
    }}
    return last;
  }}
  async function goHome() {{
    // Scripts act on the node in PLUGIN_URL; get there first if another node (or another section) is open.
    if (page.url() === PLUGIN_URL) return;  // a prefix test can't tell a section path from a group path
    await page.goto(PLUGIN_URL); await ensureLoaded(); await settle();
  }}
  async function ensureLoaded() {{
    // After a 409 ("Content couldn't be loaded"), Retry leaves the editor read-only, so navigate again instead.
    // A section can sit on its loading skeleton for a minute or more, so be patient before reloading.
    for (let i = 0; i < 24; i++) {{
      const first = f.getByRole('listitem').filter({{ has: f.getByRole('textbox', {{ name: 'Group title' }}) }}).first();
      if (await first.count()) {{
        await first.hover(); await sleep(600);
        if (await f.getByRole('button', {{ name: 'Add group' }}).count()) return true;
      }}
      if ((await f.getByText("Content couldn't be loaded").count()) || i % 8 === 7) {{
        await sleep(8000);
        await page.goto(PLUGIN_URL);
      }}
      await sleep(3000);
    }}
    return false;
  }}
"""


def summary_js(item_id: str, name: str) -> str:
    it = ITEMS[item_id]
    md = f"## Summary\n\n{it['summary']}\n\n## When to use\n\n{it['when']}\n"
    return HEAD + f"""  const name = {J(name)};
  const panel = f.getByRole('complementary', {{ name: 'Context details' }});
  await f.getByRole('button', {{ name: 'Details for ' + name, exact: true }}).click({{ timeout: 15000 }});
  await sleep(1200);
  const edit = panel.getByRole('button', {{ name: 'Edit summary', exact: true }});
  await edit.waitFor({{ state: 'visible', timeout: 90000 }});
  await edit.click();
  const box = panel.getByRole('textbox', {{ name: /^Edit Markdown for / }});
  await box.waitFor({{ state: 'visible', timeout: 15000 }});
  await box.fill({J(md)});
  let saved = false;
  for (let i = 0; i < 40 && !saved; i++) {{ await sleep(750); saved = (await panel.getByText('Autosaved').count()) > 0; }}
  await sleep(3000);
  await f.getByRole('button', {{ name: 'Close panel' }}).click();
  await sleep(3000);
  return {{ item: {J(item_id)}, name, saved }};
}}"""


def summaries_js(*pairs: str) -> str:
    """summaries ID=Display name ...: paste the spec Summary and When-to-use into each item's Markdown editor, one after another."""
    jobs = []
    for pair in pairs:
        item_id, name = pair.split("=", 1)
        it = ITEMS[item_id]
        jobs.append({"id": item_id, "name": name, "md": f"## Summary\n\n{it['summary']}\n\n## When to use\n\n{it['when']}\n"})
    return HEAD + f"""  const jobs = {J(jobs)};
  const panel = f.getByRole('complementary', {{ name: 'Context details' }});
  const out = [];
  await page.goto(PLUGIN_URL);  // a fresh load: after many edits "Edit summary" can stop responding
  if (!(await ensureLoaded())) return {{ error: 'editor not available' }};
  await settle();
  for (const job of jobs) {{
    try {{
      for (let i = 0; i < 24 && (await f.getByRole('button', {{ name: /^Stop adding / }}).count()); i++) await sleep(5000);
      await f.getByRole('button', {{ name: 'Details for ' + job.name, exact: true }}).click({{ timeout: 15000 }});
      await sleep(1500);
      const edit = panel.getByRole('button', {{ name: 'Edit summary', exact: true }});
      await edit.waitFor({{ state: 'visible', timeout: 60000 }});
      for (let i = 0; i < 30 && !(await edit.isEnabled()); i++) await sleep(1000);
      if (!(await edit.isEnabled())) {{ out.push({{ id: job.id, ok: false, reason: 'Edit summary disabled' }}); await f.getByRole('button', {{ name: 'Close panel' }}).click(); continue; }}
      await edit.click();
      const box = panel.getByRole('textbox', {{ name: /^Edit Markdown for / }});
      await box.waitFor({{ state: 'visible', timeout: 15000 }});
      await box.fill(job.md);
      await sleep(4000);
      await f.getByRole('button', {{ name: 'Close panel' }}).click();
      await sleep(6000);  // the save is a section operation; the next one is rejected (409) while it runs
      out.push({{ id: job.id, ok: true }});
    }} catch (e) {{
      out.push({{ id: job.id, ok: false, reason: String(e).slice(0, 160) }});
    }}
  }}
  return out;
}}"""


def open_add_js(group: str) -> str:
    return HEAD + f"""  const d = await openAdd({J(group)});
  return {{ open: await d.count() }};
}}"""


def pick_js(group: str, tab: str, query: str, option: str) -> str:
    return HEAD + f"""  await goHome();
  const d = await openAdd({J(group)});
  const tab = d.getByRole('tab', {{ name: {J(tab)}, exact: true }});
  if (await tab.count()) {{ await tab.click(); await sleep(600); }}
  let search = d.getByRole('textbox', {{ name: 'Search contexts' }});
  if (!(await search.count())) {{
    // Empty group: the search box sits above the picker, inside the group's list item.
    search = f.getByRole('listitem').filter({{ has: f.getByRole('textbox', {{ name: 'Description for ' + {J(group)} }}) }})
      .getByRole('textbox', {{ name: 'Search for context with Copilot' }}).first();
  }}
  if ({J(query)}) {{ await search.fill({J(query)}); }}
  await sleep(3500);
  const options = d.getByRole('option');
  const names = await options.evaluateAll(els => els.map(e => e.getAttribute('aria-label') || e.innerText.replace(/\\s+/g, ' ').trim()));
  const target = options.filter({{ hasText: {J(option)} }});
  if (!(await target.count())) return {{ picked: false, seen: names.slice(0, 12) }};
  await target.first().click();
  await sleep(1500);
  return {{ picked: true, seen: names.slice(0, 6) }};
}}"""


def wait_js() -> str:
    return HEAD + """  for (let i = 0; i < 24; i++) {
    const busy = await f.getByRole('button', { name: /^Stop adding / }).count();
    if (!busy) return { generating: 0, waitedSeconds: i * 5 };
    await sleep(5000);
  }
  return { generating: await f.getByRole('button', { name: /^Stop adding / }).count(), waitedSeconds: 120 };
}"""


def group_js(title: str) -> str:
    return HEAD + f"""  const dialog = f.getByRole('dialog', {{ name: 'Add context' }});
  if (await dialog.count()) {{ await page.keyboard.press('Escape'); await sleep(400); }}
  await sleep(6000);  // let pending section operations finish (the portal serializes them)
  if (!(await ensureLoaded())) return {{ added: false, reason: 'editor not available' }};
  const titles = f.getByRole('textbox', {{ name: 'Group title' }});
  const read = async () => titles.evaluateAll(els => els.map(e => e.innerText.trim()));
  if ((await read()).includes({J(title)})) return {{ added: false, reason: 'exists', groups: await read() }};
  const before = await titles.count();
  await f.getByRole('listitem').filter({{ has: titles }}).last().hover();
  const add = f.getByRole('list', {{ name: 'Context groups' }}).getByRole('button', {{ name: 'Add group' }}).last();
  await add.scrollIntoViewIfNeeded();
  try {{ await add.click({{ timeout: 4000 }}); }} catch (e) {{ await add.focus(); await add.press('Enter'); }}
  for (let i = 0; i < 10 && (await titles.count()) <= before; i++) await sleep(1000);
  if ((await titles.count()) <= before) return {{ added: false }};
  await sleep(8000);  // the create must finish first, or the rename gets a 409 and is silently lost
  const t = titles.nth(await titles.count() - 1);
  await t.click();
  await t.fill({J(title)});
  await t.press('Enter');
  await sleep(8000);
  await page.goto(PLUGIN_URL);
  await ensureLoaded();
  let now = [];
  for (let i = 0; i < 15 && !now.length; i++) {{ await sleep(2000); now = await read(); }}  // the list re-renders after load
  return {{ added: true, renamed: now.includes({J(title)}), groups: now }};
}}"""


def groups_js(*titles: str) -> str:
    """Add several groups in order (each one appended at the end), confirming every title after a reload."""
    return HEAD + f"""  const wanted = {J(list(titles))};
  const dialog = f.getByRole('dialog', {{ name: 'Add context' }});
  if (await dialog.count()) {{ await page.keyboard.press('Escape'); await sleep(400); }}
  const titles = f.getByRole('textbox', {{ name: 'Group title' }});
  const read = async () => titles.evaluateAll(els => els.map(e => e.innerText.trim()));
  const fresh = async () => {{
    await page.goto(PLUGIN_URL); await ensureLoaded();
    let now = [];
    for (let i = 0; i < 15 && !now.length; i++) {{ await sleep(2000); now = await read(); }}
    return now;
  }};
  const out = [];
  let now = await fresh();
  for (const title of wanted) {{
    if (now.includes(title)) {{ out.push({{ title, skipped: 'exists' }}); continue; }}
    await sleep(4000);
    const before = await titles.count();
    await f.getByRole('listitem').filter({{ has: titles }}).last().hover();
    const add = f.getByRole('list', {{ name: 'Context groups' }}).getByRole('button', {{ name: 'Add group' }}).last();
    await add.scrollIntoViewIfNeeded();
    try {{ await add.click({{ timeout: 4000 }}); }} catch (e) {{ await add.focus(); await add.press('Enter'); }}
    for (let i = 0; i < 10 && (await titles.count()) <= before; i++) await sleep(1000);
    if ((await titles.count()) <= before) {{ out.push({{ title, added: false }}); break; }}
    await sleep(8000);  // the create must finish first, or the rename gets a 409 and is silently lost
    const t = titles.nth(await titles.count() - 1);
    await t.click();
    await t.fill(title);
    await t.press('Enter');
    await sleep(8000);
    now = await fresh();
    out.push({{ title, renamed: now.includes(title) }});
  }}
  return {{ out, groups: now }};
}}"""


def section_js(name: str, description: str) -> str:
    """Add a section under Caldova Sales: name, description, then "Blank section" (gives one "New group").
    Confirms the name and description after a reload."""
    url = "https://app.iq.microsoft.com/workloads/ms-iq/home?path=" + quote("Caldova Sales/" + name, safe="")
    return HEAD + f"""  const SECTION_URL = {J(url)};
  const nameBox = f.getByRole('textbox', {{ name: 'Section name' }});
  const descBox = f.getByRole('textbox', {{ name: 'Section description' }});
  await f.getByRole('treeitem', {{ name: /^Caldova Sales/ }}).first().hover();
  await sleep(500);
  const addSection = f.getByRole('button', {{ name: 'Add section to Caldova Sales' }});
  try {{ await addSection.click({{ timeout: 4000 }}); }} catch (e) {{ await addSection.focus(); await addSection.press('Enter'); }}
  await nameBox.waitFor({{ timeout: 15000 }});
  await sleep(6000);  // let the create finish before renaming (409 otherwise)
  await nameBox.click();
  await nameBox.fill({J(name)});
  await nameBox.press('Enter');
  await sleep(8000);
  await descBox.click();
  await page.keyboard.press('ControlOrMeta+a');
  await descBox.fill({J(description)});
  await f.getByRole('heading', {{ level: 1 }}).first().click().catch(() => {{}});
  await sleep(9000);
  let got = {{}};
  for (let attempt = 0; attempt < 3; attempt++) {{
    await page.goto(SECTION_URL);
    for (let i = 0; i < 20; i++) {{
      await sleep(2000);
      if (await f.getByText("Content couldn't be loaded").count()) break;
      got = {{ name: (await nameBox.innerText().catch(() => '')).trim(), desc: (await descBox.innerText().catch(() => '')).trim() }};
      if (got.name === {J(name)} && (await f.getByRole('region', {{ name: "Let's build your section" }}).count() || await f.getByRole('textbox', {{ name: 'Group title' }}).count())) break;
    }}
    if (got.name === {J(name)}) break;
    await sleep(8000);
  }}
  const blank = f.getByRole('button', {{ name: /^Blank section/ }});
  let blanked = false;
  if (await blank.count()) {{ await blank.click(); await sleep(8000); blanked = true; }}
  const groups = await f.getByRole('textbox', {{ name: 'Group title' }}).evaluateAll(els => els.map(e => e.innerText.trim()));
  return {{ name: got.name, nameOk: got.name === {J(name)}, descOk: got.desc === {J(description)}, blanked, groups }};
}}"""


def suggest_js(group: str) -> str:
    """Start Copilot's finder on a group ("Find context" when empty, "Suggest relevant context" otherwise).
    The picker's own search only returns items the user has recently used; this finder searches all of their work content.
    It takes 1-3 minutes, so this only starts it; read the results with the "suggestions" kind."""
    return HEAD + f"""  await goHome();
  const li = groupItem({J(group)});
  await li.scrollIntoViewIfNeeded();
  await li.hover();
  await sleep(800);
  let btn = li.getByRole('button', {{ name: 'Find context' }});
  if (!(await btn.count())) btn = li.getByRole('button', {{ name: 'Suggest relevant context' }});
  try {{ await btn.click({{ timeout: 5000 }}); }} catch (e) {{ await btn.focus(); await btn.press('Enter'); }}
  await sleep(4000);
  return {{ group: {J(group)}, started: (await f.getByText(/Finding relevant context for/).count()) > 0 }};
}}"""


def suggestions_js(group: str) -> str:
    """Wait (up to ~2 minutes) for a group's finder to finish and list its suggestions. Run again if it's still finding."""
    return HEAD + f"""  const li = groupItem({J(group)});
  const finding = () => li.getByText(/Finding relevant context for/).count();
  for (let i = 0; i < 24 && (await finding()); i++) await sleep(5000);
  const suggested = await li.getByTestId('suggest-relevant-context-dismiss').evaluateAll(els => els.map(e => e.getAttribute('aria-label').replace(/^Remove /, '').replace(/ from suggestions$/, '')));
  return {{ group: {J(group)}, stillFinding: (await finding()) > 0, suggested }};
}}"""


def accept_js(group: str, *keep: str) -> str:
    """Dismiss every suggestion except the named ones, accept the rest and wait for them to land."""
    return HEAD + f"""  const keep = {J(list(keep))};
  const li = groupItem({J(group)});
  const dismiss = li.getByTestId('suggest-relevant-context-dismiss');
  const names = await dismiss.evaluateAll(els => els.map(e => e.getAttribute('aria-label').replace(/^Remove /, '').replace(/ from suggestions$/, '')));
  const kept = names.filter(n => keep.includes(n));
  if (!kept.length) return {{ accepted: false, reason: 'none of the wanted items were suggested', names }};
  for (const n of names.filter(n => !keep.includes(n))) {{
    await li.getByRole('button', {{ name: 'Remove ' + n + ' from suggestions', exact: true }}).click();
    await sleep(700);
  }}
  await li.getByTestId('suggest-relevant-context-accept').click();
  const norm = (t) => t.replace(/[^A-Za-z0-9]+/g, ' ').trim().toLowerCase();
  let details = [];
  for (let i = 0; i < 18; i++) {{
    await sleep(5000);
    details = await f.getByRole('button', {{ name: /^Details for / }}).evaluateAll(els => els.map(e => e.getAttribute('aria-label').replace('Details for ', '')));
    const busy = await f.getByRole('button', {{ name: /^Stop adding / }}).count();
    if (!busy && kept.every(k => details.some(d => norm(d) === norm(k)))) break;
  }}
  return {{ accepted: true, kept, missing: keep.filter(k => !names.includes(k)), landed: details.filter(d => kept.some(k => norm(d) === norm(k))) }};
}}"""


def rename_js(old: str, new: str) -> str:
    """Rename a group, then reload to confirm the server kept it (a rename lost to a 409 still looks fine locally)."""
    return HEAD + f"""  const titles = () => f.getByRole('textbox', {{ name: 'Group title' }});
  const read = async () => (await titles().evaluateAll(els => els.map(e => e.innerText.trim())));
  for (let attempt = 1; attempt <= 3; attempt++) {{
    await sleep(6000);
    let now = [];
    for (let i = 0; i < 15 && !now.length; i++) {{ now = await read(); if (!now.length) await sleep(2000); }}  // the list may be re-rendering
    if (now.includes({J(new)})) return {{ renamed: true, attempt, groups: now }};
    const i = now.indexOf({J(old)});
    if (i < 0) return {{ renamed: false, reason: 'no group titled ' + {J(old)}, groups: now }};
    const t = titles().nth(i);
    await t.scrollIntoViewIfNeeded();
    await t.fill({J(new)});
    await t.press('Enter');
    await sleep(7000);
    await page.goto(PLUGIN_URL);
    await ensureLoaded();
  }}
  let now = [];
  for (let i = 0; i < 15 && !now.length; i++) {{ await sleep(2000); now = await read(); }}
  return {{ renamed: now.includes({J(new)}), groups: now }};
}}"""


def review_js(item_id: str) -> str:
    """Fill the 'Add instructions' review dialog (picked Foundry IQ, Web IQ and similar items) and add the item."""
    it = ITEMS[item_id]
    return HEAD + f"""  const d = f.getByRole('dialog', {{ name: 'Add instructions' }});
  await d.waitFor({{ state: 'visible', timeout: 15000 }});
  const summary = d.getByTestId('context-picker-review-summary');
  const when = d.getByTestId('context-picker-review-when-to-use');
  await summary.click(); await summary.fill({J(it['summary'])});
  await when.click(); await when.fill({J(it['when'])});
  await sleep(600);
  const typed = {{ summary: (await summary.innerText()).slice(0, 60), when: (await when.innerText()).slice(0, 60) }};
  const add = d.getByRole('button', {{ name: 'Add to business plugin' }});
  if (!(await add.isEnabled())) return {{ added: false, typed }};
  await add.click();
  await d.waitFor({{ state: 'hidden', timeout: 20000 }});
  return {{ added: true, item: {J(item_id)}, typed }};
}}"""


def verify_js(*pairs: str) -> str:
    """verify ID=Display name ...: read each item's saved Summary and When-to-use and compare with the spec."""
    checks = []
    for pair in pairs:
        item_id, name = pair.split("=", 1)
        it = ITEMS[item_id]
        checks.append({"id": item_id, "name": name, "s": it["summary"][:90], "w": it["when"][:90],
                       "s_end": it["summary"][-60:], "w_end": it["when"][-60:]})
    return HEAD + f"""  const checks = {J(checks)};
  const panel = f.getByRole('complementary', {{ name: 'Context details' }});
  const out = [];
  await page.goto(PLUGIN_URL);  // read what the server saved, not the editor's local copy
  await ensureLoaded();
  const items = await settle();
  const norm = (t) => t.replace(/[*_`]/g, '').replace(/\\s+/g, ' ');
  for (const c of checks) {{
    const btn = f.getByRole('button', {{ name: 'Details for ' + c.name, exact: true }});
    try {{ await btn.waitFor({{ timeout: 10000 }}); }} catch (e) {{ out.push({{ id: c.id, found: false, items }}); continue; }}
    await btn.click();
    await sleep(2500);
    const show = panel.getByRole('button', {{ name: 'Show preview', exact: true }});
    if (await show.count()) {{ await show.click(); await sleep(800); }}
    const t = norm(await panel.innerText());
    out.push({{ id: c.id, found: true,
      summary: t.includes(norm(c.s)) && t.includes(norm(c.s_end)),
      when: t.includes(norm(c.w)) && t.includes(norm(c.w_end)) }});
    await f.getByRole('button', {{ name: 'Close panel' }}).click();
    await sleep(1500);
  }}
  return out;
}}"""


if __name__ == "__main__":
    kind, args = sys.argv[1], sys.argv[2:]
    builders = {"suggest": suggest_js, "suggestions": suggestions_js, "accept": accept_js, "section": section_js, "groups": groups_js, "summaries": summaries_js, "verify": verify_js, "review": review_js, "summary": summary_js, "open-add": open_add_js, "pick": pick_js, "wait": wait_js, "group": group_js, "rename": rename_js}
    OUT.mkdir(parents=True, exist_ok=True)
    slug = "-".join(a.replace(" ", "_").replace("/", "_")[:24] for a in [kind, *args])
    path = OUT / f"{slug}.js"
    path.write_text(builders[kind](*args), encoding="utf-8")
    print(path.relative_to(ROOT))

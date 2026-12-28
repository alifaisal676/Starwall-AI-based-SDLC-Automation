"""JavaScript snippets shared by several n8n Code nodes (pasted in front of a node's own code)."""

# Jira ADF (Atlassian Document Format) -> readable markdown-ish text
ADF_TO_TEXT = r"""
function adfToText(n) {
  if (Array.isArray(n)) return n.map(adfToText).join('');
  if (!n || typeof n !== 'object') return '';
  const a = n.attrs || {}, c = adfToText(n.content || []);
  switch (n.type) {
    case 'text': {
      let s = n.text || '';
      for (const m of n.marks || []) if (m.type === 'link' && m.attrs && m.attrs.href && m.attrs.href !== s) s += ` <${m.attrs.href}>`;
      return s;
    }
    case 'inlineCard': case 'blockCard': case 'embedCard': return `<${a.url}>`;
    case 'heading': return `\n${'#'.repeat(a.level || 1)} ${c.trim()}\n`;
    case 'paragraph': return c + '\n';
    case 'listItem': return '- ' + c.trim().replace(/\n/g, '\n  ') + '\n';
    case 'hardBreak': return '\n';
    case 'codeBlock': return '```\n' + c + '\n```\n';
    case 'tableRow': return '| ' + (n.content || []).map(x => adfToText(x).trim().replace(/\n+/g, ' ')).join(' | ') + ' |\n';
    case 'table': return '\n' + c + '\n';
    case 'mediaSingle': case 'mediaGroup': return c;
    case 'media': return `[image${a.alt ? ': ' + a.alt : ''}]\n`;
    case 'rule': return '\n---\n';
    case 'mention': return a.text || '@someone';
    case 'emoji': return a.text || '';
    case 'status': return `[${a.text || ''}]`;
    default: return c;
  }
}
"""

# Build Jira ADF documents (for comments and task descriptions; avoids wiki-markup escaping problems)
ADF_BUILD = r"""
const T = (text, marks) => ({ type: 'text', text: String(text), ...(marks ? { marks } : {}) });
const strong = (t) => T(t, [{ type: 'strong' }]);
const codeT = (t) => T(t, [{ type: 'code' }]);
const link = (t, href) => T(t, [{ type: 'link', attrs: { href } }]);
const card = (url) => ({ type: 'inlineCard', attrs: { url } });
const inl = (parts) => (Array.isArray(parts) ? parts : [parts]).filter(p => p !== '' && p != null)
                         .map(p => typeof p === 'string' ? T(p) : p);
const H = (level, parts) => ({ type: 'heading', attrs: { level }, content: inl(parts) });
const P = (parts) => ({ type: 'paragraph', content: inl(parts) });
const UL = (items) => ({ type: 'bulletList', content: items.map(i => ({ type: 'listItem', content: [P(i)] })) });
const RULE = { type: 'rule' };
const DOC = (blocks) => ({ type: 'doc', version: 1, content: blocks.filter(Boolean) });
const listOrNone = (arr) => (arr && arr.length) ? UL(arr.map(String)) : P('None.');
"""

HTML = r"""
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const list = (arr) => (arr && arr.length) ? '<ul>' + arr.map(x => `<li>${esc(x)}</li>`).join('') + '</ul>' : '<p class="muted">None.</p>';
const page = (title, body) => `<!doctype html><html><head><meta charset="utf-8"><title>${esc(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body{font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;background:#f5f6f8;color:#1d2433}
 main{max-width:980px;margin:0 auto;padding:24px}
 h1{font-size:22px;margin:0 0 4px} h2{font-size:17px;margin:28px 0 8px;border-bottom:1px solid #dde1e7;padding-bottom:4px}
 h3{font-size:15px;margin:16px 0 6px} .muted{color:#667085} .card{background:#fff;border:1px solid #dde1e7;border-radius:8px;padding:16px 20px;margin:12px 0}
 .badge{display:inline-block;padding:2px 10px;border-radius:12px;font-size:13px;font-weight:600;background:#eef1f5}
 .ready{background:#dcfce7;color:#166534} .needs_clarification{background:#fef3c7;color:#92400e} .not_ready{background:#fee2e2;color:#991b1b}
 table{border-collapse:collapse;width:100%;font-size:14px} td,th{border-top:1px solid #e5e7eb;padding:6px 8px;text-align:left;vertical-align:top}
 th{background:#f9fafb} code{background:#f1f3f6;padding:1px 4px;border-radius:4px;font-size:13px}
 pre{background:#0f172a;color:#e2e8f0;padding:12px;border-radius:6px;overflow:auto;font-size:12px}
 form label{display:block;margin:10px 0 4px;font-weight:600} input,select,textarea{width:100%;box-sizing:border-box;padding:8px;border:1px solid #cbd2dc;border-radius:6px;font:inherit}
 textarea{min-height:90px} .buttons{margin-top:14px;display:flex;gap:10px;flex-wrap:wrap}
 button{padding:9px 18px;border:0;border-radius:6px;font-weight:600;cursor:pointer;font-size:14px}
 .approve{background:#16a34a;color:#fff} .revise{background:#d97706;color:#fff} .reject{background:#dc2626;color:#fff}
 .warn{background:#fff7ed;border-color:#fdba74}
 .q{background:#fff;border:1px solid #dde1e7;border-left:4px solid #d97706;border-radius:8px;padding:12px 16px;margin:10px 0}
 .q.done{border-left-color:#16a34a} .q p{margin:0 0 6px;font-weight:600} .q textarea{min-height:56px}
 .tick{display:flex;gap:8px;align-items:center;margin-top:6px;font-size:14px;color:#475467} .tick input{width:auto;margin:0}
</style></head><body><main>${body}</main></body></html>`;
"""

# Combine per-repo code finder results into the one "code_findings" object the gateway expects.
# Input: choice = /choose-repos response, results = [{repo, status, response, error}]
COMBINE_FINDINGS = r"""
function combineFindings(choice, results) {
  const reasons = Object.fromEntries((choice.repos || []).map(r => [r.repo, r]));
  const ok = results.filter(r => r.status === 'ok');
  return {
    source: choice.source || 'ai',
    repo: ok.map(r => r.repo).join(', '),
    repos: results.map(r => ({
      repo: r.repo, status: r.status, error: r.error || null,
      branch: r.response ? r.response.branch : null, commit: r.response ? r.response.commit : null,
      summary: r.response ? (r.response.summary || '') : '',
      reason: (reasons[r.repo] || {}).reason || '', confidence: (reasons[r.repo] || {}).confidence || '',
    })),
    summary: ok.map(r => `[${r.repo}] ${r.response.summary || ''}`).join('\n'),
    relevant_files: ok.flatMap(r => (r.response.relevant_files || []).map(f => ({ repo: r.repo, ...f }))),
    unknowns: [
      ...ok.flatMap(r => (r.response.unknowns || []).map(u => `[${r.repo}] ${u}`)),
      ...results.filter(r => r.status !== 'ok').map(r => `[${r.repo}] Code search failed: ${r.error}`),
    ],
    files_read: ok.flatMap(r => r.response.files_read || []),
  };
}
"""

# Teams adaptive card with a review button
TEAMS_CARD = r"""
function teamsCard(title, subtitle, facts, text, reviewUrl, jiraUrl) {
  return { type: 'message', attachments: [{ contentType: 'application/vnd.microsoft.card.adaptive', content: {
    $schema: 'http://adaptivecards.io/schemas/adaptive-card.json', type: 'AdaptiveCard', version: '1.4',
    body: [
      { type: 'TextBlock', text: title, weight: 'Bolder', size: 'Medium', wrap: true },
      { type: 'TextBlock', text: subtitle, wrap: true, isSubtle: true },
      { type: 'FactSet', facts: facts.map(([t, v]) => ({ title: t, value: String(v) })) },
      ...(text ? [{ type: 'TextBlock', text: String(text).slice(0, 1200), wrap: true }] : []),
    ],
    actions: [
      { type: 'Action.OpenUrl', title: 'Review and approve', url: reviewUrl },
      { type: 'Action.OpenUrl', title: 'Open in Jira', url: jiraUrl },
    ],
  } }] };
}
"""


# Figma section -> the text format the gateway reads (## Screen: <name>\nFigma link: <url>), max ~19k chars.
FIGMA_TEXT = r"""
function storySectionIds(file, key) {
  // sections named "<code> · <KEY> · <name>" on any page; there may be older copies
  const re = new RegExp('(^|[^A-Z0-9-])' + key.replace('-', '\\-') + '([^0-9]|$)');
  const ids = [];
  for (const page of (file.document && file.document.children) || [])
    for (const n of page.children || [])
      if (['SECTION', 'FRAME'].includes(n.type) && re.test(n.name)) ids.push(n.id);
  return ids.slice(0, 5);
}

function pickSection(nodesResponse) {
  // prefer the copy that has a "Story notes" frame, then the one with most screens
  const docs = Object.values((nodesResponse && nodesResponse.nodes) || {}).map(x => x && x.document).filter(Boolean);
  const score = d => [(d.children || []).some(c => /^story notes/i.test(c.name)) ? 1 : 0, (d.children || []).length];
  docs.sort((a, b) => { const x = score(a), y = score(b); return (y[0] - x[0]) || (y[1] - x[1]); });
  return docs[0] || null;
}

function figmaText(section, fileKey, fileName, budget = 19000) {
  const slug = encodeURIComponent((fileName || 'file').replace(/\s+/g, '-'));
  const link = id => `https://www.figma.com/design/${fileKey}/${slug}?node-id=${id.replace(':', '-')}`;
  const box = n => n.absoluteBoundingBox || { x: 0, y: 0 };
  const isImage = n => (n.fills || []).some(f => f.type === 'IMAGE');
  const texts = (n, out = []) => {
    if (n.visible === false) return out;
    if (n.type === 'TEXT' && n.characters && n.characters.trim()) out.push({ t: n.characters.trim(), b: box(n) });
    for (const c of n.children || []) texts(c, out);
    return out;
  };
  const kids = (section.children || []).filter(c => c.visible !== false);
  const labels = kids.filter(c => c.type === 'TEXT').map(c => c.characters || c.name);
  const screens = kids.filter(c => ['FRAME', 'RECTANGLE', 'INSTANCE', 'GROUP', 'COMPONENT'].includes(c.type))
    .sort((a, b) => (/^story notes/i.test(b.name) - /^story notes/i.test(a.name)) || a.name.localeCompare(b.name, 'en', { numeric: true }));
  const heads = screens.map(s => `## Screen: ${s.name}\nFigma link: ${link(s.id)}\n`);
  const fixed = heads.join('\n').length + 300 + labels.join('; ').length;
  const share = Math.max(150, Math.floor((budget - fixed) / Math.max(1, screens.length)));
  const blocks = screens.map((s, i) => {
    const t = texts(s).sort((a, b) => (Math.round(a.b.y / 8) - Math.round(b.b.y / 8)) || (a.b.x - b.b.x));
    const seen = new Set(), lines = [];
    for (const x of t) { const v = x.t.replace(/\s+/g, ' '); if (!seen.has(v)) { seen.add(v); lines.push(v); } }
    let body = lines.join(' | ');
    if (!body) body = isImage(s) || texts(s).length === 0
      ? '(This screen is a pasted image: its text cannot be read. Use the screen name only.)' : '';
    if (body.length > share) body = body.slice(0, share - 3) + '...';
    return heads[i] + body;
  });
  const head = `Figma section: ${section.name}` + (labels.length ? `\nSection labels: ${labels.join('; ')}` : '');
  return { text: [head, ...blocks].join('\n\n').slice(0, budget), screens: screens.length,
           image_screens: blocks.filter(b => b.includes('pasted image')).length };
}
"""

// Draws the scan and sends confirmed actions to Python: pywebview's bridge, else the local server.
import { ICONS } from './icons.js';

const token = (location.hash.match(/token=([\w-]+)/) || [])[1] || '';
const $ = (selector) => document.querySelector(selector);
const LABELS = { pass: 'Healthy', warn: 'Needs attention', fail: 'Fix now', skip: 'Skipped' };
const CHECK_ICONS = { disk: 'hard-drive', memory_cpu: 'cpu', uptime: 'clock', startup: 'rocket', network: 'wifi',
  updates: 'refresh-cw', services: 'cog', battery: 'battery-medium', defender: 'shield-check' };
const FIX_ICONS = { 'temp-files': 'trash-2', 'startup-apps': 'rocket', 'power-plan': 'power' };
const CONFIRM = { 'temp-files': 'Delete files', 'startup-apps': 'Turn off apps', 'power-plan': 'Switch plan' };
let shown = 0;

function icon(name) {
  return el('span', { className: 'icon', innerHTML: ICONS[name] || ICONS.gauge });
}

// A panel of the things a fix touches, as the user will see them change
function changes(fix) {
  const chips = fix.items.length ? fix.items
    : { 'temp-files': ['%TEMP%', 'older than 2 days'], 'power-plan': ['Power saver', 'to Balanced'] }[fix.id] || [];
  return el('ul', { className: 'panel changes', ariaLabel: 'What changes' }, ...chips.map((c) => el('li', { textContent: c })));
}

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child !== null && child !== undefined));
  return node;
}

async function call(name, ...args) {
  if (window.pywebview?.api) return window.pywebview.api.call(name, args);
  const response = await fetch(`/api/${name}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Token': token }, body: JSON.stringify(args),
  });
  if (!response.ok) throw new Error(`The app answered ${response.status}. Close this tab and start it again.`);
  return response.json();
}

async function run(button, name, ...args) {
  document.querySelectorAll('button').forEach((b) => { b.disabled = true; });
  if (button) button.setAttribute('aria-busy', 'true');
  try {
    render(await call(name, ...args));
  } catch (error) {
    toast(error.message);
  } finally {
    document.querySelectorAll('button').forEach((b) => { b.disabled = false; b.removeAttribute('aria-busy'); });
  }
}

function toast(message) {
  const node = $('#toast');
  node.textContent = message;
  node.classList.toggle('is-shown', Boolean(message));
  clearTimeout(toast.timer);
  if (message) toast.timer = setTimeout(() => node.classList.remove('is-shown'), 6000);
}

function confirmAction({ title, change, items = [], undo = '', ok }) {
  const dialog = $('#confirm');
  $('#confirm-h').textContent = title;
  $('#confirm-change').textContent = change;
  $('#confirm-items').replaceChildren(...items.map((item) => el('li', { textContent: item })));
  $('#confirm-undo').textContent = undo;
  $('#confirm-ok').textContent = ok;
  dialog.returnValue = 'cancel';
  dialog.showModal();
  return new Promise((resolve) => dialog.addEventListener('close', () => resolve(dialog.returnValue === 'ok'), { once: true }));
}

function countTo(target) {
  const start = shown, begin = performance.now();
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const step = (now) => {
    const t = still ? 1 : Math.min(1, (now - begin) / 900);
    $('#score').textContent = Math.round(start + (target - start) * (1 - (1 - t) ** 3));
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
  shown = target;
  $('#ring').style.strokeDashoffset = String(326.7 * (1 - target / 100));
}

function fixCard(fix) {
  const button = el('button', { className: 'btn btn--secondary', type: 'button', textContent: 'Fix it' });
  button.addEventListener('click', async () => {
    const ok = await confirmAction({ title: `${fix.title}?`, change: fix.change, items: fix.items, undo: fix.undo, ok: CONFIRM[fix.id] });
    if (ok) run(button, 'apply_fix', fix.id, true);
  });
  return el('article', { className: 'card fix span-3' },
    icon(FIX_ICONS[fix.id]),
    el('h3', { textContent: fix.title }),
    el('p', { textContent: fix.change }),
    changes(fix),
    button);
}

function undoCard(id) {
  const button = el('button', { className: 'btn btn--secondary', type: 'button', textContent: 'Undo this fix' });
  button.addEventListener('click', () => run(button, 'undo_fix', id));
  const title = { 'startup-apps': 'Startup apps turned off', 'power-plan': 'Balanced power plan on' }[id] || 'Fix applied';
  return el('article', { className: 'card fix fix--done span-3' },
    icon('refresh-cw'), el('h3', { textContent: title }),
    el('p', { textContent: 'Undo puts things back the way they were.' }),
    el('ul', { className: 'panel changes' }, el('li', { textContent: 'Saved before the change' })), button);
}

function restoreCard(demo) {
  const button = el('button', { className: 'btn btn--secondary', type: 'button', textContent: 'Create restore point' });
  button.addEventListener('click', async () => {
    const ok = await confirmAction({
      title: 'Create a restore point?',
      change: 'Windows saves a snapshot of system settings so System Restore can roll back later.',
      undo: demo ? 'Demo mode: nothing on this PC changes.' : 'Needs the app to run as administrator. Windows allows one every 24 hours.',
      ok: 'Create restore point',
    });
    if (ok) run(button, 'restore_point', true);
  });
  return el('article', { className: 'card fix span-3' },
    icon('life-buoy'),
    el('h3', { textContent: 'Restore point first' }),
    el('p', { textContent: 'Windows can roll settings back if anything feels wrong after a fix.' }),
    el('ul', { className: 'panel changes', ariaLabel: 'What changes' }, el('li', { textContent: 'System Restore' }), el('li', { textContent: 'Before fixes' })),
    button);
}

function checkCard(r) {
  const more = r.suggestion || r.details.length;
  return el('li', { className: 'card check span-4' },
    el('div', { className: 'check__head' },
      icon(CHECK_ICONS[r.id]),
      el('h3', { textContent: r.name }),
      el('span', { className: `status status--${r.status}`, textContent: LABELS[r.status] })),
    el('p', { textContent: r.summary }),
    more ? el('details', {},
      el('summary', { textContent: 'What to do' }),
      r.suggestion ? el('p', { textContent: r.suggestion }) : null,
      r.details.length ? el('ul', {}, ...r.details.map((d) => el('li', { textContent: d }))) : null) : null);
}

function render(state) {
  const { report } = state;
  const demo = state.scenario !== null;
  countTo(report.overall.score);
  $('#grade').textContent = `${report.overall.grade} health score`;
  const counts = { pass: 0, warn: 0, fail: 0, skip: 0 };
  report.results.forEach((r) => { counts[r.status] += 1; });
  $('#counts').replaceChildren(...Object.entries(counts).filter(([, n]) => n).map(([status, n]) =>
    el('div', {}, el('dt', { textContent: LABELS[status] }), el('dd', { textContent: n }))));
  $('#host').textContent = `${report.hostname} · ${report.os.name}`;
  $('#mode').textContent = demo ? 'Demo laptop with made-up data' : 'Live scan of this PC';
  $('#summary').textContent = report.plain_summary.text;
  $('#fix-count').textContent = state.fixes.length ? `Review ${state.fixes.length} fixes` : 'Review the fixes';

  $('#scenarios').hidden = !demo;
  document.querySelectorAll('[data-scenario]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.scenario === state.scenario)));

  const cards = [...state.fixes.map(fixCard), ...state.undo.map(undoCard), restoreCard(demo)];
  $('#fix-list').replaceChildren(...cards);

  $('#check-list').replaceChildren(...report.results.map(checkCard));

  const plan = report.fix_plan.length ? report.fix_plan : [{ title: 'Nothing urgent', why: 'Scan again in a month.', minutes: '' }];
  $('#plan-list').replaceChildren(...plan.map((a) => el('li', {},
    el('strong', { textContent: a.title }), el('span', { textContent: a.why }),
    a.minutes ? el('span', { className: 't-small muted', textContent: ` About ${a.minutes}.` }) : null)));
  $('#tips-icon').replaceChildren(icon('battery-medium'));
  $('#tip-list').replaceChildren(...state.tips.map((tip) => el('li', { textContent: tip })));
  toast(state.message);
}

document.querySelectorAll('[data-scan]').forEach((b) => b.addEventListener('click', () => run(b, 'scan')));
document.querySelectorAll('[data-action="save_report"]').forEach((b) => b.addEventListener('click', () => run(b, 'save_report')));
document.querySelectorAll('[data-scenario]').forEach((b) => b.addEventListener('click', () => run(b, 'scan', b.dataset.scenario)));

if (token) run(null, 'scan');
else window.addEventListener('pywebviewready', () => run(null, 'scan'));

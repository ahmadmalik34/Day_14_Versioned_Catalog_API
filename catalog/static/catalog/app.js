/* ══════════════════════════════════════════════════════════════
   The Showroom — vanilla-JS client for the Day 14 versioned API.
   The header switch flips between /api/v1/ and /api/v2/; the same
   products come back in two different shapes. Click a card to see
   the raw JSON; in v2 you can upload an image and watch the signal
   generate a thumbnail.
   ══════════════════════════════════════════════════════════════ */
'use strict';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

const state = { version: 'v1', category: '' };
let PRODUCTS = [];

// ── CSRF (needed for the multipart upload POST) ─────────────────────
function getCookie(name) {
  const m = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
  return m ? m.pop() : '';
}

// ── Toast ───────────────────────────────────────────────────────────
const toastEl = $('#toast');
let toastTimer;
function toast(msg, kind = '') {
  toastEl.textContent = msg;
  toastEl.className = 'toast show ' + kind;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (toastEl.className = 'toast'), 2600);
}

const api = (path) => `/api/${state.version}${path}`;

// ── Version switch ──────────────────────────────────────────────────
function setVersion(v) {
  state.version = v;
  $('#vBtnV1').classList.toggle('active', v === 'v1');
  $('#vBtnV2').classList.toggle('active', v === 'v2');
  $('#mhVer').textContent = v;
  $('.masthead').classList.toggle('v2', v === 'v2');
  $('#mhEndpoint').textContent = `/api/${v}/products/`;
  $('#apiLink').href = `/api/${v}/products/`;
  loadProducts();
}
$('#vBtnV1').addEventListener('click', () => setVersion('v1'));
$('#vBtnV2').addEventListener('click', () => setVersion('v2'));

// ── Categories (filter) ─────────────────────────────────────────────
async function loadCategories() {
  try {
    const res = await fetch('/api/v2/categories/');
    const data = await res.json();
    const cats = data.results || data;
    const sel = $('#categoryFilter');
    for (const c of cats) {
      const o = document.createElement('option');
      o.value = c.slug; o.textContent = c.name;
      sel.appendChild(o);
    }
  } catch { /* filter is a convenience — ignore */ }
}
$('#categoryFilter').addEventListener('change', (e) => {
  state.category = e.target.value; loadProducts();
});

// ── Products ────────────────────────────────────────────────────────
function catName(p) { return typeof p.category === 'string' ? p.category : (p.category && p.category.name) || '—'; }
function imgFor(p) { return p.thumbnail || p.image || null; }
function esc(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
function money(v) { return '$' + Number(v).toFixed(2); }

async function loadProducts() {
  const grid = $('#grid');
  grid.innerHTML = Array(8).fill('<div class="skeleton"></div>').join('');
  $('#emptyState').hidden = true;
  try {
    const qs = state.category ? `?category=${encodeURIComponent(state.category)}` : '';
    const res = await fetch(api(`/products/${qs}`));
    const data = await res.json();
    PRODUCTS = data.results || data;
    $('#resultMeta').textContent = `${PRODUCTS.length} products · GET /api/${state.version}/products/`;
    if (!PRODUCTS.length) { grid.innerHTML = ''; $('#emptyState').hidden = false; return; }
    grid.innerHTML = PRODUCTS.map(cardHTML).join('');
  } catch {
    grid.innerHTML = ''; toast('Could not load products', 'err');
  }
}

function cardHTML(p) {
  const img = imgFor(p);
  const thumb = img
    ? `<img src="${img}" alt="${esc(p.name)}" loading="lazy">`
    : `<span class="noimg">no image · v1</span>`;
  const stock = p.in_stock
    ? `<span class="stock-dot"><i></i>${p.stock} in stock</span>`
    : `<span class="stock-dot out"><i></i>Sold out</span>`;
  return `
    <article class="p-card" data-id="${p.id}">
      <div class="p-thumb">${thumb}</div>
      <div class="p-body">
        <span class="p-cat">${esc(catName(p))}</span>
        <h3 class="p-name">${esc(p.name)}</h3>
        <div class="p-foot">
          <span class="p-price">${money(p.price)}</span>
          <span class="p-sku">${esc(p.sku)}</span>
        </div>
        <div style="margin-top:8px">${stock}</div>
      </div>
    </article>`;
}

// ── JSON syntax highlight ───────────────────────────────────────────
function highlight(obj) {
  const json = JSON.stringify(obj, null, 2);
  return json
    .replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]))
    .replace(/"([^"]+)":/g, '<span class="k">"$1"</span>:')
    .replace(/: "(https?:\/\/[^"]+)"/g, ': <span class="u">"$1"</span>')
    .replace(/: "([^"]*)"/g, ': <span class="s">"$1"</span>')
    .replace(/: (-?\d+\.?\d*)/g, ': <span class="n">$1</span>')
    .replace(/: (true|false|null)/g, ': <span class="n">$1</span>');
}

// ── Drawer ──────────────────────────────────────────────────────────
const overlay = $('#drawerOverlay');
let currentId = null;

async function openDrawer(id) {
  currentId = id;
  // Always re-fetch the single object so the JSON is authoritative.
  const res = await fetch(api(`/products/${id}/`));
  const p = await res.json();
  $('#drawerVer').textContent = `GET /api/${state.version}/products/${id}/`;
  $('#drawerTitle').textContent = p.name;
  const img = imgFor(p);
  $('#drawerPreview').innerHTML = `
    ${img ? `<img src="${img}" alt="">` : ''}
    <div class="p-meta">
      <div class="nm">${esc(p.name)}</div>
      <div class="sub">${esc(catName(p))} · ${esc(p.sku)}</div>
      <div class="pr">${money(p.price)}</div>
    </div>`;
  $('#jsonVerBadge').textContent = state.version;
  $('#jsonVerBadge').className = 'badge ' + state.version;
  $('#drawerJson').innerHTML = highlight(p);

  // Upload box only exists in the v2 contract.
  const box = $('#uploadBox');
  box.hidden = state.version !== 'v2';
  $('#uploadStatus').hidden = true;
  $('#uploadLabel').textContent = 'Choose an image — a thumbnail is generated automatically';

  overlay.hidden = false;
}
function closeDrawer() { overlay.hidden = true; currentId = null; }
$('#grid').addEventListener('click', (e) => {
  const card = e.target.closest('.p-card');
  if (card) openDrawer(Number(card.dataset.id));
});
$('#drawerClose').addEventListener('click', closeDrawer);
overlay.addEventListener('click', (e) => { if (e.target === overlay) closeDrawer(); });
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !overlay.hidden) closeDrawer(); });

// ── Image upload (v2) ───────────────────────────────────────────────
$('#uploadInput').addEventListener('change', async (e) => {
  const file = e.target.files[0];
  if (!file || currentId == null) return;
  const status = $('#uploadStatus');
  status.hidden = false; status.className = 'upload-status'; status.textContent = 'Uploading…';
  const form = new FormData();
  form.append('image', file);
  try {
    const res = await fetch(`/api/v2/products/${currentId}/upload_image/`, {
      method: 'POST', headers: { 'X-CSRFToken': getCookie('csrftoken') }, body: form,
    });
    const data = await res.json();
    if (!res.ok) throw data;
    status.className = 'upload-status ok';
    status.textContent = '200 · thumbnail auto-generated by post_save signal ✓';
    // Refresh the drawer JSON + preview and the grid card.
    $('#drawerJson').innerHTML = highlight(data);
    if (imgFor(data)) $('#drawerPreview').querySelector('img')?.setAttribute('src', imgFor(data) + '?t=' + Date.now());
    toast('Image uploaded · thumbnail generated', 'ok');
    loadProducts();
  } catch (err) {
    status.className = 'upload-status err';
    status.textContent = (err.error && err.error.message) || 'Upload failed';
  }
});

// ── Boot ────────────────────────────────────────────────────────────
(async function boot() {
  await loadCategories();
  setVersion('v1');
})();

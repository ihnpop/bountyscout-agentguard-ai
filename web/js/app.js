/**
 * BountyScout & AgentGuard AI — Frontend Application Controller
 * Pure modular ES6 (zero runtime CDN dependencies), SVG icon registry,
 * client-side filtering, skeleton loaders, dark/light theming, and MCP console.
 */

const state = {
  items: [],
  verdictFilter: 'ALL',
  searchQuery: '',
};

const SVG = {
  check: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>',
  alert: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
  shield: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
  arrowRight: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
  external: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>',
  copy: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
  spinner: '<svg class="icon spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12a9 9 0 1 1-6.219-8.56"/></svg>',
};

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function showToast(message) {
  const el = document.getElementById('toast');
  el.textContent = message;
  el.classList.add('show');
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.remove('show'), 2600);
}

async function copyText(text, label = 'Copied to clipboard') {
  try {
    await navigator.clipboard.writeText(text);
    showToast(label);
  } catch {
    showToast('Unable to copy automatically — select text manually');
  }
}

function renderSkeletons(count = 4) {
  return Array.from({ length: count })
    .map(
      () => `
      <div class="skeleton-card" aria-hidden="true">
        <div class="skeleton-line short"></div>
        <div class="skeleton-line med"></div>
        <div class="skeleton-line long"></div>
      </div>`
    )
    .join('');
}

function switchTab(tabId) {
  document.querySelectorAll('.tab-section').forEach((sec) => {
    sec.classList.toggle('active', sec.id === `tab-${tabId}`);
  });
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    const isActive = btn.dataset.tab === tabId;
    btn.classList.toggle('active', isActive);
    btn.setAttribute('aria-selected', String(isActive));
  });
}

function updateTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('agentguard-theme', theme);
  document.getElementById('theme-icon-sun').classList.toggle('hidden', theme === 'light');
  document.getElementById('theme-icon-moon').classList.toggle('hidden', theme === 'dark');
}

function renderDistributionChart(stats) {
  const total = Math.max(1, stats.total_scanned);
  const safePct = Math.round((stats.verified_safe / total) * 100);
  const trapPct = Math.round((stats.honeypots_blocked / total) * 100);
  const warnPct = Math.max(0, 100 - safePct - trapPct);

  document.getElementById('seg-safe').style.width = `${safePct}%`;
  document.getElementById('seg-warn').style.width = `${warnPct}%`;
  document.getElementById('seg-trap').style.width = `${trapPct}%`;
  document.getElementById('dist-bar').setAttribute(
    'aria-label',
    `Safe ${safePct}%, High Competition or Needs Verification ${warnPct}%, Honeypots Blocked ${trapPct}%`
  );
}

function renderFilteredIssues() {
  const container = document.getElementById('issues-container');
  const q = state.searchQuery.trim().toLowerCase();

  const visible = state.items.filter((item) => {
    if (state.verdictFilter !== 'ALL' && item.verdict !== state.verdictFilter) return false;
    if (!q) return true;
    const hay = `${item.title} ${item.repo} ${(item.risk_flags || []).join(' ')} ${(item.labels || []).join(' ')}`.toLowerCase();
    return hay.includes(q);
  });

  if (!visible.length) {
    container.innerHTML = `<div class="empty-state"><p>No GitHub issues match the selected filter criteria.</p></div>`;
    return;
  }

  container.innerHTML = visible
    .map((item) => {
      const isTrap = item.verdict === 'BOT_TRAP_HONEYPOT';
      const isSafe = item.verdict === 'VERIFIED_SAFE';
      const cardClass = isTrap ? 'trap' : isSafe ? 'safe' : 'warn';
      const badgeClass = isTrap ? 'badge-trap' : isSafe ? 'badge-safe' : 'badge-warn';
      const badgeIcon = isTrap ? SVG.alert : isSafe ? SVG.check : SVG.shield;

      const posHtml = (item.positive_signals || [])
        .map((s) => `<span class="signal-chip pos">${SVG.check} ${escapeHtml(s)}</span>`)
        .join('');
      const riskHtml = (item.risk_flags || [])
        .map((s) => `<span class="signal-chip risk">${SVG.alert} ${escapeHtml(s)}</span>`)
        .join('');

      return `
        <article class="issue-card ${cardClass}">
          <div style="flex:1; min-width:0;">
            <div class="issue-meta">
              <span class="badge ${badgeClass}">${badgeIcon} ${escapeHtml(item.verdict_label)} &middot; <span class="mono-text">${item.trust_score}/100</span></span>
              ${item.reward_usd > 0 ? `<span class="badge badge-reward mono-text">Est. $${item.reward_usd.toLocaleString()}</span>` : ''}
              <span class="repo-tag mono-text">${escapeHtml(item.repo)} #${item.number} &middot; ${item.comments_count} comments</span>
            </div>
            <a class="issue-title" href="${escapeHtml(item.html_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title)}</a>
            <div class="signals">${posHtml}${riskHtml}</div>
          </div>
          <button type="button" class="btn btn-secondary analyze-btn" data-url="${escapeHtml(item.html_url)}">
            <span>Analyze &amp; Solve</span>
            ${SVG.arrowRight}
          </button>
        </article>
      `;
    })
    .join('');

  container.querySelectorAll('.analyze-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.getElementById('audit-url-input').value = btn.dataset.url;
      switchTab('architect');
      runIssueAudit();
    });
  });
}

async function loadBounties(forceRefresh = false) {
  const lang = document.getElementById('lang-select').value;
  const scanBtn = document.getElementById('btn-scan');
  const container = document.getElementById('issues-container');

  scanBtn.disabled = true;
  document.getElementById('btn-scan-label').textContent = 'Scanning...';
  container.innerHTML = renderSkeletons(4);

  try {
    const res = await fetch(
      `/api/scan?language=${encodeURIComponent(lang)}&include_traps=true&refresh=${forceRefresh}`
    );
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || 'Failed to scan bounties');

    state.items = data.items || [];
    document.getElementById('stat-total').textContent = data.stats.total_scanned;
    document.getElementById('stat-safe').textContent = data.stats.verified_safe;
    document.getElementById('stat-traps').textContent = data.stats.honeypots_blocked;
    document.getElementById('stat-usd').textContent = `$${data.stats.total_potential_usd.toLocaleString()}`;

    if (data.rate_limit_remaining !== null && data.rate_limit_remaining !== undefined) {
      document.getElementById('rate-label').textContent = `GH Quota: ${data.rate_limit_remaining}`;
    }

    renderDistributionChart(data.stats);
    renderFilteredIssues();
    if (forceRefresh) showToast(`Scanned ${data.stats.total_scanned} live issues`);
  } catch (err) {
    container.innerHTML = `<div class="empty-state" style="color:var(--trap-text);">${escapeHtml(err.message)}</div>`;
  } finally {
    scanBtn.disabled = false;
    document.getElementById('btn-scan-label').textContent = 'Scan Live GitHub';
  }
}

async function runIssueAudit() {
  const url = document.getElementById('audit-url-input').value.trim();
  const btn = document.getElementById('btn-audit');
  const box = document.getElementById('audit-result');

  btn.disabled = true;
  document.getElementById('btn-audit-label').textContent = 'Auditing...';
  box.innerHTML = renderSkeletons(2);

  try {
    const res = await fetch(`/api/audit?url=${encodeURIComponent(url)}`);
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || 'Audit failed');

    const iss = data.issue;
    const bp = data.blueprint;
    const isTrap = iss.verdict === 'BOT_TRAP_HONEYPOT';

    box.innerHTML = `
      <div class="panel-card">
        <div class="panel-head">
          <div>
            <span class="badge ${isTrap ? 'badge-trap' : 'badge-safe'}">
              ${isTrap ? SVG.alert : SVG.check}
              ${escapeHtml(iss.verdict_label)} &middot; Trust ${iss.trust_score}/100
            </span>
            <h3 style="font-size:1.2rem; margin-top:8px;">${escapeHtml(iss.title)}</h3>
            <p class="mono-sub" style="margin-top:4px;">
              ${escapeHtml(data.repository.full_name)} &middot; ${data.repository.stars.toLocaleString()} stars &middot; ${escapeHtml(data.repository.language)} &middot; Competing Claims: ${data.competing_claims_count} &middot; Algora Escrow: ${data.algora_bot_verified ? 'Verified' : 'Not Detected'}
            </p>
          </div>
          <a href="${escapeHtml(iss.html_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm">
            <span>View Issue</span> ${SVG.external}
          </a>
        </div>

        <h4 style="margin:18px 0 6px; font-size:0.9rem; color:var(--primary);">1. Planner Agent Scope</h4>
        <p style="font-size:0.9rem; color:var(--text-secondary);">${escapeHtml(bp.agent_planner.summary)}</p>
        <p class="mono-sub" style="margin-top:6px;">Files: ${escapeHtml(bp.agent_planner.referenced_files.join(', '))}</p>

        <h4 style="margin:18px 0 8px; font-size:0.9rem; color:var(--primary);">2. Coder Agent Execution Steps</h4>
        <pre class="code-block">${escapeHtml(bp.agent_coder_steps.join('\n'))}</pre>

        <div class="panel-head" style="margin-top:18px;">
          <h4 style="font-size:0.9rem; color:var(--primary);">3. Ready-to-Submit Pull Request Template</h4>
          <button type="button" class="btn btn-secondary btn-sm" id="btn-copy-pr">
            ${SVG.copy} <span>Copy PR Template</span>
          </button>
        </div>
        <pre class="code-block" id="pr-template-code">${escapeHtml(bp.pr_template)}</pre>
      </div>
    `;

    document.getElementById('btn-copy-pr').addEventListener('click', () => {
      copyText(bp.pr_template, 'PR template copied to clipboard');
    });
  } catch (err) {
    box.innerHTML = `<div class="empty-state" style="color:var(--trap-text);">Audit Error: ${escapeHtml(err.message)}</div>`;
  } finally {
    btn.disabled = false;
    document.getElementById('btn-audit-label').textContent = 'Run Deep-Dive Audit';
  }
}

async function loadCompetitions() {
  const res = await fetch('/api/competitions');
  const data = await res.json();
  const tbody = document.getElementById('comp-tbody');
  tbody.innerHTML = (data.competitions || [])
    .map(
      (c) => `
      <tr>
        <td><strong>${escapeHtml(c.name)}</strong><br><span class="mono-sub">${escapeHtml(c.category)}</span></td>
        <td>${escapeHtml(c.platform)}</td>
        <td><span class="badge badge-reward mono-text">${escapeHtml(c.prize_pool)}</span></td>
        <td class="mono-text">${escapeHtml(c.deadline)}</td>
        <td><span class="badge badge-safe mono-text">${escapeHtml(c.fit_score)}</span></td>
        <td>
          <a href="${escapeHtml(c.url)}" target="_blank" rel="noopener noreferrer" class="link-accent">Open Portal</a>
          <div class="mono-sub" style="margin-top:3px;">${escapeHtml(c.action)}</div>
        </td>
      </tr>`
    )
    .join('');
}

async function callMcpRpc(method) {
  const out = document.getElementById('mcp-rpc-output');
  out.textContent = `Calling MCP JSON-RPC method "${method}"...`;
  try {
    const res = await fetch('/api/mcp-rpc', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ jsonrpc: '2.0', id: Date.now(), method, params: {} }),
    });
    const data = await res.json();
    out.textContent = JSON.stringify(data, null, 2);
  } catch (err) {
    out.textContent = `RPC Error: ${err.message}`;
  }
}

function init() {
  const savedTheme = localStorage.getItem('agentguard-theme') || 'dark';
  updateTheme(savedTheme);

  document.getElementById('theme-toggle').addEventListener('click', () => {
    const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    updateTheme(next);
  });

  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => switchTab(btn.dataset.tab));
  });

  document.getElementById('btn-scan').addEventListener('click', () => loadBounties(true));
  document.getElementById('lang-select').addEventListener('change', () => loadBounties(false));
  document.getElementById('search-input').addEventListener('input', (e) => {
    state.searchQuery = e.target.value;
    renderFilteredIssues();
  });

  document.querySelectorAll('.filter-pill').forEach((pill) => {
    pill.addEventListener('click', () => {
      document.querySelectorAll('.filter-pill').forEach((p) => p.classList.remove('active'));
      pill.classList.add('active');
      state.verdictFilter = pill.dataset.verdict;
      renderFilteredIssues();
    });
  });

  document.getElementById('audit-form').addEventListener('submit', (e) => {
    e.preventDefault();
    runIssueAudit();
  });

  document.getElementById('btn-copy-mcp').addEventListener('click', () => {
    copyText(document.getElementById('mcp-config-box').textContent, 'MCP config copied');
  });
  document.getElementById('btn-test-mcp-init').addEventListener('click', () => callMcpRpc('initialize'));
  document.getElementById('btn-test-mcp-list').addEventListener('click', () => callMcpRpc('tools/list'));

  loadBounties(false);
  loadCompetitions();
}

document.addEventListener('DOMContentLoaded', init);

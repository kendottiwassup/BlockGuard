/**
 * BlockGuard AI Suite — app.js
 *
 * Frontend controller for the BlockGuard IP Protection Framework.
 * Connects the purple landing-page UI to the Flask REST API backend.
 *
 * Modules: Toast · Navbar · Analytics · Ledger · Registry · Scanner · Chat
 */

'use strict';

/* ==========================================================================
   TOAST
   ========================================================================== */
const Toast = (() => {
    const el = document.getElementById('toast');
    let _timer = null;

    /**
     * Show a toast notification.
     * @param {string} msg
     * @param {'success'|'error'|'info'} [type='info']
     * @param {number} [ms=3000]
     */
    function show(msg, type = 'info', ms = 3000) {
        if (!el) return;
        clearTimeout(_timer);
        el.textContent = msg;
        el.className = `toast toast--${type} is-visible`;
        _timer = setTimeout(() => el.classList.remove('is-visible'), ms);
    }

    return { show };
})();


/* ==========================================================================
   NAVBAR — add 'scrolled' class for solid background on scroll
   ========================================================================== */
const Navbar = (() => {
    function init() {
        const nav = document.getElementById('navbar');
        if (!nav) return;
        const toggle = () => nav.classList.toggle('scrolled', window.scrollY > 20);
        window.addEventListener('scroll', toggle, { passive: true });
        toggle();
    }
    return { init };
})();


/* ==========================================================================
   ANALYTICS — Chart.js doughnut + Center Text Overlay
   ========================================================================== */
const Analytics = (() => {
    /** @type {Chart|null} */
    let _chart = null;

    /**
     * Render or update the doughnut chart and center text.
     * @param {number} prot - Protected count
     * @param {number} infr - Infringed count
     */
    function render(prot, infr) {
        const canvas = /** @type {HTMLCanvasElement} */ (document.getElementById('analytics-chart'));
        if (!canvas) return;

        // --- 1. Calculate Metrics ---
        const totalCount = prot + infr;
        const protectionRate = totalCount > 0 ? Math.round((prot / totalCount) * 100) : 0;

        // --- 2. Update Center Text & Legend Counts ---
        const protCountEl = document.getElementById('protected-count');
        const infrCountEl = document.getElementById('infringed-count');
        const chartTotalEl = document.getElementById('chart-total');
        const chartLabelEl = document.getElementById('chart-label');

        if (protCountEl) protCountEl.textContent = prot;
        if (infrCountEl) infrCountEl.textContent = infr;
        if (chartTotalEl) chartTotalEl.textContent = protectionRate + '%';
        if (chartLabelEl) chartLabelEl.textContent = 'Protection Rate';

        // --- 3. Render Chart ---
        if (_chart) _chart.destroy();

        _chart = new Chart(canvas.getContext('2d'), {
            type: 'doughnut',
            data: {
                labels: ['Protected', 'Infringed'],
                datasets: [{
                    data: [prot || 0.0001, infr],  // avoid fully-empty chart
                    backgroundColor: ['#22c55e', '#ef4444'],
                    borderColor: '#13112b',
                    borderWidth: 4,
                    hoverOffset: 8,
                }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                cutout: '75%', // Increased from 65% to make room for center text
                plugins: {
                    legend: { display: false }, // Handled by custom HTML legend
                    tooltip: {
                        backgroundColor: '#1a1833',
                        borderColor: 'rgba(255,255,255,0.1)',
                        borderWidth: 1,
                        titleColor: '#fff',
                        bodyColor: 'rgba(255,255,255,0.6)',
                        padding: 10,
                        callbacks: {
                            label: (ctx) => ` ${ctx.label}: ${ctx.raw < 1 ? 0 : ctx.raw}`,
                        },
                    },
                },
                animation: { duration: 700, animateScale: true },
            },
        });
    }

    return { render };
})();


/* ==========================================================================
   LEDGER — fetch all assets and render table + chart
   ========================================================================== */
const Ledger = (() => {
    const tbody = document.getElementById('ledger-tbody');

    /**
     * Sanitise a string for safe innerHTML insertion.
     * @param {string} str
     * @returns {string}
     */
    function esc(str) {
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    /** Truncate long strings with ellipsis. */
    function trunc(str, n) {
        return str.length > n ? str.slice(0, n - 1) + '…' : str;
    }

    /**
     * Build an HTML table row for one ledger asset.
     * @param {Object} a - Asset object from /api/ledger
     * @returns {string}
     */
    function _row(a) {
        const fp = a.perceptual_hash || a.content_hash || 'N/A';
        const fpDisplay = fp !== 'N/A' ? fp.substring(0, 14) + '…' : 'N/A';
        const isProt = a.status === 'Protected';
        return `
        <tr>
            <td title="${esc(a.filename)}">${esc(trunc(a.filename, 26))}</td>
            <td class="hash-cell" title="${esc(fp)}">${fpDisplay}</td>
            <td>
                <span class="badge ${isProt ? 'badge--protected' : 'badge--infringed'}">
                    ${isProt ? 'Protected' : 'Infringed'}
                </span>
            </td>
        </tr>`;
    }

    /** Fetch ledger data from API and update the table and analytics chart. */
    async function refresh() {
        try {
            const res  = await fetch('/api/ledger');
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();

            if (tbody) {
                tbody.innerHTML = data.assets.length === 0
                    ? '<tr class="table-empty"><td colspan="3">No assets registered yet.</td></tr>'
                    : data.assets.map(_row).join('');
            }

            Analytics.render(data.analytics.protected, data.analytics.infringed);
        } catch (err) {
            console.error('[Ledger] refresh failed:', err);
            if (tbody) {
                tbody.innerHTML = '<tr class="table-empty"><td colspan="3">Error loading ledger.</td></tr>';
            }
        }
    }

    return { refresh };
})();


/* ==========================================================================
   REGISTRY — Creator Registry card
   ========================================================================== */
const Registry = (() => {
    const btn      = document.getElementById('register-btn');
    const owner    = document.getElementById('owner-input');
    const fileInp  = document.getElementById('file-input');
    const dropZone = document.getElementById('drop-zone');
    const dropText = document.getElementById('file-drop-text');

    /** Update label when a file is chosen. */
    function _onFileChange() {
        const f = fileInp?.files?.[0];
        if (f && dropText) dropText.textContent = `✓ ${f.name}`;
    }

    /** POST the file + owner to /api/register. */
    async function _onRegister() {
        const f = fileInp?.files?.[0];
        if (!f) { Toast.show('Please select a file to register.', 'error'); return; }

        btn.classList.add('btn-loading');
        btn.disabled = true;

        const fd = new FormData();
        fd.append('file', f);
        fd.append('owner', (owner?.value || '').trim() || 'Anonymous');

        try {
            const res  = await fetch('/api/register', { method: 'POST', body: fd });
            const data = await res.json();

            if (!res.ok || data.error) {
                Toast.show(data.error || 'Registration failed.', 'error', 5000);
            } else {
                Toast.show('Asset minted to blockchain! ✓', 'success');
                if (owner) owner.value = '';
                fileInp.value = '';
                if (dropText) dropText.textContent = 'Drop file here or click to browse';
                await Ledger.refresh();
            }
        } catch {
            Toast.show('Network error. Is the server running?', 'error');
        } finally {
            btn.classList.remove('btn-loading');
            btn.disabled = false;
        }
    }

    function init() {
        btn?.addEventListener('click', _onRegister);
        fileInp?.addEventListener('change', _onFileChange);

        // Drag-and-drop
        ['dragover', 'dragleave', 'drop'].forEach(evt => {
            dropZone?.addEventListener(evt, e => {
                e.preventDefault();
                if (evt === 'dragover') dropZone.classList.add('file-zone--active');
                if (evt === 'dragleave') dropZone.classList.remove('file-zone--active');
                if (evt === 'drop') {
                    dropZone.classList.remove('file-zone--active');
                    const file = e.dataTransfer?.files?.[0];
                    if (file && fileInp) {
                        const dt = new DataTransfer();
                        dt.items.add(file);
                        fileInp.files = dt.files;
                        _onFileChange();
                    }
                }
            });
        });
    }

    return { init };
})();


/* ==========================================================================
   SCANNER — AI Monitoring Agent card
   ========================================================================== */
const Scanner = (() => {
    const btn         = document.getElementById('scan-btn');
    const urlInp      = document.getElementById('scan-url-input');
    const suspectInp  = document.getElementById('suspect-input');
    const suspectText = document.getElementById('suspect-drop-text');
    const suspectZone = document.getElementById('suspect-zone');
    const consoleEl   = document.getElementById('console-log');

    /** Write text to the console log element. */
    function _log(text, state = 'default') {
        if (!consoleEl) return;
        consoleEl.className = 'console-log';
        if (state === 'success') consoleEl.classList.add('console-log--success');
        if (state === 'error')   consoleEl.classList.add('console-log--error');
        consoleEl.textContent = text;
        consoleEl.scrollTop = consoleEl.scrollHeight;
    }

    function _onSuspectChange() {
        const f = suspectInp?.files?.[0];
        if (f && suspectText) suspectText.textContent = `✓ ${f.name}`;
    }

    async function _onScan() {
        const url  = (urlInp?.value || '').trim();
        const file = suspectInp?.files?.[0];

        if (!url && !file) {
            Toast.show('Please enter a URL or upload a file to scan.', 'error');
            return;
        }

        btn.classList.add('btn-loading');
        btn.disabled = true;
        _log(url
            ? `Initiating web crawler...\nDownloading from: ${url}\nRunning AI analysis…`
            : `Uploading '${file.name}'...\nRunning AI analysis…`
        );

        const fd = new FormData();
        if (url) fd.append('scan_url', url);
        else     fd.append('suspected_file', file);

        try {
            const res  = await fetch('/api/ai_scan', { method: 'POST', body: fd });
            const data = await res.json();
            const msg  = data.message || 'No response received.';
            const hasInfr = /infringement|INFRINGEMENT|⚠/.test(msg);

            _log(msg, hasInfr ? 'error' : 'success');
            Toast.show(
                hasInfr ? '⚠ Infringement detected!' : 'Scan complete. No matches found.',
                hasInfr ? 'error' : 'success',
                hasInfr ? 5000 : 3000
            );

            await Ledger.refresh();
        } catch {
            _log('Network error. Is the server running?', 'error');
            Toast.show('Network error during scan.', 'error');
        } finally {
            btn.classList.remove('btn-loading');
            btn.disabled = false;
        }
    }

    function init() {
        btn?.addEventListener('click', _onScan);
        suspectInp?.addEventListener('change', _onSuspectChange);

        ['dragover', 'dragleave', 'drop'].forEach(evt => {
            suspectZone?.addEventListener(evt, e => {
                e.preventDefault();
                if (evt === 'dragover') suspectZone.classList.add('file-zone--active');
                if (evt === 'dragleave') suspectZone.classList.remove('file-zone--active');
                if (evt === 'drop') {
                    suspectZone.classList.remove('file-zone--active');
                    const file = e.dataTransfer?.files?.[0];
                    if (file && suspectInp) {
                        const dt = new DataTransfer();
                        dt.items.add(file);
                        suspectInp.files = dt.files;
                        _onSuspectChange();
                    }
                }
            });
        });
    }

    return { init };
})();


/* ==========================================================================
   CHAT — RAG chatbot panel
   ========================================================================== */
const Chat = (() => {
    const fab      = document.getElementById('chat-fab');
    const panel    = document.getElementById('chat-panel');
    const closeBtn = document.getElementById('chat-close-btn');
    const input    = document.getElementById('chat-input');
    const sendBtn  = document.getElementById('chat-send-btn');
    const messages = document.getElementById('chat-messages');
    let _open = false;
    let _busy = false;

    function open() {
        _open = true;
        panel?.classList.add('is-open');
        fab?.setAttribute('aria-expanded', 'true');
        panel?.setAttribute('aria-hidden', 'false');
        setTimeout(() => input?.focus(), 250);
    }

    function close() {
        _open = false;
        panel?.classList.remove('is-open');
        fab?.setAttribute('aria-expanded', 'false');
        panel?.setAttribute('aria-hidden', 'true');
    }

    /**
     * Append a chat bubble.
     * @param {string} text
     * @param {'bot'|'user'} role
     * @param {string} [source]
     */
    function _append(text, role, source = '') {
        if (!messages) return;
        const div = document.createElement('div');
        div.className = `bubble bubble--${role}`;

        if (role === 'bot') {
            // Safe text rendering
            const p = document.createElement('p');
            p.textContent = text;
            div.appendChild(p);
            if (source) {
                const s = document.createElement('div');
                s.className = 'bubble-source';
                s.textContent = `Source: ${source}`;
                div.appendChild(s);
            }
        } else {
            div.textContent = text;
        }

        messages.appendChild(div);
        messages.scrollTop = messages.scrollHeight;
    }

    /** Show a typing indicator. Returns a cleanup function. */
    function _typing() {
        if (!messages) return () => {};
        const el = document.createElement('div');
        el.className = 'chat-typing';
        el.textContent = 'BlockGuard AI is thinking…';
        messages.appendChild(el);
        messages.scrollTop = messages.scrollHeight;
        return () => el.remove();
    }

    async function _send() {
        if (_busy) return;
        const msg = (input?.value || '').trim();
        if (!msg) return;

        _busy = true;
        input.value = '';
        sendBtn.disabled = true;
        _append(msg, 'user');
        const removeTyping = _typing();

        try {
            const res  = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: msg }),
            });
            const data = await res.json();
            removeTyping();
            _append(data.answer || 'No response.', 'bot', data.source);
        } catch {
            removeTyping();
            _append('Network error. Please check your connection.', 'bot', 'Error');
        } finally {
            _busy = false;
            sendBtn.disabled = false;
            input?.focus();
        }
    }

    function init() {
        fab?.addEventListener('click', () => _open ? close() : open());
        closeBtn?.addEventListener('click', close);
        sendBtn?.addEventListener('click', _send);
        input?.addEventListener('keydown', e => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); _send(); }
        });
        document.addEventListener('keydown', e => {
            if (e.key === 'Escape' && _open) close();
        });
    }

    return { init };
})();


/* ==========================================================================
   BOOT
   ========================================================================== */
document.addEventListener('DOMContentLoaded', () => {
    Navbar.init();
    Registry.init();
    Scanner.init();
    Chat.init();
    Ledger.refresh();
});

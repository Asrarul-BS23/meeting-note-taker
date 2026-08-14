const API = '/api/v1';

async function apiFetch(path, options = {}) {
    const res = await fetch(`${API}${path}`, {
        headers: { 'Content-Type': 'application/json', ...options.headers },
        ...options,
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        const e = new Error(err.detail || res.statusText);
        e.status = res.status;
        throw e;
    }
    if (res.status === 204) return null;
    return res.json();
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    const colors = { info: 'bg-brand-500', error: 'bg-danger-500', success: 'bg-success-500' };
    toast.className = `${colors[type] || colors.info} text-white text-sm px-4 py-2 rounded-lg shadow-lg animate-toast-in transition-opacity duration-300`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 3500);
}

const SPINNER_SVG = `<svg class="animate-spin h-4 w-4 shrink-0" viewBox="0 0 24 24" fill="none">
  <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
  <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
</svg>`;

// Puts a button into a disabled, spinner + label "busy" state; call clearButtonBusy to restore it.
function setButtonBusy(btn, busyLabel) {
    if (btn.dataset.busy === '1') return;
    btn.dataset.busy = '1';
    btn.dataset.originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = `${SPINNER_SVG}<span>${busyLabel}</span>`;
    btn.classList.add('flex', 'items-center', 'justify-center', 'gap-2');
}

function clearButtonBusy(btn) {
    if (btn.dataset.busy !== '1') return;
    btn.disabled = false;
    btn.innerHTML = btn.dataset.originalHtml;
    delete btn.dataset.busy;
    delete btn.dataset.originalHtml;
}

function formatTime(isoString) {
    if (!isoString) return '—';
    return new Date(isoString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatDuration(startIso, endIso) {
    if (!startIso || !endIso) return '—';
    const ms = new Date(endIso) - new Date(startIso);
    const m = Math.floor(ms / 60000);
    const s = Math.floor((ms % 60000) / 1000);
    return `${m}m ${s}s`;
}

function msToTimestamp(ms) {
    const totalSec = Math.floor(ms / 1000);
    const h = Math.floor(totalSec / 3600);
    const m = Math.floor((totalSec % 3600) / 60);
    const s = totalSec % 60;
    if (h > 0) return `${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
    return `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
}

// Theme toggle — pairs with the inline anti-FOUC script in each page's <head>,
// which already applied the .dark class before first paint based on
// localStorage / prefers-color-scheme. This just wires up the button click
// and keeps the sun/moon icon in sync.
function initThemeToggle() {
    const btn = document.getElementById('theme-toggle');
    if (!btn) return;
    const sun = document.getElementById('theme-icon-sun');
    const moon = document.getElementById('theme-icon-moon');

    function sync() {
        const isDark = document.documentElement.classList.contains('dark');
        sun.classList.toggle('hidden', !isDark);   // show sun (→ switch to light) while dark
        moon.classList.toggle('hidden', isDark);   // show moon (→ switch to dark) while light
    }

    btn.onclick = () => {
        const isDark = document.documentElement.classList.toggle('dark');
        localStorage.setItem('theme', isDark ? 'dark' : 'light');
        sync();
    };

    sync();
}
initThemeToggle();

const SPEAKER_COLORS = [
    'bg-blue-500', 'bg-orange-500', 'bg-green-500', 'bg-purple-500',
    'bg-rose-500', 'bg-teal-500', 'bg-yellow-500', 'bg-indigo-500',
];

const _speakerColorMap = {};
function speakerColor(label) {
    if (!_speakerColorMap[label]) {
        const idx = Object.keys(_speakerColorMap).length % SPEAKER_COLORS.length;
        _speakerColorMap[label] = SPEAKER_COLORS[idx];
    }
    return _speakerColorMap[label];
}

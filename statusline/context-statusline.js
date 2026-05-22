// Claude Code Statusline — enriched with colors, two-line layout
const fs = require('fs');
const path = require('path');
const tsFile = path.join(__dirname, 'statusline-last-ts');

let data = '';
process.stdin.on('data', chunk => data += chunk);
process.stdin.on('end', () => {
  try {
    const j = JSON.parse(data);
    const R = '\x1b[0m';
    const BOLD = '\x1b[1m';
    const DIM = '\x1b[2m';
    const RED = '\x1b[31m';
    const GRN = '\x1b[32m';
    const YEL = '\x1b[33m';
    const BLU = '\x1b[34m';
    const MAG = '\x1b[35m';
    const CYN = '\x1b[36m';

    const cw = j.context_window || {};
    const cost = j.cost || {};
    const cur = cw.current_usage || {};
    const model = (j.model && (j.model.display_name || j.model.id)) || '?';
    const windowSize = cw.context_window_size || 0;

    // Current turn tokens
    const curInput = cur.input_tokens || 0;
    const curOutput = cur.output_tokens || 0;
    const cacheRead = cur.cache_read_input_tokens || 0;
    const cacheCreate = cur.cache_creation_input_tokens || 0;
    const fullInput = curInput + cacheRead + cacheCreate;
    const curPct = windowSize > 0 ? Math.round(((curInput + curOutput) / windowSize) * 1000) / 10 : 0;
    const cachedPct = fullInput > 0 ? Math.round((cacheRead / fullInput) * 100) : 0;

    // Context window usage
    const ctxPct = cw.used_percentage != null ? Math.round(cw.used_percentage * 10) / 10 : 0;

    // CWD — show last directory name
    const cwd = j.cwd || j.workspace?.current_dir || '';
    const cwdShort = cwd.split(/[/\\]/).filter(Boolean).pop() || cwd;

    // Version
    const version = j.version || '?';

    // Session duration
    const durationMin = Math.round((cost.total_duration_ms || 0) / 60000);

    // Turn duration — track via timestamp file
    const now = Date.now();
    let turnDurStr = '';
    try {
      const lastTs = parseInt(fs.readFileSync(tsFile, 'utf8'), 10);
      if (!isNaN(lastTs) && lastTs < now) {
        const deltaSec = Math.round((now - lastTs) / 1000);
        if (deltaSec < 60) turnDurStr = deltaSec + 's';
        else turnDurStr = Math.floor(deltaSec / 60) + 'm' + (deltaSec % 60) + 's';
      }
    } catch {}
    try { fs.writeFileSync(tsFile, String(now)); } catch {}

    // --- Helpers ---
    function fmtK(n) {
      if (typeof n !== 'number' || n === 0) return '0';
      if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
      return String(n);
    }

    function fmtCtxBar(pctVal) {
      if (typeof pctVal !== 'number' || pctVal === 0) return DIM + '░'.repeat(16) + R;
      const filled = Math.min(16, Math.max(0, Math.round(pctVal / 6.25)));
      const empty = 16 - filled;
      let color;
      if (pctVal < 50) color = GRN;
      else if (pctVal < 80) color = YEL;
      else color = RED + BOLD;
      return color + '█'.repeat(filled) + DIM + '░'.repeat(empty) + R;
    }

    function colorPct(pctVal) {
      if (typeof pctVal !== 'number') return '?%';
      const s = Math.round(pctVal * 10) / 10;
      if (pctVal < 50) return GRN + s + '%' + R;
      if (pctVal < 80) return YEL + s + '%' + R;
      return RED + BOLD + s + '%' + R;
    }

    const sep = ' ' + DIM + '|' + R + ' ';

    // --- Line 1: Model | CWD | Context bar | Flags | Version ---
    const line1 = [];

    line1.push(BOLD + MAG + model + R);
    line1.push(BLU + cwdShort + R);
    line1.push(fmtCtxBar(ctxPct) + ' ' + colorPct(ctxPct));

    // Flags
    const flagParts = [];
    if (j.fast_mode) flagParts.push(YEL + 'FAST' + R);
    if (j.thinking && j.thinking.enabled) flagParts.push(CYN + 'THINK' + R);
    const effort = j.effort && j.effort.level ? j.effort.level.charAt(0).toUpperCase() : '';
    if (effort) flagParts.push(BLU + effort + R);
    if (flagParts.length > 0) line1.push(flagParts.join(''));

    line1.push(DIM + 'v' + version + R);

    // --- Line 2: FullIn | Out | Turn duration | Session duration ---
    const line2 = [];

    const curColor = curPct > 20 ? YEL : CYN;
    const cachedStr = cachedPct > 0 ? CYN + 'Cached:' + cachedPct + '%' + R : '';
    line2.push(curColor + 'FullIn:' + fmtK(fullInput) + R + (cachedStr ? ' ' + cachedStr : '') + ' ' + curColor + 'Out:' + fmtK(curOutput) + '(' + curPct + '%)' + R);

    if (turnDurStr) line2.push(YEL + turnDurStr + R);
    if (durationMin > 0) line2.push(DIM + durationMin + 'min' + R);

    console.log(line1.join(sep) + '\n' + line2.join(sep));
  } catch {
    console.log('Ctx ???????????????????? ?% | ?');
  }
});

<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <meta name="theme-color" content="#030407" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <title>LATICCE · Cabina Neuronal</title>
  <link rel="manifest" href="./manifest.json" />
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    :root { --agent-color: #f59e0b; }
    body {
      background-color: #030407;
      color: #e2e8f0;
      font-family: 'JetBrains Mono', monospace;
      overflow-x: hidden;
      -webkit-tap-highlight-color: transparent;
    }
    .font-hud { font-family: 'Orbitron', sans-serif; }
    @keyframes spinSlow { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    @keyframes spinRev { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
    @keyframes pulseCore { 0%, 100% { transform: scale(1); opacity: 0.92; } 50% { transform: scale(1.04); opacity: 0.55; } }
    @keyframes tickerScroll { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }
    @keyframes blinkCursor { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
    @keyframes bootAutoFade {
      0%, 75% { opacity: 1; visibility: visible; }
      100% { opacity: 0; visibility: hidden; display: none; }
    }
    #boot-screen {
      animation: bootAutoFade 2s ease-out forwards;
      pointer-events: none !important;
    }
    #boot-enter-btn { pointer-events: auto; }
    .spin-slow { animation: spinSlow 24s linear infinite; }
    .spin-rev { animation: spinRev 18s linear infinite; }
    .pulse-core { animation: pulseCore 2.8s ease-in-out infinite; }
    .ticker-track { display: flex; width: max-content; animation: tickerScroll 42s linear infinite; }
    .typing-cursor { display: inline-block; width: 7px; height: 13px; background: var(--agent-color); margin-left: 3px; vertical-align: middle; animation: blinkCursor 0.8s infinite; }
    .hud-panel {
      background: linear-gradient(155deg, rgba(10, 14, 22, 0.94), rgba(5, 8, 13, 0.97));
      backdrop-filter: blur(12px);
      border: 1px solid #182234;
    }
    .hud-brackets { position: relative; }
    .hud-brackets::before, .hud-brackets::after {
      content: ""; position: absolute; width: 14px; height: 14px; border-color: var(--agent-color); pointer-events: none;
    }
    .hud-brackets::before { top: 0; left: 0; border-top: 2px solid; border-left: 2px solid; }
    .hud-brackets::after { bottom: 0; right: 0; border-bottom: 2px solid; border-right: 2px solid; }
    .no-scrollbar::-webkit-scrollbar { display: none; }
    .no-scrollbar { -ms-overflow-style: none; scrollbar-width: none; }
    button { touch-action: manipulation; cursor: pointer; }
  </style>
</head>
<body class="min-h-screen flex flex-col justify-between selection:bg-amber-500 selection:text-black">

  <!-- PANTALLA DE ARRANQUE -->
  <div id="boot-screen" class="fixed inset-0 z-40 bg-[#030407] flex flex-col items-center justify-between py-8 px-4 text-center">
    <div class="relative z-10 text-[10px] font-mono tracking-[0.35em] text-red-200/80">RED NEURONAL EN LÍNEA</div>
    <div class="relative z-10 w-[290px] h-[290px] flex items-center justify-center my-auto">
      <svg viewBox="0 0 360 360" class="w-full h-full overflow-visible">
        <defs>
          <radialGradient id="latticeVortex" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#030407" stop-opacity="1"/>
            <stop offset="16%" stop-color="#fbbf24" stop-opacity="0.88"/>
            <stop offset="38%" stop-color="#f97316" stop-opacity="0.48"/>
            <stop offset="70%" stop-color="#dc2626" stop-opacity="0.2"/>
            <stop offset="100%" stop-color="#030407" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <circle cx="180" cy="180" r="150" fill="url(#latticeVortex)"/>
        <g class="spin-slow" style="transform-origin: 180px 180px;" opacity="0.7">
          <polygon points="180,36 304,108 304,252 180,324 56,252 56,108" fill="none" stroke="#ef4444" stroke-width="1.1"/>
          <polygon points="180,68 277,124 277,236 180,292 83,236 83,124" fill="none" stroke="#f97316" stroke-width="1" stroke-dasharray="6 4"/>
          <circle cx="180" cy="180" r="56" fill="none" stroke="#fbbf24" stroke-width="3" stroke-dasharray="14 8 4 8"/>
        </g>
        <circle cx="180" cy="180" r="22" fill="#030407" stroke="#fbbf24" stroke-width="2"/>
      </svg>
    </div>
    <div class="relative z-10 space-y-2 max-w-md w-full">
      <h1 class="font-hud text-3xl sm:text-4xl font-black tracking-[0.38em] text-transparent bg-clip-text bg-gradient-to-r from-red-400 via-amber-300 to-red-400">LATICCE</h1>
      <div class="text-[11px] font-mono tracking-[0.26em] text-red-200/80">LO QUE USTED NO SABE</div>
      <div class="pt-2">
        <button id="boot-enter-btn" type="button" data-action="enter-boot" class="px-6 py-2.5 rounded-lg border border-red-500 bg-red-500/20 text-red-200 font-bold text-xs tracking-[0.2em]">
          ENTRAR A LA CABINA ▸
        </button>
      </div>
    </div>
  </div>

  <!-- TICKER SUPERIOR EN VIVO -->
  <div class="w-full bg-[#050811] border-b border-slate-800/90 overflow-hidden py-1.5 text-[11px] font-mono">
    <div id="live-ticker" class="ticker-track gap-6 px-4 text-slate-300">
      <span>● SINCRONIZANDO TELEMETRÍA EN VIVO...</span>
    </div>
  </div>

  <!-- CABECERA SUPERIOR -->
  <header class="relative z-20 max-w-6xl w-full mx-auto px-3 sm:px-5 pt-3 pb-2 flex flex-wrap items-center justify-between gap-2">
    <div class="flex items-center gap-2.5">
      <div class="w-8 h-8 rounded-lg bg-red-500/15 border border-red-500/60 flex items-center justify-center font-hud font-black text-amber-300 text-sm">L</div>
      <div>
        <div class="flex items-center gap-2">
          <span class="font-hud font-black text-sm tracking-[0.2em] text-white">LATICCE</span>
          <span id="killzone-badge" class="text-[9px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-bold">KILLZONE</span>
        </div>
        <div class="text-[10px] text-slate-400 flex flex-wrap items-center gap-2">
          <span id="sync-label">Sincronizando data.json...</span>
          <span id="live-feed-badge" class="text-emerald-400">● LIVE</span>
        </div>
      </div>
    </div>

    <div class="flex items-center gap-1.5 text-[11px]">
      <button type="button" id="ai-toggle-btn" data-action="config-gemini" class="px-2.5 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/50 text-emerald-300 font-bold">🧠 IA ON</button>
      <button type="button" id="bell-btn" data-action="cycle-timbre" class="px-2.5 py-1.5 rounded-lg bg-[#090d16] border border-slate-700 text-slate-200 font-bold">🎙️ TIMBRE</button>
      <button type="button" id="voice-btn" data-action="toggle-voice" class="px-2.5 py-1.5 rounded-lg bg-[#090d16] border border-slate-700 text-slate-300 font-bold">VOZ OFF</button>
      <button type="button" id="mode-toggle-btn" data-action="toggle-panel" class="px-3 py-1.5 rounded-lg bg-red-500/20 border border-red-400/70 text-red-200 font-bold">VER PANEL ▸</button>
    </div>
  </header>

  <!-- CONTENEDOR PRINCIPAL -->
  <main class="relative z-10 max-w-6xl w-full mx-auto px-3 sm:px-5 pb-24 flex-1 flex flex-col justify-center">

    <!-- VISTA 1: CABINA NEURONAL -->
    <div id="cockpit-view" class="space-y-4">
      <div class="hud-panel hud-brackets rounded-2xl p-4 sm:p-6 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
          <div>
            <div class="text-[10px] tracking-[0.25em] text-slate-400">AGENTE ACTIVO EN CABINA</div>
            <h2 id="agent-title" class="font-hud text-lg sm:text-xl font-black tracking-wider" style="color: var(--agent-color);">JARVIS · DIRECTOR DE OPERACIONES</h2>
          </div>
          <div class="flex items-center gap-2">
            <button type="button" data-action="open-module" class="px-3 py-1.5 rounded-lg text-xs font-bold border" style="border-color: var(--agent-color); color: var(--agent-color); background: rgba(255,255,255,0.04);">ABRIR MÓDULO ▸</button>
          </div>
        </div>

        <!-- NÚCLEO PIRAMIDAL GIRATORIO -->
        <div class="relative w-full h-[210px] sm:h-[235px] flex items-center justify-center overflow-hidden rounded-xl bg-[#03050a] border border-slate-800/70 pointer-events-none">
          <svg viewBox="0 0 360 240" class="w-full h-full max-w-[380px]">
            <defs>
              <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.45"/>
                <stop offset="55%" stop-color="#ef4444" stop-opacity="0.14"/>
                <stop offset="100%" stop-color="#03050a" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <circle cx="180" cy="120" r="105" fill="url(#coreGlow)" class="pulse-core"/>
            <g class="spin-slow" style="transform-origin: 180px 120px;">
              <circle cx="180" cy="120" r="88" fill="none" stroke="#1e293b" stroke-width="1" stroke-dasharray="4 6"/>
              <polygon points="180,34 254,162 106,162" fill="none" stroke="#f59e0b" stroke-width="1.3" opacity="0.75"/>
            </g>
            <g class="spin-rev" style="transform-origin: 180px 120px;">
              <polygon points="180,206 254,78 106,78" fill="none" stroke="#ef4444" stroke-width="1.1" stroke-dasharray="5 4" opacity="0.65"/>
              <circle cx="180" cy="120" r="46" fill="none" stroke="#38bdf8" stroke-width="1.6" stroke-dasharray="10 6" opacity="0.75"/>
            </g>
            <circle cx="180" cy="120" r="18" fill="#050811" stroke="#fbbf24" stroke-width="2"/>
            <circle cx="180" cy="120" r="6" fill="#fbbf24" class="pulse-core"/>
          </svg>
          <div class="absolute bottom-2.5 left-3 right-3 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
            <span id="core-focus-mini">FOCO #1: ANALIZANDO...</span>
            <span id="core-streaks-mini" class="text-amber-300 font-bold">RACHAS: 0W / 0L</span>
            <span id="core-macro-mini">DXY -- · US10Y --</span>
          </div>
        </div>

        <!-- CAJA DE DIÁLOGO CON RESPUESTAS COMPLETAS Y POR AGENTE -->
        <div class="space-y-2.5 bg-[#04060c]/85 p-3 rounded-xl border border-slate-800/80">
          <div id="agent-dialogue-box" class="min-h-[96px] max-h-[260px] overflow-y-auto pr-1 text-xs sm:text-sm font-mono text-slate-200 leading-relaxed whitespace-pre-line">
            A sus órdenes, señor. Sincronizando red neuronal Laticce.<span class="typing-cursor"></span>
          </div>
          <div id="quick-replies" class="flex flex-wrap gap-2"></div>
          <form id="cockpit-form" class="flex items-center gap-2 pt-1">
            <button type="button" data-action="stop-voice" title="Detener voz" class="w-10 h-10 rounded-lg border border-slate-700 bg-[#090d16] hover:border-red-400 flex items-center justify-center text-slate-300 shrink-0">■</button>
            <button type="button" data-action="start-mic" id="mic-btn" class="px-3 h-10 rounded-lg border border-slate-700 bg-[#090d16] hover:border-amber-400 text-xs font-mono font-bold text-slate-200 shrink-0">MIC</button>
            <input id="cockpit-input" type="text" placeholder="Pregunte por cualquier par, Swing, macro, riesgo, lecciones o rachas..." class="flex-1 h-10 rounded-lg border border-slate-700 bg-[#090d16] px-3 text-xs font-mono text-white focus:outline-none focus:border-amber-400" />
            <button type="submit" class="px-4 h-10 rounded-lg border font-mono font-bold text-xs shrink-0" style="border-color: var(--agent-color); color: var(--agent-color); background: rgba(255,255,255,0.04);">ENVIAR</button>
          </form>
        </div>
      </div>
    </div>

    <!-- VISTA 2: PANEL COMPLETO DE TRADING -->
    <div id="panel-view" class="hidden space-y-4">
      <div class="flex flex-wrap items-center gap-1.5 text-xs font-mono">
        <button type="button" data-tab="jarvis" class="ptab px-3 py-2 rounded-lg bg-amber-500 text-black font-bold">⚡ JARVIS (22)</button>
        <button type="button" data-tab="daytrading" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-cyan-300 font-bold">⚡ DAY TRADING</button>
        <button type="button" data-tab="streaks" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-orange-300 font-bold">🔥 RACHAS</button>
        <button type="button" data-tab="ultron" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">🎯 GRÁFICO ULTRÓN</button>
        <button type="button" data-tab="friday" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">🟣 CURSO F.R.I.D.A.Y.</button>
        <button type="button" data-tab="vision" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-sky-300 font-bold">👁️ VISIÓN</button>
        <button type="button" data-tab="karen" class="ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">🕸️ DIARIO KAREN</button>
        <button type="button" data-action="toggle-panel" class="px-3 py-2 rounded-lg bg-slate-800/80 text-slate-200">◂ CABINA</button>
      </div>

      <!-- SUBPANEL JARVIS -->
      <section id="ptab-jarvis" class="space-y-3">
        <div id="pj-focus-card" class="hidden rounded-xl p-4 bg-gradient-to-r from-amber-500/15 via-emerald-500/10 to-[#060912] border border-amber-400/70 space-y-2.5"></div>

        <div class="flex flex-wrap gap-1.5 text-xs font-mono">
          <button type="button" data-pf="ALL" class="pf-btn px-2.5 py-1 rounded bg-amber-500 text-black font-bold">TODOS (22)</button>
          <button type="button" data-pf="ALIGNED" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-emerald-400 font-bold">✔ VAN JUNTOS</button>
          <button type="button" data-pf="VALID_OB" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-cyan-300 font-bold">💎 ZONA VÁLIDA</button>
          <button type="button" data-pf="SWING" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-indigo-300 font-bold">🌊 SWING PRINCIPAL</button>
          <button type="button" data-pf="SAFE" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-emerald-300">✔ SIN PRECAUCIÓN</button>
          <button type="button" data-pf="WAIT" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-slate-400">⏳ EN ESPERA</button>
          <button type="button" data-pf="NEWS" class="pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-orange-300">⚠️ NOTICIA HOY</button>
        </div>

        <div class="relative flex items-center">
          <span class="absolute left-3 text-amber-400 text-sm pointer-events-none">🔍</span>
          <input id="pair-search-input" type="text" placeholder="Buscar par o activo (ej: EURUSD, XAU, GBP, JPY, US30, BTC...)" class="w-full h-10 pl-9 pr-9 rounded-lg bg-[#050811] border border-slate-700 focus:border-amber-400 focus:outline-none text-xs font-mono text-white placeholder-slate-500" />
          <button id="pair-search-clear" type="button" data-action="clear-search" class="hidden absolute right-2.5 px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 hover:text-white text-xs font-bold">✕</button>
        </div>

        <div id="panel-jarvis-grid" class="grid grid-cols-1 md:grid-cols-2 gap-4 items-start"></div>
      </section>

      <!-- SUBPANEL DAY TRADING -->
      <section id="ptab-daytrading" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h3 class="font-hud text-sm font-bold text-cyan-300">⚡ MESA INTRADÍA / DAY TRADING (1H · RETROCESOS FRESCOS)</h3>
            <p class="text-[11px] text-slate-400 mt-0.5">Activos con zona válida (OB+FVG, OB o FVG) y distancia operativa cercana para ejecución intradía hasta TP1.</p>
          </div>
          <span id="daytrading-count-badge" class="text-xs px-2.5 py-1 rounded bg-cyan-500/15 border border-cyan-400/50 text-cyan-300 font-bold">0 OPORTUNIDADES</span>
        </div>
        <div id="panel-daytrading-grid" class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs"></div>
      </section>

      <!-- SUBPANEL RACHAS SEMANALES -->
      <section id="ptab-streaks" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h3 class="font-hud text-sm font-bold text-orange-300">🔥 RACHAS AUTOMÁTICAS SEMANALES (H.O.M.E.R.)</h3>
            <p id="streaks-week-subtitle" class="text-[11px] text-slate-400 mt-0.5">Reinicio automático cada domingo 08:00 AM (UTC-4). Registra ganadas, perdidas al tocar Stop y descartadas sin entrada.</p>
          </div>
          <span id="streaks-badge-top" class="text-xs px-2.5 py-1 rounded bg-orange-500/15 border border-orange-400/50 text-orange-200 font-bold">RACHA ACTUAL: 0</span>
        </div>

        <div class="grid grid-cols-2 sm:grid-cols-5 gap-2.5 text-xs">
          <div class="bg-[#050811] border border-emerald-500/40 rounded-xl p-3">
            <div class="text-[10px] text-emerald-400">GANADAS (TP1)</div>
            <div id="st-wins" class="font-hud text-xl font-black text-emerald-300 mt-0.5">0</div>
          </div>
          <div class="bg-[#050811] border border-red-500/40 rounded-xl p-3">
            <div class="text-[10px] text-red-400">PERDIDAS (STOP)</div>
            <div id="st-losses" class="font-hud text-xl font-black text-red-300 mt-0.5">0</div>
          </div>
          <div class="bg-[#050811] border border-amber-500/40 rounded-xl p-3">
            <div class="text-[10px] text-amber-400">ACIERTO SEMANAL</div>
            <div id="st-winrate" class="font-hud text-xl font-black text-amber-300 mt-0.5">0%</div>
          </div>
          <div class="bg-[#050811] border border-indigo-500/40 rounded-xl p-3">
            <div class="text-[10px] text-indigo-300">MEJOR RACHA WIN</div>
            <div id="st-best" class="font-hud text-xl font-black text-indigo-200 mt-0.5">0</div>
          </div>
          <div class="bg-[#050811] border border-slate-700 rounded-xl p-3">
            <div class="text-[10px] text-slate-400">NO CONTADAS (SIN ENT.)</div>
            <div id="st-skipped" class="font-hud text-xl font-black text-slate-300 mt-0.5">0</div>
          </div>
        </div>

        <div class="flex flex-wrap gap-1.5 text-xs font-mono">
          <button type="button" data-sf="ALL" class="sf-btn px-2.5 py-1 rounded bg-orange-500 text-black font-bold">TODAS</button>
          <button type="button" data-sf="WIN" class="sf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-emerald-400">✔ GANADAS</button>
          <button type="button" data-sf="LOSS" class="sf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-red-400">✕ PERDIDAS (STOP)</button>
          <button type="button" data-sf="NO_ENTRY" class="sf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-slate-300">○ NO CONTADAS (SIN ENTRADA)</button>
        </div>

        <div id="streaks-records-list" class="space-y-2 text-xs"></div>
      </section>

      <!-- SUBPANEL ULTRÓN -->
      <section id="ptab-ultron" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400 border-b border-slate-800 pb-2">
          <span class="font-bold text-slate-200">CAPAS ESTRUCTURALES:</span>
          <div class="flex flex-wrap gap-3">
            <span class="text-rose-300">▲ BSL (Liquidez Arriba)</span>
            <span class="text-teal-300">▼ SSL (Liquidez Abajo)</span>
            <span class="text-amber-300">━ EQ-50%</span>
            <span class="text-indigo-300">🌊 Zona Swing Válida</span>
          </div>
        </div>
        <div id="pu-wait-banner" class="hidden bg-slate-800/70 border border-slate-600 rounded-lg p-2.5 text-xs text-slate-200"></div>
        <div id="pu-news-banner" class="hidden bg-orange-500/15 border border-orange-400/60 rounded-lg p-2.5 text-xs text-orange-200"></div>
        <div id="pu-swing-banner" class="hidden bg-indigo-500/15 border border-indigo-400/60 rounded-lg p-2.5 text-xs text-indigo-200"></div>
        <div class="grid grid-cols-3 sm:grid-cols-6 gap-1.5" id="panel-ultron-selector"></div>
        <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
          <div>
            <span id="pu-sym" class="font-hud font-bold text-red-400 text-base">XAUUSD</span>
            <span id="pu-price" class="ml-2 font-bold text-amber-300">--</span>
            <span id="pu-status" class="ml-2 text-emerald-400">--</span>
          </div>
          <div class="flex gap-1">
            <button type="button" data-tf="1w" class="ctf px-2.5 py-1 rounded bg-[#090d16] border border-slate-800 text-slate-300">1S</button>
            <button type="button" data-tf="1d" class="ctf px-2.5 py-1 rounded bg-[#090d16] border border-slate-800 text-slate-300">1D</button>
            <button type="button" data-tf="4h" class="ctf px-2.5 py-1 rounded bg-[#090d16] border border-slate-800 text-slate-300">4H</button>
            <button type="button" data-tf="1h" class="ctf px-2.5 py-1 rounded bg-red-500 text-white font-bold">1H</button>
          </div>
        </div>
        <div class="w-full bg-[#030509] border border-slate-800 rounded-lg overflow-hidden">
          <canvas id="ultron-canvas" class="w-full h-[360px] block"></canvas>
        </div>
        <div class="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
          <div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[9px] text-slate-400">SEMANAL (1S)</div><div id="pu-tf-w" class="font-bold text-white text-xs mt-0.5">--</div></div>
          <div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[9px] text-slate-400">DIARIO (1D)</div><div id="pu-tf-d" class="font-bold text-white text-xs mt-0.5">--</div></div>
          <div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[9px] text-slate-400">4 HORAS (4H)</div><div id="pu-tf-4h" class="font-bold text-white text-xs mt-0.5">--</div></div>
          <div class="bg-[#050811] border border-cyan-500/30 rounded p-2"><div class="text-[9px] text-cyan-400">ATR DIARIO (14)</div><div id="pu-atr" class="font-bold text-cyan-200 text-xs mt-0.5">--</div></div>
          <div class="bg-[#050811] border border-amber-500/30 rounded p-2"><div class="text-[9px] text-amber-400">RANGO 20 DÍAS</div><div id="pu-r20" class="font-bold text-amber-200 text-xs mt-0.5">--</div></div>
        </div>
        <div id="pu-levels-grid" class="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
          <div class="bg-[#050811] border border-slate-800 rounded p-2.5"><div class="text-[10px] text-sky-400">ENTRADA (OB/FVG)</div><div id="pu-entry" class="font-bold text-white text-sm">--</div><div id="pu-dist" class="text-[10px] text-slate-400">--</div></div>
          <div class="bg-[#050811] border border-slate-800 rounded p-2.5"><div class="text-[10px] text-red-400">STOP ESTRUCTURAL</div><div id="pu-sl" class="font-bold text-red-400 text-sm">--</div><div id="pu-sl-pips" class="text-[10px] text-red-300">--</div></div>
          <div class="bg-[#050811] border border-indigo-500/40 rounded p-2.5"><div class="text-[10px] text-indigo-300">GATILLO BE (+1R)</div><div id="pu-be" class="font-bold text-indigo-300 text-sm">--</div><div class="text-[10px] text-slate-400">Subir SL a Entrada</div></div>
          <div class="bg-[#050811] border border-slate-800 rounded p-2.5"><div class="text-[10px] text-emerald-400">TP1 PARCIAL (1:2.5)</div><div id="pu-tp1" class="font-bold text-emerald-400 text-sm">--</div><div id="pu-tp1-pips" class="text-[10px] text-emerald-300">--</div></div>
          <div class="bg-[#050811] border border-slate-800 rounded p-2.5"><div class="text-[10px] text-emerald-400" id="pu-tp2-lbl">SWING TP (1:4.5)</div><div id="pu-tp2" class="font-bold text-emerald-400 text-sm">--</div><div id="pu-tp2-pips" class="text-[10px] text-emerald-300">--</div></div>
        </div>
      </section>

      <!-- SUBPANEL F.R.I.D.A.Y. -->
      <section id="ptab-friday" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
          <div>
            <h3 class="font-hud text-sm font-bold text-purple-400">🟣 ACADEMIA INSTITUCIONAL F.R.I.D.A.Y. (16 MÓDULOS)</h3>
            <p class="text-[11px] text-slate-400">Toca cualquier módulo para leer la regla institucional completa y marcarlo como completado.</p>
          </div>
          <span id="panel-course-pct" class="text-xs font-bold text-purple-300">0% COMPLETADO</span>
        </div>
        <div id="panel-lessons-list" class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs"></div>
      </section>

      <!-- SUBPANEL VISIÓN -->
      <section id="ptab-vision" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-2 border-b border-slate-800 text-xs font-mono">
          <button type="button" data-vtab="RESUMEN" class="vtab shrink-0 px-3 py-1.5 rounded-lg bg-sky-500 text-black font-bold">📋 RESUMEN</button>
          <button type="button" data-vtab="CUADRANTE" class="vtab shrink-0 px-3 py-1.5 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">🧭 FUERZA DIVISAS</button>
          <button type="button" data-vtab="BANCOS" class="vtab shrink-0 px-3 py-1.5 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">🏦 BANCOS CENTRALES</button>
          <button type="button" data-vtab="TASAS" class="vtab shrink-0 px-3 py-1.5 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">📈 TASAS &amp; DXY</button>
          <button type="button" data-vtab="NOTICIAS" class="vtab shrink-0 px-3 py-1.5 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300">📰 NOTICIAS &amp; CALENDARIO</button>
        </div>

        <div id="vsub-RESUMEN" class="space-y-4">
          <div class="bg-sky-950/30 border border-sky-500/40 rounded-xl p-3.5 space-y-1.5">
            <div class="text-[10px] font-hud tracking-widest text-sky-400">BRIEF DIARIO INSTITUCIONAL</div>
            <h3 id="pv-headline" class="font-bold text-white text-sm">--</h3>
            <p id="pv-narrative" class="text-xs text-slate-300 leading-relaxed">--</p>
          </div>
          <div class="space-y-2">
            <h4 class="font-hud text-xs font-bold text-amber-300 tracking-wider">🏛️ ÍNDICES DE WALL STREET EN VIVO</h4>
            <div id="pv-wallstreet" class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-xs"></div>
          </div>
        </div>

        <div id="vsub-CUADRANTE" class="hidden space-y-3">
          <div class="text-xs text-slate-400">Fuerza relativa híbrida (65% 1D + 35% 4H). Priorice cruces <span class="text-emerald-400 font-bold">FUERTE</span> contra <span class="text-red-400 font-bold">DÉBIL</span>.</div>
          <div id="pv-quadrant" class="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-xs"></div>
        </div>

        <div id="vsub-BANCOS" class="hidden space-y-3">
          <div class="text-xs text-slate-400">Postura monetaria de referencia para direccionar la Mesa de Swing.</div>
          <div id="pv-banks" class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs"></div>
        </div>

        <div id="vsub-TASAS" class="hidden space-y-3">
          <div id="pv-rates" class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs"></div>
          <div class="bg-[#050811] border border-slate-800 rounded-xl p-3.5 text-xs text-slate-300 space-y-1.5">
            <div class="font-bold text-sky-300">Guía rápida Tasas y DXY:</div>
            <p>• Si <strong>DXY</strong> y <strong>US10Y</strong> suben juntos: presión bajista en <strong>EURUSD, GBPUSD, AUDUSD y XAUUSD</strong>, y empuje alcista en <strong>USDJPY</strong>.</p>
            <p>• Si <strong>US10Y</strong> cae con fuerza: favorece compras en <strong>Oro (XAUUSD)</strong> y <strong>Nasdaq (USTEC)</strong>.</p>
          </div>
        </div>

        <div id="vsub-NOTICIAS" class="hidden space-y-4">
          <div class="space-y-2">
            <h4 class="font-hud text-xs font-bold text-cyan-400 tracking-wider">📅 CALENDARIO ECONÓMICO DE HOY (ALTO IMPACTO)</h4>
            <div id="pv-calendar" class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs"></div>
          </div>
          <div class="space-y-2">
            <h4 class="font-hud text-xs font-bold text-emerald-400 tracking-wider">📰 TITULARES INSTITUCIONALES EN VIVO</h4>
            <div id="pv-news" class="space-y-2.5 text-xs"></div>
          </div>
        </div>
      </section>

      <!-- SUBPANEL DIARIO KAREN -->
      <section id="ptab-karen" class="hidden hud-panel rounded-xl p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="font-hud text-sm font-bold text-rose-400">🕸️ BITÁCORA PERSONAL KAREN (SINCRONIZABLE)</h3>
          <div class="flex items-center gap-2">
            <span id="sync-status-badge" class="text-[10px] px-2 py-0.5 rounded bg-slate-800 text-slate-300">LOCAL</span>
            <div id="homer-stats-badge" class="text-xs text-lime-400 font-bold">BITÁCORA: 0% (+0R)</div>
          </div>
        </div>
        <div class="bg-[#050811] border border-slate-800 rounded-lg p-3 flex flex-wrap items-center justify-between gap-2 text-[11px]">
          <div class="text-slate-300">
            <strong class="text-rose-300">☁️ Nube PC ↔ Celular:</strong>
            <span id="cloud-token-info">Pulsa VINCULAR NUBE para sincronizar journal.json</span>
          </div>
          <div class="flex gap-2">
            <button type="button" data-action="config-cloud" class="px-3 py-1.5 rounded bg-rose-500/20 border border-rose-400/60 text-rose-200 font-bold">🔑 VINCULAR NUBE</button>
            <button type="button" data-action="sync-cloud" class="px-3 py-1.5 rounded bg-slate-800 border border-slate-700 text-slate-200 font-bold">↻ SINCRONIZAR</button>
          </div>
        </div>
        <form id="journal-form" class="grid grid-cols-1 sm:grid-cols-5 gap-2 text-xs">
          <select id="j-pair" class="bg-[#050811] border border-slate-800 rounded px-2.5 py-2 text-white">
            <option value="XAUUSD">XAUUSD</option><option value="EURUSD">EURUSD</option><option value="GBPUSD">GBPUSD</option>
            <option value="USDJPY">USDJPY</option><option value="GBPJPY">GBPJPY</option><option value="AUDUSD">AUDUSD</option>
            <option value="AUDJPY">AUDJPY</option><option value="EURJPY">EURJPY</option><option value="USDCAD">USDCAD</option>
            <option value="US30">US30</option><option value="USTEC">USTEC</option><option value="BTCUSD">BTCUSD</option>
          </select>
          <select id="j-dir" class="bg-[#050811] border border-slate-800 rounded px-2.5 py-2 text-white"><option value="COMPRA">COMPRA</option><option value="VENTA">VENTA</option></select>
          <select id="j-res" class="bg-[#050811] border border-slate-800 rounded px-2.5 py-2 text-white"><option value="WIN">GANADA (+2.5R)</option><option value="LOSS">PERDIDA (-1R)</option><option value="BE">BREAK EVEN (0R)</option></select>
          <input id="j-note" type="text" placeholder="Plan, emoción o captura..." required class="bg-[#050811] border border-slate-800 rounded px-2.5 py-2 text-white" />
          <button type="submit" class="bg-rose-500 hover:bg-rose-400 text-black font-bold rounded px-3 py-2">ANOTAR</button>
        </form>
        <div id="journal-list" class="space-y-2 text-xs"></div>
      </section>
    </div>
  </main>

  <!-- DOCK INFERIOR DE 7 AGENTES -->
  <nav class="fixed bottom-0 inset-x-0 z-50 bg-[#04060c]/95 backdrop-blur-md border-t border-slate-800/90 py-1.5 px-2">
    <div class="max-w-4xl mx-auto grid grid-cols-7 gap-1 text-center text-[9px] font-mono">
      <button type="button" data-ag="jarvis" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-amber-400 font-bold"><span>⚡</span><span>JARVIS</span></button>
      <button type="button" data-ag="vision" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>🌐</span><span>VISIÓN</span></button>
      <button type="button" data-ag="ultron" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>🎯</span><span>ULTRÓN</span></button>
      <button type="button" data-ag="friday" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>🟣</span><span>F.R.I.D.A.Y.</span></button>
      <button type="button" data-ag="edith" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>🛡️</span><span>E.D.I.T.H.</span></button>
      <button type="button" data-ag="karen" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>🕸️</span><span>KAREN</span></button>
      <button type="button" data-ag="homer" class="ag-btn py-1 rounded flex flex-col items-center gap-0.5 text-slate-400"><span>📊</span><span>H.O.M.E.R.</span></button>
    </div>
  </nav>

  <script>
    (function () {
      const AGENTS = {
        jarvis: {
          name: 'JARVIS · DIRECTOR DE OPERACIONES',
          color: '#f59e0b',
          tab: 'jarvis',
          pitch: 0.96,
          rate: 1.0,
          preferGender: 'male',
          prompt: 'Eres JARVIS, director táctico de LATICCE. Respondes con detalle, claridad y criterio institucional sobre el activo pedido, prioridad Swing First, Foco Principal #1 y contexto técnico/macro.'
        },
        vision: {
          name: 'VISIÓN · INTELIGENCIA MACROECONÓMICA',
          color: '#38bdf8',
          tab: 'vision',
          pitch: 0.86,
          rate: 0.94,
          preferGender: 'male',
          prompt: 'Eres VISIÓN, analista macroeconómico de LATICCE. Explicas a fondo DXY, bonos US10Y, fuerza relativa de divisas (FUERTE vs DÉBIL), bancos centrales y noticias de alto impacto.'
        },
        ultron: {
          name: 'ULTRÓN · ESCÁNER ESTRUCTURAL OB+FVG',
          color: '#ef4444',
          tab: 'ultron',
          pitch: 0.72,
          rate: 0.90,
          preferGender: 'male',
          prompt: 'Eres ULTRÓN, especialista en estructura institucional (Order Blocks, FVG, EQ-50%, BSL/SSL, BOS/CHoCH). Explicas con precisión por qué un activo está válido o en ESPERAR.'
        },
        friday: {
          name: 'F.R.I.D.A.Y. · ACADEMIA INSTITUCIONAL',
          color: '#a855f7',
          tab: 'friday',
          pitch: 1.18,
          rate: 1.04,
          preferGender: 'female',
          prompt: 'Eres F.R.I.D.A.Y., mentora didáctica de LATICCE. Explicas de forma clara y completa conceptos como OB, FVG, EQ-50%, liquidez BSL/SSL, DXY, tasas y gestión de riesgo.'
        },
        edith: {
          name: 'E.D.I.T.H. · GESTIÓN DE RIESGO Y SWING',
          color: '#10b981',
          tab: 'jarvis',
          pitch: 1.08,
          rate: 0.98,
          preferGender: 'female',
          prompt: 'Eres E.D.I.T.H., oficial de defensa de capital en cuenta de $1,000 USD. Detallas distancias en pips/puntos, riesgo (0.5% = $5 o 1% = $10), Gatillo BE (+1R), TP1 (1:2.5) y Swing TP (1:4.5).'
        },
        karen: {
          name: 'KAREN · AUDITORÍA PSICOLÓGICA',
          color: '#f43f5e',
          tab: 'karen',
          pitch: 1.12,
          rate: 0.97,
          preferGender: 'female',
          prompt: 'Eres KAREN, coach de disciplina emocional en LATICCE. Ayudas a controlar ansiedad, FOMO, revancha y sobreoperativa con consejos concretos y empáticos.'
        },
        homer: {
          name: 'H.O.M.E.R. · ESTADÍSTICA Y RACHAS',
          color: '#84cc16',
          tab: 'streaks',
          pitch: 0.82,
          rate: 1.05,
          preferGender: 'male',
          prompt: 'Eres H.O.M.E.R., auditor estadístico de LATICCE. Analizas las rachas semanales (reinicio domingo 08:00 AM UTC-4), ganadas, perdidas al tocar Stop y operaciones descartadas sin entrada.'
        }
      };

      const LESSONS = [
        { t: '1. Estructura Institucional (BOS y CHoCH)', d: 'Quiebres reales de estructura con cuerpo de vela antes de validar tendencia o giro.', r: 'Regla: Nunca operes contra el BOS de 1D y 4H.' },
        { t: '2. Cascada OB + FVG (3 Niveles)', d: 'Prioridad #1: Order Block + Fair Value Gap. Prioridad #2: OB limpio. Prioridad #3: FVG de retroceso.', r: 'Regla: El SL siempre va detrás del extremo estructural.' },
        { t: '3. Liquidez Externa (BSL / SSL)', d: 'El precio barre máximos iguales (BSL) o mínimos iguales (SSL) antes del desplazamiento real.', r: 'Regla: No pongas tu SL en niveles obvios.' },
        { t: '4. Zona Descuento y Premium (EQ-50%)', d: 'Compras válidas únicamente por debajo del 50% del rango; ventas únicamente por encima del 50%.', r: 'Regla: Nunca compres caro ni vendas barato.' },
        { t: '5. Fuerza Relativa de Divisas', d: 'Cruzar divisa FUERTE contra DÉBIL multiplica el recorrido institucional.', r: 'Regla: Evita pares donde ambas divisas están NEUTRALES.' },
        { t: '6. Foco Principal #1 (Concentración)', d: 'Enfocarse en el activo con mayor confluencia evita duplicar riesgo en cestas correlacionadas.', r: 'Regla: Calidad institucional supera cantidad.' },
        { t: '7. Blindaje Break Even (+1R)', d: 'Cuando el precio alcanza 1 vez el riesgo inicial, el Stop Loss pasa a precio de entrada.', r: 'Regla: Protege el capital antes de buscar objetivos largos.' },
        { t: '8. Protocolo Swing First (1:2.5 a 1:4.5)', d: 'Cuando 1D, 4H y Macro van juntos, deja correr tras cobrar parciales en TP1.', r: 'Regla: Solo piramida cuando la base está en BE.' },
        { t: '9. Filtro ESPERAR (Cero Ruido)', d: 'Cuando no existe bloque válido en EQ-50%, el gráfico permanece limpio en ESPERAR.', r: 'Regla: No operar también es una posición ganadora.' },
        { t: '10. Bancos Centrales (Hawkish vs Dovish)', d: 'El capital fluye hacia monedas con tasas altas o restrictivas y sale de monedas con recortes.', r: 'Regla: Alinea tus Swings con la política monetaria.' },
        { t: '11. Termómetro DXY y Bonos US10Y', d: 'Repuntes simultáneos de DXY y US10Y presionan a la baja a Oro, Euro y Libra.', r: 'Regla: Revisa VISIÓN antes de abrir posiciones en USD.' },
        { t: '12. Noticias Rojas de Alto Impacto', d: 'CPI, NFP y decisiones de tasas generan latigazos que barren stops ajustados.', r: 'Regla: Evita abrir órdenes 15 minutos antes de dato rojo.' },
        { t: '13. Gestión de Riesgo en Cuenta $1,000', d: 'Riesgo fijo de 0.5% ($5) en entradas con precaución y 1% ($10) en Swing Principal limpio.', r: 'Regla: Calcula el lote según los pips de SL, nunca al azar.' },
        { t: '14. Killzones Londres y Nueva York', d: 'Las mayores inyecciones de volumen ocurren entre 07:00-11:00 UTC y 12:00-16:00 UTC.', r: 'Regla: Prioriza ejecuciones dentro de Killzone.' },
        { t: '15. Auditoría de Rachas Semanales', d: 'Las señales que nunca tocan entrada no cuentan; solo se miden las que activan entrada y van a TP1 o SL.', r: 'Regla: Evalúa tu esperanza matemática cada domingo.' },
        { t: '16. Disciplina Psicológica (Anti-FOMO)', d: 'Si el precio ya despegó sin tocar tu bloque, déjalo ir y espera el siguiente retroceso válido.', r: 'Regla: Nunca persigas velas extendidas.' }
      ];

      const BANKS_INFO = [
        { bank: 'FED (EE.UU. · USD)', stance: 'NEUTRAL / RESTRICTIVO', bias: 'BULLISH', detail: 'Mantiene tasas elevadas vigilando inflación subyacente y empleo.' },
        { bank: 'BCE (Eurozona · EUR)', stance: 'CAUTELA / FLEXIBLE', bias: 'NEUTRAL', detail: 'Evalúa crecimiento moderado frente a estabilidad de precios.' },
        { bank: 'BoE (Reino Unido · GBP)', stance: 'GRADUAL', bias: 'NEUTRAL', detail: 'Inflación de servicios condiciona el ritmo de ajustes.' },
        { bank: 'BoJ (Japón · JPY)', stance: 'NORMALIZACIÓN LENTA', bias: 'BEARISH', detail: 'Diferencial de tasas aún favorece carry trade en cruces JPY.' },
        { bank: 'RBA (Australia · AUD)', stance: 'FIRME', bias: 'BULLISH', detail: 'Sensible a materias primas y demanda asiática.' },
        { bank: 'RBNZ (Nueva Zelanda · NZD)', stance: 'FLEXIBLE', bias: 'BEARISH', detail: 'Enfocado en reactivación interna.' },
        { bank: 'BoC (Canadá · CAD)', stance: 'ACOMODATICIO', bias: 'BEARISH', detail: 'Correlacionado con petróleo y diferencial frente a EE.UU.' },
        { bank: 'SNB (Suiza · CHF)', stance: 'ESTABLE / REFUGIO', bias: 'NEUTRAL', detail: 'Demanda defensiva en episodios de aversión al riesgo.' }
      ];

      let appData = null;
      let currentAgent = 'jarvis';
      let timbreOffset = 0;
      let isPanelMode = false;
      let currentPanelTab = 'jarvis';
      let currentFilter = 'ALL';
      let streakFilter = 'ALL';
      let pairSearch = '';
      let openWhyMap = {};
      let selectedSymbol = 'XAUUSD';
      let chartTF = '1h';
      let voiceOn = false;
      let trades = [];
      let completedLessons = [];
      let ghToken = '';
      let geminiKey = '';

      try { trades = JSON.parse(localStorage.getItem('laticce_trades') || '[]'); } catch (e) { trades = []; }
      try { completedLessons = JSON.parse(localStorage.getItem('laticce_lessons') || '[]'); } catch (e) { completedLessons = []; }
      try { ghToken = localStorage.getItem('laticce_gh_token') || ''; } catch (e) {}
      try { geminiKey = localStorage.getItem('laticce_gemini_key') || ''; } catch (e) {}

      function safeNum(v, fb) {
        const n = Number(v);
        return Number.isFinite(n) ? n : (fb || 0);
      }

      function decodeBase64Utf8(b64) {
        const clean = String(b64 || '').replace(/\s+/g, '');
        return JSON.parse(decodeURIComponent(escape(atob(clean))));
      }

      function hideBootScreen() {
        const bs = document.getElementById('boot-screen');
        if (bs) bs.style.display = 'none';
      }

      function togglePanelMode() {
        isPanelMode = !isPanelMode;
        const cv = document.getElementById('cockpit-view');
        const pv = document.getElementById('panel-view');
        const btn = document.getElementById('mode-toggle-btn');
        if (cv) cv.classList.toggle('hidden', isPanelMode);
        if (pv) pv.classList.toggle('hidden', !isPanelMode);
        if (btn) btn.textContent = isPanelMode ? '◂ CABINA' : 'VER PANEL ▸';
        if (isPanelMode && currentPanelTab === 'ultron') setTimeout(drawUltronChart, 40);
      }

      function switchPanelTab(tab) {
        currentPanelTab = tab;
        ['jarvis', 'daytrading', 'streaks', 'ultron', 'friday', 'vision', 'karen'].forEach(function (t) {
          const el = document.getElementById('ptab-' + t);
          if (el) el.classList.toggle('hidden', t !== tab);
        });
        document.querySelectorAll('.ptab').forEach(function (btn) {
          const active = btn.getAttribute('data-tab') === tab;
          btn.className = active
            ? 'ptab px-3 py-2 rounded-lg bg-amber-500 text-black font-bold'
            : 'ptab px-3 py-2 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300';
        });
        if (tab === 'ultron') setTimeout(drawUltronChart, 40);
      }

      function setVisionSubTab(sub) {
        ['RESUMEN', 'CUADRANTE', 'BANCOS', 'TASAS', 'NOTICIAS'].forEach(function (s) {
          const el = document.getElementById('vsub-' + s);
          if (el) el.classList.toggle('hidden', s !== sub);
        });
        document.querySelectorAll('.vtab').forEach(function (btn) {
          const active = btn.getAttribute('data-vtab') === sub;
          btn.className = active
            ? 'vtab shrink-0 px-3 py-1.5 rounded-lg bg-sky-500 text-black font-bold'
            : 'vtab shrink-0 px-3 py-1.5 rounded-lg bg-[#090d16] border border-slate-800 text-slate-300';
        });
      }

      function getDistUnits(a) {
        if (!a || !a.setup) return { units: 0, label: 'pips' };
        const diff = Math.abs(safeNum(a.price, 0) - safeNum(a.setup.entry, 0));
        const pip = safeNum(a.pip, 0.0001);
        const u = pip > 0 ? (diff / pip) : diff;
        const lbl = (a.type === 'forex' || a.type === 'metal') ? 'pips' : 'pts';
        return { units: Number(u.toFixed(1)), label: lbl };
      }

      function getRiskUnits(a) {
        if (!a || !a.setup) return { sl: 0, tp1: 0, tp2: 0, label: 'pips' };
        const pip = safeNum(a.pip, 0.0001);
        const slU = pip > 0 ? Math.abs(safeNum(a.setup.entry) - safeNum(a.setup.sl)) / pip : 0;
        const tp1U = pip > 0 ? Math.abs(safeNum(a.setup.tp1) - safeNum(a.setup.entry)) / pip : 0;
        const tp2U = pip > 0 ? Math.abs(safeNum(a.setup.tp2) - safeNum(a.setup.entry)) / pip : 0;
        const lbl = (a.type === 'forex' || a.type === 'metal') ? 'pips' : 'pts';
        return { sl: Number(slU.toFixed(1)), tp1: Number(tp1U.toFixed(1)), tp2: Number(tp2U.toFixed(1)), label: lbl };
      }

      function buildFullWhyExplanation(a) {
        if (!a) return '';
        const d = getDistUnits(a);
        const r = getRiskUnits(a);
        const basePart = a.macro_reason || '';
        const liqPart = ' Liquidez de referencia: BSL ' + (a.liquidity ? a.liquidity.bsl : '--') + ' · SSL ' + (a.liquidity ? a.liquidity.ssl : '--') + ' · EQ-50% ' + (a.liquidity ? a.liquidity.eq50 : '--') + '.';
        const newsPart = (a.news_warning && a.news_warning.active)
          ? ' Aviso de calendario: hoy tiene noticia de alto impacto en ' + a.news_warning.currencies + ' (' + (a.news_warning.events || []).join(', ') + ').'
          : ' Sin noticias rojas activas hoy para este cruce.';
        if (!a.has_valid_ob) {
          return basePart + liqPart + newsPart + ' Al no haber un bloque institucional fresco y limpio en zona válida sin mitigar, se mantiene en ESPERAR para evitar entradas forzadas o con mal posicionamiento.';
        }
        return basePart + liqPart + ' Distancia actual a entrada: ' + d.units + ' ' + d.label + ', con Stop estructural de ' + r.sl + ' ' + r.label + ', Gatillo BE (+1R) en ' + a.setup.be + ', TP1 en ' + a.setup.tp1 + ' (+' + r.tp1 + ' ' + r.label + ') y Swing TP en ' + a.setup.tp2 + '.' + newsPart;
      }

      function formatStrengthBadge(lbl) {
        const st = String(lbl || 'NEUTRAL').toUpperCase();
        if (st === 'FUERTE') return '<span class="text-emerald-400 font-bold">FUERTE</span>';
        if (st === 'DEBIL' || st === 'DÉBIL') return '<span class="text-red-400 font-bold">DÉBIL</span>';
        return '<span class="text-slate-400">NEUTRAL</span>';
      }

      function getAssetStrengthHtml(a) {
        if (!a) return '';
        const lbls = (appData && appData.currency_strength && appData.currency_strength.labels) || {};
        const b = a.base;
        const q = a.quote;
        if (b && q && (lbls[b] || lbls[q])) {
          return b + ' ' + formatStrengthBadge(lbls[b]) + ' · ' + q + ' ' + formatStrengthBadge(lbls[q]);
        }
        return '<span class="text-slate-300">' + (a.economy_short || '') + '</span>';
      }

      function findAssetInQuery(qRaw) {
        if (!appData || !Array.isArray(appData.assets)) return null;
        const cleanUp = (qRaw || '').toUpperCase().replace(/[^A-Z0-9]/g, '');
        if (!cleanUp) return null;

        let found = appData.assets.find(function (a) { return cleanUp.indexOf(a.symbol) !== -1; });
        if (found) return found;

        const aliases = [
          { keys: ['ORO', 'GOLD', 'XAU'], sym: 'XAUUSD' },
          { keys: ['BITCOIN', 'BTC'], sym: 'BTCUSD' },
          { keys: ['NASDAQ', 'USTEC', 'NAS100'], sym: 'USTEC' },
          { keys: ['DOW', 'US30', 'DJ30'], sym: 'US30' },
          { keys: ['SP500', 'US500', 'SPX'], sym: 'US500' },
          { keys: ['EURO', 'EURUSD'], sym: 'EURUSD' },
          { keys: ['LIBRA', 'GBPUSD'], sym: 'GBPUSD' },
          { keys: ['YEN', 'USDJPY'], sym: 'USDJPY' }
        ];
        for (let i = 0; i < aliases.length; i++) {
          if (aliases[i].keys.some(function (k) { return cleanUp.indexOf(k) !== -1; })) {
            const match = appData.assets.find(function (a) { return a.symbol === aliases[i].sym; });
            if (match) return match;
          }
        }
        return null;
      }

      function buildDetailedCharacterReply(qRaw, agentKey) {
        if (!appData || !Array.isArray(appData.assets)) {
          return 'Sincronizando telemetría del mercado desde GitHub, señor. En unos segundos tendré cargados los 22 activos con sus datos técnicos y macroeconómicos.';
        }
        const q = (qRaw || '').toLowerCase();
        const fp = appData.focus_pick && appData.focus_pick.primary;
        const st = appData.streaks || { wins: 0, losses: 0, win_rate: 0, current_streak: 0, streak_type: 'NONE', skipped_no_entry: 0, week_id: '' };
        const b = appData.brief || {};
        const lbls = (appData.currency_strength && appData.currency_strength.labels) || {};
        const validAssets = appData.assets.filter(function (x) { return x.has_valid_ob; });
        const swingAssets = appData.assets.filter(function (x) { return x.swing_potential && x.swing_potential.active; });

        const mentioned = findAssetInQuery(qRaw);
        if (mentioned) selectedSymbol = mentioned.symbol;
        const target = mentioned || appData.assets.find(function (x) { return x.symbol === selectedSymbol; }) || (fp ? appData.assets.find(function (x) { return x.symbol === fp.symbol; }) : appData.assets[0]);

        if (agentKey === 'vision') {
          const strong = Object.keys(lbls).filter(function (c) { return lbls[c] === 'FUERTE'; });
          const weak = Object.keys(lbls).filter(function (c) { return lbls[c] === 'DEBIL'; });
          const newsToday = appData.calendar || [];
          if (q.indexOf('noticia') !== -1 || q.indexOf('calendario') !== -1 || q.indexOf('riesgo') !== -1) {
            return newsToday.length
              ? 'VISIÓN · Reporte de calendario y riesgo: Hoy figuran ' + newsToday.length + ' evento(s) de alto impacto: ' + newsToday.map(function (e) { return e.currency + ' (' + e.title + ' a las ' + e.time + ')'; }).join(', ') + '. Evita abrir órdenes nuevas 15 minutos antes de cada publicación y revisa si el cruce tiene etiqueta CON PRECAUCIÓN para no quedar expuesto a latigazos de liquidez.'
              : 'VISIÓN · Calendario económico: Hoy no hay noticias rojas de alto impacto programadas en ForexFactory, por lo que las tendencias técnicas en 1D/4H y la fuerza relativa de divisas pueden desarrollarse con menor ruido de noticias.';
          }
          if (q.indexOf('banco') !== -1 || q.indexOf('fed') !== -1 || q.indexOf('tasa') !== -1) {
            return 'VISIÓN · Bancos centrales y tasas: Con el DXY en ' + (b.dxy || '--') + ' y el bono US10Y en ' + (b.us10y || '--') + '%, los flujos institucionales responden a los diferenciales de tasas y expectativas monetarias. Actualmente las divisas con mayor impulso relativo son [' + (strong.join(', ') || 'sin extremos marcados') + '] frente a las más débiles [' + (weak.join(', ') || 'sin extremos marcados') + '].';
          }
          if (mentioned) {
            return 'VISIÓN · Lectura macro de ' + mentioned.symbol + ' (' + mentioned.price + '): La lectura de fuerza relativa muestra ' + mentioned.economy_short + ' con sesgo macro ' + mentioned.macro_dir + ', mientras DXY está en ' + (b.dxy || '--') + ' y US10Y en ' + (b.us10y || '--') + '%. ' + ((mentioned.news_warning && mentioned.news_warning.active) ? ('Este cruce tiene noticia roja hoy: ' + mentioned.news_warning.events.join(', ') + '.') : ('No tiene noticias rojas directas hoy.'));
          }
          return 'VISIÓN · Panorama macroeconómico completo: El índice DXY se ubica en ' + (b.dxy || '--') + ' y los bonos US10Y en ' + (b.us10y || '--') + '%. En la matriz de fuerza relativa destacan FUERTES: ' + (strong.join(', ') || 'sin extremos') + ' y DÉBILES: ' + (weak.join(', ') || 'sin extremos') + '. Hoy hay ' + newsToday.length + ' noticia(s) roja(s) en calendario. Prioriza siempre cruces donde una divisa FUERTE enfrente a una DÉBIL.';
        }

        if (agentKey === 'ultron') {
          if (!target) return 'ULTRÓN · Sin activo disponible.';
          if (!target.has_valid_ob) {
            return 'ULTRÓN · Estructura en ' + target.symbol + ' (' + target.price + '): Actualmente está en ESPERAR. Sesgos 1S: ' + target.tf_bias.weekly + ', 1D: ' + target.tf_bias.daily + ', 4H: ' + target.tf_bias.h4 + ', 1H: ' + target.tf_bias.h1 + ', con liquidez BSL en ' + target.liquidity.bsl + ', SSL en ' + target.liquidity.ssl + ' y EQ-50% en ' + target.liquidity.eq50 + '. No hay un Order Block o FVG limpio y sin mitigar en zona válida, por lo que mantengo el gráfico limpio en espera.';
          }
          const d = getDistUnits(target);
          return 'ULTRÓN · Análisis estructural de ' + target.symbol + ' (' + target.price + '): Se detectó ' + target.setup.signal_tag + ' clasificado como ' + target.confluence.verdict_title + '. La zona institucional está entre ' + target.ob_low + ' y ' + target.ob_high + ' frente al equilibrio EQ-50% (' + target.liquidity.eq50 + '), con BSL en ' + target.liquidity.bsl + ' y SSL en ' + target.liquidity.ssl + '. El precio actual está a ' + d.units + ' ' + d.label + ' de la entrada en ' + target.setup.entry + '.';
        }

        if (agentKey === 'edith') {
          if (q.indexOf('top blanco') !== -1 || q.indexOf('mejores') !== -1 || q.indexOf('blancos') !== -1) {
            if (!validAssets.length) {
              return 'E.D.I.T.H. · Blancos operativos: En este momento ninguno de los 22 activos tiene zona válida en EQ-50%. El riesgo autorizado es $0 hasta que se forme un retroceso limpio.';
            }
            return 'E.D.I.T.H. · Blancos activos con zona válida: ' + validAssets.map(function (a) {
              const d = getDistUnits(a);
              return a.symbol + ' (' + a.setup.signal_tag + ', Ent ' + a.setup.entry + ', a ' + d.units + ' ' + d.label + ')';
            }).join(' · ') + '. Recuerda aplicar Gatillo BE en +1R y cobrar parciales en TP1.';
          }
          if (!target || !target.has_valid_ob) {
            return 'E.D.I.T.H. · Gestión de riesgo en ' + (target ? target.symbol + ' (' + target.price + ')' : 'el activo') + ': Está en ESPERAR (sin zona válida en EQ-50%). El riesgo permitido ahora mismo es $0. Cuando un setup válido se active sobre una cuenta de $1,000 USD, maneja 0.5% ($5) con precaución o 1% ($10) en Swing Principal, moviendo SL a Break Even en +1R.';
          }
          const r = getRiskUnits(target);
          const d = getDistUnits(target);
          return 'E.D.I.T.H. · Telemetría y riesgo en ' + target.symbol + ' (' + target.price + ' · ' + target.confluence.verdict_title + '): Entrada en ' + target.setup.entry + ' (a ' + d.units + ' ' + d.label + '), Stop estructural en ' + target.setup.sl + ' (' + r.sl + ' ' + r.label + '), Gatillo BE (+1R) en ' + target.setup.be + ', TP1 en ' + target.setup.tp1 + ' (+' + r.tp1 + ' ' + r.label + ', ratio 1:2.5) y objetivo extendido Swing TP en ' + target.setup.tp2 + ' (+' + r.tp2 + ' ' + r.label + ', ratio 1:4.5).';
        }

        if (agentKey === 'friday') {
          if (q.indexOf('ob') !== -1 || q.indexOf('order block') !== -1 || q.indexOf('fvg') !== -1) {
            return 'F.R.I.D.A.Y. · Order Blocks y FVG: Un Order Block es la última vela contraria antes de un impulso institucional fuerte con quiebre/desplazamiento, y un Fair Value Gap (FVG) es la ineficiencia de 3 velas donde la mecha de la vela 1 no se cruza con la de la vela 3. En LATICCE se prioriza la confluencia OB + FVG en zona de descuento (<= EQ-50%) para compras o prima (>= EQ-50%) para ventas.';
          }
          if (q.indexOf('swing') !== -1 || q.indexOf('day') !== -1) {
            return 'F.R.I.D.A.Y. · Swing vs. Day Trading: Swing First busca movimientos multi-día respaldados por 1D, 4H y contexto macro (con TP1 en 1:2.5 y Swing TP en 1:4.5), mientras que Day Trading aprovecha retrocesos frescos en 1H a favor de la dirección hasta TP1. En la pestaña CURSO F.R.I.D.A.Y. tienes los 16 módulos detallados.';
          }
          return 'F.R.I.D.A.Y. · Academia Institucional: Has completado ' + completedLessons.length + ' de ' + LESSONS.length + ' módulos (' + Math.round((completedLessons.length / LESSONS.length) * 100) + '%). Pregúntame por Order Blocks, FVG, EQ-50%, liquidez BSL/SSL, DXY, tasas o riesgo, o abre mi pestaña para revisar las 16 lecciones.';
        }

        if (agentKey === 'karen') {
          return 'KAREN · Disciplina y control emocional: Hoy tenemos ' + validAssets.length + ' activo(s) con zona válida y ' + (22 - validAssets.length) + ' en ESPERAR. Evita entrar tarde por FOMO si el precio ya corrió sin tocar tu entrada, no operes por ansiedad para recuperar una pérdida y anota cada trade en tu diario (' + trades.length + ' registro(s) guardados).';
        }

        if (agentKey === 'homer') {
          const streakTxt = st.current_streak > 0 ? (st.current_streak + ' ' + (st.streak_type === 'WIN' ? 'GANADAS' : 'PERDIDAS') + ' consecutivas') : 'sin racha consecutiva activa';
          return 'H.O.M.E.R. · Estadística semanal (' + (st.week_id || 'semana actual') + '): Registras ' + st.wins + ' ganadas (TP1), ' + st.losses + ' perdidas (tocó Stop) y ' + st.skipped_no_entry + ' no contadas por nunca tocar entrada. Porcentaje de acierto semanal: ' + st.win_rate + '% (' + streakTxt + '). El conteo se reinicia cada domingo a las 08:00 AM UTC-4.';
        }

        // JARVIS
        if (mentioned) {
          if (!mentioned.has_valid_ob) {
            return 'Señor, ' + mentioned.symbol + ' (' + mentioned.price + ') figura en ' + mentioned.confluence.verdict_title + '. ' + buildFullWhyExplanation(mentioned);
          }
          const d = getDistUnits(mentioned);
          const r = getRiskUnits(mentioned);
          return 'Señor, en ' + mentioned.symbol + ' (' + mentioned.price + ') tenemos ' + mentioned.confluence.verdict_title + ' (' + mentioned.win_prob + '% de probabilidad) con ' + mentioned.setup.signal_tag + '. Entrada en ' + mentioned.setup.entry + ' (a ' + d.units + ' ' + d.label + '), Stop en ' + mentioned.setup.sl + ' (' + r.sl + ' ' + r.label + '), Gatillo BE (+1R) en ' + mentioned.setup.be + ', TP1 en ' + mentioned.setup.tp1 + ' y Swing TP en ' + mentioned.setup.tp2 + '. ' + mentioned.macro_reason;
        }
        if (fp && fp.entry_mode !== 'ESPERAR') {
          return 'Señor, el Foco Principal #1 bajo prioridad Swing First es ' + fp.symbol + ' (' + fp.dir_label + ' · ' + fp.probability + '% prob · ' + fp.signal_tag + '), con entrada en ' + fp.entry + ', Stop en ' + fp.sl + ' y TP1 en ' + fp.tp1 + '. Actualmente hay ' + swingAssets.length + ' activo(s) con Potencial Swing y ' + validAssets.length + ' zona(s) válida(s) en el escáner.';
        }
        return 'Señor, el escáner de 22 activos reporta ' + validAssets.length + ' zona(s) válida(s) y el resto en ESPERAR para proteger capital. Las rachas semanales van en ' + st.wins + ' ganadas y ' + st.losses + ' perdidas (' + st.win_rate + '% de acierto).';
      }

      function buildCompactLiveSnapshot(targetAsset) {
        if (!appData || !Array.isArray(appData.assets)) return 'Sin datos cargados.';
        const b = appData.brief || {};
        const st = appData.streaks || {};
        const focusLine = targetAsset
          ? ('ACTIVO CONSULTADO: ' + targetAsset.symbol + ' precio=' + targetAsset.price + ', estado=' + targetAsset.confluence.verdict_title + ', valida=' + targetAsset.has_valid_ob + ', Ent=' + targetAsset.setup.entry + ', SL=' + targetAsset.setup.sl + ', BE=' + targetAsset.setup.be + ', TP1=' + targetAsset.setup.tp1 + ', TP2=' + targetAsset.setup.tp2 + ', detalle=' + targetAsset.macro_reason + ' | ')
          : '';
        const active = appData.assets.filter(function (a) { return a.has_valid_ob; }).slice(0, 6).map(function (a) {
          return a.symbol + ':' + a.price + '(' + a.confluence.verdict_title + ',Ent=' + a.setup.entry + ',SL=' + a.setup.sl + ',TP1=' + a.setup.tp1 + ')';
        }).join(' | ');
        return focusLine + 'DXY=' + (b.dxy || '--') + ', US10Y=' + (b.us10y || '--') + '%, Rachas=' + (st.wins || 0) + 'W/' + (st.losses || 0) + 'L(' + (st.win_rate || 0) + '%), ActivosValidos=[' + (active || 'Ninguno') + ']';
      }

      async function askGeminiOrLocal(qRaw, agentKey) {
        const mentioned = findAssetInQuery(qRaw);
        if (mentioned) selectedSymbol = mentioned.symbol;
        if (!geminiKey) {
          return buildDetailedCharacterReply(qRaw, agentKey);
        }
        const ag = AGENTS[agentKey] || AGENTS.jarvis;
        const target = mentioned || (appData && Array.isArray(appData.assets) ? appData.assets.find(function (x) { return x.symbol === selectedSymbol; }) : null);
        const fullPrompt = ag.prompt + '\nResponde en español de forma clara y completa (4 a 7 oraciones), sin asteriscos ni markdown, usando los datos en vivo:\n' + buildCompactLiveSnapshot(target) + '\n\nPregunta del usuario: ' + qRaw;
        const models = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-3.5-flash-lite'];
        for (let i = 0; i < models.length; i++) {
          try {
            const res = await fetch('https://generativelanguage.googleapis.com/v1beta/models/' + models[i] + ':generateContent?key=' + encodeURIComponent(geminiKey), {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                contents: [{ role: 'user', parts: [{ text: fullPrompt }] }],
                generationConfig: { temperature: 0.4, maxOutputTokens: 480 }
              })
            });
            if (!res.ok) continue;
            const j = await res.json();
            const txt = j && j.candidates && j.candidates[0] && j.candidates[0].content && j.candidates[0].content.parts && j.candidates[0].content.parts[0] && j.candidates[0].content.parts[0].text;
            if (txt) return txt.replace(/\*\*/g, '').trim();
          } catch (e) {}
        }
        return buildDetailedCharacterReply(qRaw, agentKey);
      }

      function selectAgent(ag, speakNow) {
        currentAgent = ag;
        const cfg = AGENTS[ag] || AGENTS.jarvis;
        document.documentElement.style.setProperty('--agent-color', cfg.color);
        const titleEl = document.getElementById('agent-title');
        if (titleEl) {
          titleEl.textContent = cfg.name;
          titleEl.style.color = cfg.color;
        }
        document.querySelectorAll('.ag-btn').forEach(function (b) {
          const on = b.getAttribute('data-ag') === ag;
          b.style.color = on ? cfg.color : '#94a3b8';
          b.style.fontWeight = on ? '700' : '400';
        });
        const msg = buildDetailedCharacterReply('resumen inicial', ag);
        const box = document.getElementById('agent-dialogue-box');
        if (box) box.innerHTML = msg + '<span class="typing-cursor"></span>';
        renderQuickReplies(ag);
        if (speakNow && voiceOn) speakText(msg, ag);
      }

      function renderQuickReplies(ag) {
        const qr = document.getElementById('quick-replies');
        if (!qr) return;
        const presets = {
          jarvis: ['¿Cuál es el Foco #1 Swing hoy?', '¿Qué pares van juntos?', 'Abrir Panel Completo'],
          vision: ['¿Cómo está DXY y US10Y?', '¿Qué noticias rojas hay hoy?', '¿Qué divisas están fuertes?'],
          ultron: ['Auditar estructura de ' + selectedSymbol, 'Abrir Gráfico Ultrón', '¿Qué pares están en ESPERAR?'],
          edith: ['Niveles y pips de ' + selectedSymbol, 'Top blancos activos'],
          friday: ['Explícame OB + FVG', 'Diferencia Swing vs Day Trading', 'Abrir 16 Módulos'],
          karen: ['Revisar disciplina hoy', 'Abrir Diario Karen'],
          homer: ['Resumen de Rachas Semanales', 'Abrir Pestaña Rachas']
        };
        qr.innerHTML = (presets[ag] || presets.jarvis).map(function (q) {
          return '<button type="button" data-quick="' + q + '" class="px-2.5 py-1 rounded-lg bg-[#090d16] border border-slate-700 hover:border-amber-400 text-[11px] text-slate-200">' + q + '</button>';
        }).join('');
      }

      function handleQuickChip(q) {
        if (q.indexOf('Panel Completo') !== -1) { if (!isPanelMode) togglePanelMode(); return; }
        if (q.indexOf('Gráfico Ultrón') !== -1) { if (!isPanelMode) togglePanelMode(); switchPanelTab('ultron'); return; }
        if (q.indexOf('Pestaña Rachas') !== -1) { if (!isPanelMode) togglePanelMode(); switchPanelTab('streaks'); return; }
        if (q.indexOf('16 Módulos') !== -1) { if (!isPanelMode) togglePanelMode(); switchPanelTab('friday'); return; }
        if (q.indexOf('Diario Karen') !== -1) { if (!isPanelMode) togglePanelMode(); switchPanelTab('karen'); return; }
        processChatText(q);
      }

      async function processChatText(txt) {
        const box = document.getElementById('agent-dialogue-box');
        if (box) box.innerHTML = '<span class="text-slate-400">Analizando telemetría en vivo...</span><span class="typing-cursor"></span>';
        const reply = await askGeminiOrLocal(txt, currentAgent);
        if (box) box.innerHTML = reply + '<span class="typing-cursor"></span>';
        renderQuickReplies(currentAgent);
        if (voiceOn) speakText(reply, currentAgent);
      }

      function pickVoiceForAgent(agKey) {
        if (!('speechSynthesis' in window)) return null;
        const voices = window.speechSynthesis.getVoices() || [];
        if (!voices.length) return null;
        const esVoices = voices.filter(function (v) { return (v.lang || '').toLowerCase().indexOf('es') === 0; });
        const pool = esVoices.length ? esVoices : voices;
        const cfg = AGENTS[agKey] || AGENTS.jarvis;
        const femaleHints = ['paulina', 'sofia', 'sofía', 'camila', 'lucia', 'lucía', 'catalina', 'elena', 'mia', 'mía', 'female', 'mujer'];
        const maleHints = ['jorge', 'diego', 'carlos', 'miguel', 'alvaro', 'álvaro', 'pablo', 'mateo', 'enrique', 'male', 'hombre'];
        const hints = cfg.preferGender === 'female' ? femaleHints : maleHints;
        const matched = pool.filter(function (v) {
          const n = (v.name || '').toLowerCase();
          return hints.some(function (h) { return n.indexOf(h) !== -1; });
        });
        if (matched.length) {
          return matched[timbreOffset % matched.length];
        }
        const agentIndex = Object.keys(AGENTS).indexOf(agKey);
        return pool[(Math.max(0, agentIndex) + timbreOffset) % pool.length];
      }

      function speakText(t, agKey) {
        if (!('speechSynthesis' in window)) return;
        window.speechSynthesis.cancel();
        const cfg = AGENTS[agKey || currentAgent] || AGENTS.jarvis;
        const u = new SpeechSynthesisUtterance(t);
        const chosen = pickVoiceForAgent(agKey || currentAgent);
        if (chosen) u.voice = chosen;
        u.lang = (chosen && chosen.lang) ? chosen.lang : 'es-ES';
        const shifts = [0, 0.08, -0.08];
        const shift = shifts[timbreOffset % shifts.length];
        u.pitch = Math.max(0.5, Math.min(1.6, cfg.pitch + shift));
        u.rate = Math.max(0.7, Math.min(1.35, cfg.rate));
        window.speechSynthesis.speak(u);
      }

      function updateClockAndKillzone() {
        const now = new Date();
        const h = now.getUTCHours();
        const m = String(now.getUTCMinutes()).padStart(2, '0');
        const s = String(now.getUTCSeconds()).padStart(2, '0');
        const hh = String(h).padStart(2, '0');
        const kz = document.getElementById('killzone-badge');
        const live = document.getElementById('live-feed-badge');
        if (live) live.textContent = '● LIVE ' + hh + ':' + m + ':' + s + ' UTC';
        if (kz) {
          if (h >= 7 && h < 11) {
            kz.textContent = 'KILLZONE LONDRES · ' + hh + ':' + m;
            kz.className = 'text-[9px] px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-400/60 text-emerald-300 font-bold';
          } else if (h >= 12 && h < 16) {
            kz.textContent = 'KILLZONE NY · ' + hh + ':' + m;
            kz.className = 'text-[9px] px-2 py-0.5 rounded bg-amber-500/20 border border-amber-400/60 text-amber-300 font-bold';
          } else {
            kz.textContent = 'FUERA KILLZONE · ' + hh + ':' + m;
            kz.className = 'text-[9px] px-2 py-0.5 rounded bg-slate-800 text-slate-300 font-bold';
          }
        }
      }

      function updateTicker() {
        const el = document.getElementById('live-ticker');
        if (!el || !appData || !Array.isArray(appData.assets)) return;
        const items = appData.assets.map(function (a) {
          const chg = safeNum(a.chg_day, 0);
          const cls = chg >= 0 ? 'text-emerald-400' : 'text-red-400';
          const sign = chg >= 0 ? '+' : '';
          const sw = (a.swing_potential && a.swing_potential.active) ? ' <span class="text-indigo-300 font-bold">🌊SWING</span>' : '';
          return '<span class="inline-flex items-center gap-1.5">● <strong class="text-white">' + a.symbol + '</strong> <span class="text-amber-300">' + a.price + '</span> <span class="' + cls + '">' + sign + chg.toFixed(2) + '%</span>' + sw + '</span>';
        }).join('<span class="text-slate-600">|</span>');
        el.innerHTML = items + '<span class="text-slate-600">|</span>' + items;
      }

      async function loadData() {
        const syncLbl = document.getElementById('sync-label');
        const urls = [
          './data.json?t=' + Date.now(),
          'https://raw.githubusercontent.com/bab9618-hash/ultra/principal/data.json?t=' + Date.now()
        ];
        for (let i = 0; i < urls.length; i++) {
          try {
            const res = await fetch(urls[i], { cache: 'no-store' });
            if (!res.ok) continue;
            const json = await res.json();
            if (json && Array.isArray(json.assets) && json.assets.length > 0) {
              appData = json;
              if (syncLbl) syncLbl.textContent = 'ESTRUCTURA: ' + (json.last_updated || 'ACTUALIZADO');
              renderAll();
              return;
            }
          } catch (err) {}
        }
        if (syncLbl) syncLbl.textContent = 'Sin conexión a data.json · Reintentando...';
      }

      async function refreshLivePrices() {
        if (!appData || !Array.isArray(appData.assets)) return;
        try {
          const res = await fetch('https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT');
          if (res.ok) {
            const d = await res.json();
            const btc = appData.assets.find(function (x) { return x.symbol === 'BTCUSD'; });
            if (btc && d.price) {
              btc.price = Number(parseFloat(d.price).toFixed(2));
              updateTicker();
            }
          }
        } catch (e) {}
      }

      function renderAll() {
        if (!appData) return;
        updateTicker();
        renderJarvisPanel();
        renderDayTradingPanel();
        renderStreaksPanel();
        renderUltronSelector();
        renderUltronMetrics();
        renderFridayLessons();
        renderVisionPanel();

        const fp = appData.focus_pick && appData.focus_pick.primary;
        const b = appData.brief || {};
        const st = appData.streaks || { wins: 0, losses: 0, win_rate: 0 };
        const cf = document.getElementById('core-focus-mini');
        const cs = document.getElementById('core-streaks-mini');
        const cm = document.getElementById('core-macro-mini');
        if (cf) cf.textContent = fp ? ('FOCO #1: ' + fp.symbol + ' (' + fp.dir_label + ' · ' + fp.probability + '%)') : 'FOCO #1: ESCANEANDO';
        if (cs) cs.textContent = 'RACHAS: ' + (st.wins || 0) + 'W / ' + (st.losses || 0) + 'L (' + (st.win_rate || 0) + '%)';
        if (cm) cm.textContent = 'DXY ' + (b.dxy || '--') + ' · US10Y ' + (b.us10y || '--') + '%';
        selectAgent(currentAgent, false);
      }

      function openChartFor(sym) {
        selectedSymbol = sym;
        if (!isPanelMode) togglePanelMode();
        switchPanelTab('ultron');
        renderUltronSelector();
        renderUltronMetrics();
        drawUltronChart();
      }

      function renderJarvisPanel() {
        if (!appData) return;
        const fpCard = document.getElementById('pj-focus-card');
        const fp = appData.focus_pick && appData.focus_pick.primary;
        if (fp && fpCard) {
          fpCard.classList.remove('hidden');
          const fullAsset = appData.assets.find(function (x) { return x.symbol === fp.symbol; });
          const d = fullAsset ? getDistUnits(fullAsset) : { units: '--', label: 'pips' };
          fpCard.innerHTML =
            '<div class="flex flex-wrap items-center justify-between gap-2">' +
              '<div class="flex flex-wrap items-center gap-2">' +
                '<span class="px-2 py-0.5 rounded bg-amber-400 text-black font-bold text-[11px]">🎯 FOCO PRINCIPAL #1 (SWING FIRST)</span>' +
                '<span class="font-hud font-black text-lg text-white">' + fp.symbol + '</span>' +
                '<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/50 text-xs font-bold">' + fp.signal_tag + '</span>' +
                '<span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-xs font-bold">' + fp.probability + '% PROB</span>' +
              '</div>' +
              '<button type="button" data-chart="' + fp.symbol + '" class="px-3 py-1.5 rounded-lg bg-amber-400 text-black font-bold text-xs">ABRIR GRÁFICO ▸</button>' +
            '</div>' +
            '<p class="text-xs text-slate-300">' + (fullAsset ? fullAsset.macro_reason : '') + ' · A ' + d.units + ' ' + d.label + ' de entrada.</p>' +
            '<div class="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs pt-1">' +
              '<div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[10px] text-sky-400">ENTRADA</div><div class="font-bold text-white">' + fp.entry + '</div></div>' +
              '<div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[10px] text-red-400">STOP ESTRUCTURAL</div><div class="font-bold text-red-400">' + fp.sl + '</div></div>' +
              '<div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[10px] text-indigo-300">GATILLO BE (+1R)</div><div class="font-bold text-indigo-300">' + (fullAsset && fullAsset.setup ? fullAsset.setup.be : '--') + '</div></div>' +
              '<div class="bg-[#050811] border border-slate-800 rounded p-2"><div class="text-[10px] text-emerald-400">TP1 PARCIAL</div><div class="font-bold text-emerald-400">' + fp.tp1 + '</div></div>' +
            '</div>';
        }

        const grid = document.getElementById('panel-jarvis-grid');
        if (!grid) return;
        const list = (appData.assets || []).filter(function (a) {
          if (pairSearch && a.symbol.indexOf(pairSearch) === -1) return false;
          if (currentFilter === 'ALIGNED') return a.confluence && a.confluence.alignment === 'ALIGNED';
          if (currentFilter === 'VALID_OB') return a.has_valid_ob;
          if (currentFilter === 'SWING') return a.swing_potential && a.swing_potential.active;
          if (currentFilter === 'SAFE') return a.is_safe_entry;
          if (currentFilter === 'WAIT') return !a.has_valid_ob;
          if (currentFilter === 'NEWS') return a.news_warning && a.news_warning.active;
          return true;
        });

        grid.innerHTML = list.map(function (a) {
          const isBuy = a.setup && a.setup.direction === 'BUY';
          const isWait = !a.has_valid_ob;
          const d = getDistUnits(a);
          const al = a.confluence && a.confluence.alignment;
          const badgeVanJuntos = al === 'ALIGNED'
            ? '<span class="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-500/50 text-emerald-300 text-[10px] font-bold">✔ VAN JUNTOS</span>'
            : (al === 'OPPOSED'
              ? '<span class="px-2 py-0.5 rounded bg-red-500/20 border border-red-500/50 text-red-300 text-[10px] font-bold">⛔ CONTRA MACRO</span>'
              : '<span class="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px]">● NEUTRAL</span>');
          const badgeVerdict = isWait
            ? '<span class="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-[10px] font-bold">⏳ ESPERAR</span>'
            : (a.is_safe_entry
              ? '<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px] font-bold">✔ ' + a.confluence.verdict_title + '</span>'
              : '<span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-bold">⚠️ ' + a.confluence.verdict_title + '</span>');
          const badgeSw = (a.swing_potential && a.swing_potential.active)
            ? '<span class="px-2 py-0.5 rounded bg-indigo-500/25 border border-indigo-400/60 text-indigo-200 text-[10px] font-bold">🌊 SWING</span>'
            : '';
          const whyOpen = !!openWhyMap[a.symbol];

          return '<div class="hud-panel rounded-xl p-3.5 space-y-2.5 border ' + (isWait ? 'border-slate-800/80 opacity-90' : ((a.swing_potential && a.swing_potential.active) ? 'border-indigo-400/70' : 'border-slate-700')) + '">' +
            '<div class="flex flex-wrap items-center justify-between gap-2">' +
              '<div class="flex flex-wrap items-center gap-1.5">' +
                '<strong class="font-hud text-sm text-white">' + a.symbol + '</strong>' +
                '<span class="text-xs font-bold text-amber-300">' + a.price + '</span>' +
                '<span class="text-xs font-bold text-cyan-300">' + a.win_prob + '%</span>' +
                badgeSw +
              '</div>' +
              '<div class="flex items-center gap-1.5">' +
                '<button type="button" data-why="' + a.symbol + '" class="px-2 py-1 rounded bg-[#090d16] border border-slate-700 hover:border-sky-400 text-[10px] text-sky-300 font-bold">¿Por qué? ' + (whyOpen ? '▴' : '▾') + '</button>' +
                '<button type="button" data-chart="' + a.symbol + '" class="px-2.5 py-1 rounded bg-[#090d16] border border-slate-700 hover:border-amber-400 text-[11px] text-slate-200 font-bold">Gráfico ▸</button>' +
              '</div>' +
            '</div>' +
            '<div class="flex flex-wrap items-center justify-between gap-2 text-[11px]">' +
              '<div class="text-[11px]">' + getAssetStrengthHtml(a) + '</div>' +
              badgeVanJuntos +
            '</div>' +
            '<div class="flex flex-wrap items-center justify-between gap-2 text-[11px]">' +
              '<span class="font-bold ' + (isWait ? 'text-slate-400' : (isBuy ? 'text-emerald-400' : 'text-red-400')) + '">' + (a.setup && a.setup.signal_tag) + '</span>' +
              badgeVerdict +
            '</div>' +
            (isWait
              ? '<div class="bg-[#050811] p-2.5 rounded-lg border border-slate-800/80 text-[11px] text-slate-300 leading-relaxed">' + buildFullWhyExplanation(a) + '</div>'
              : '<div class="grid grid-cols-4 gap-1.5 text-[10px] bg-[#050811] p-2 rounded-lg border border-slate-800/80">' +
                  '<div><span class="text-slate-400">ENTRADA</span><div class="text-white font-bold">' + a.setup.entry + '</div></div>' +
                  '<div><span class="text-slate-400">STOP</span><div class="text-red-400 font-bold">' + a.setup.sl + '</div></div>' +
                  '<div><span class="text-slate-400">TP1</span><div class="text-emerald-400 font-bold">' + a.setup.tp1 + '</div></div>' +
                  '<div><span class="text-slate-400">SWING TP</span><div class="text-indigo-300 font-bold">' + a.setup.tp2 + '</div></div>' +
                '</div>') +
            (whyOpen
              ? '<div class="bg-[#050811] border border-sky-500/40 rounded-lg p-3 text-[11px] text-slate-200 leading-relaxed space-y-1"><div class="font-bold text-sky-300">Análisis detallado de ' + a.symbol + ':</div><div>' + buildFullWhyExplanation(a) + '</div></div>'
              : '') +
            '<div class="text-[11px] text-slate-400 flex flex-wrap justify-between gap-1">' +
              '<span>1D: <strong class="text-slate-200">' + a.tf_bias.daily + '</strong> · 4H: <strong class="text-slate-200">' + a.tf_bias.h4 + '</strong> · 1H: <strong class="text-slate-200">' + a.tf_bias.h1 + '</strong></span>' +
              '<span>' + (isWait ? ('EQ-50%: ' + a.liquidity.eq50) : ('A ' + d.units + ' ' + d.label)) + '</span>' +
            '</div>' +
          '</div>';
        }).join('') || '<div class="text-slate-400 text-xs col-span-2 text-center py-6">Ningún activo coincide con el filtro actual.</div>';
      }

      function renderDayTradingPanel() {
        if (!appData) return;
        const dtList = (appData.assets || []).filter(function (a) { return a.has_valid_ob; });
        const badge = document.getElementById('daytrading-count-badge');
        const grid = document.getElementById('panel-daytrading-grid');
        if (badge) badge.textContent = dtList.length + ' OPORTUNIDADES VÁLIDAS';
        if (!grid) return;
        grid.innerHTML = dtList.map(function (a) {
          const d = getDistUnits(a);
          const r = getRiskUnits(a);
          const isBuy = a.setup.direction === 'BUY';
          return '<div class="bg-[#050811] border border-cyan-500/40 rounded-xl p-3 space-y-2">' +
            '<div class="flex items-center justify-between">' +
              '<div><strong class="font-hud text-sm text-white">' + a.symbol + '</strong> <span class="text-amber-300 font-bold ml-1">' + a.price + '</span></div>' +
              '<button type="button" data-chart="' + a.symbol + '" class="px-2.5 py-1 rounded bg-cyan-500/20 border border-cyan-400/50 text-cyan-200 font-bold">Ver 1H ▸</button>' +
            '</div>' +
            '<div class="flex flex-wrap items-center justify-between gap-1">' +
              '<span class="font-bold ' + (isBuy ? 'text-emerald-400' : 'text-red-400') + '">' + a.setup.signal_tag + '</span>' +
              '<span class="text-slate-300">A <strong>' + d.units + ' ' + d.label + '</strong> (SL: ' + r.sl + ' ' + r.label + ')</span>' +
            '</div>' +
            '<div class="grid grid-cols-3 gap-1.5 text-[10px] bg-[#03050a] p-2 rounded border border-slate-800">' +
              '<div><span class="text-slate-400">ENTRADA</span><div class="text-white font-bold">' + a.setup.entry + '</div></div>' +
              '<div><span class="text-slate-400">STOP</span><div class="text-red-400 font-bold">' + a.setup.sl + '</div></div>' +
              '<div><span class="text-slate-400">TP1 INTRADÍA</span><div class="text-emerald-400 font-bold">' + a.setup.tp1 + '</div></div>' +
            '</div>' +
          '</div>';
        }).join('') || '<div class="text-slate-400 col-span-2 text-center py-6">Sin retrocesos intradía válidos en zona EQ-50% ahora mismo.</div>';
      }

      function renderStreaksPanel() {
        if (!appData) return;
        const st = appData.streaks || { wins: 0, losses: 0, skipped_no_entry: 0, win_rate: 0, current_streak: 0, streak_type: 'NONE', best_win_streak: 0, week_id: '', reset_at: '', records: [] };
        const sub = document.getElementById('streaks-week-subtitle');
        const topB = document.getElementById('streaks-badge-top');
        if (sub && st.week_id) sub.textContent = 'Semana activa: ' + st.week_id + ' · Reinicio automático cada domingo 08:00 AM (UTC-4).';
        if (topB) {
          topB.textContent = st.current_streak > 0
            ? ('RACHA ACTUAL: ' + st.current_streak + ' ' + (st.streak_type === 'WIN' ? 'GANADAS' : 'PERDIDAS'))
            : 'RACHA ACTUAL: 0';
        }
        document.getElementById('st-wins').textContent = st.wins || 0;
        document.getElementById('st-losses').textContent = st.losses || 0;
        document.getElementById('st-winrate').textContent = (st.win_rate || 0) + '%';
        document.getElementById('st-best').textContent = st.best_win_streak || 0;
        document.getElementById('st-skipped').textContent = st.skipped_no_entry || 0;

        const listEl = document.getElementById('streaks-records-list');
        if (!listEl) return;
        const recs = (st.records || []).filter(function (r) {
          if (streakFilter === 'ALL') return true;
          return r.outcome === streakFilter;
        });

        listEl.innerHTML = recs.map(function (r) {
          const isWin = r.outcome === 'WIN';
          const isLoss = r.outcome === 'LOSS';
          const borderCls = isWin ? 'border-emerald-500/50' : (isLoss ? 'border-red-500/50' : 'border-slate-700');
          const badgeCls = isWin ? 'bg-emerald-500/20 text-emerald-300' : (isLoss ? 'bg-red-500/20 text-red-300' : 'bg-slate-800 text-slate-300');
          return '<div class="bg-[#050811] border ' + borderCls + ' rounded-xl p-3 flex flex-wrap items-center justify-between gap-2">' +
            '<div class="space-y-0.5">' +
              '<div class="flex flex-wrap items-center gap-2">' +
                '<strong class="font-hud text-sm text-white">' + r.symbol + '</strong>' +
                '<span class="px-2 py-0.5 rounded text-[10px] font-bold ' + badgeCls + '">' + (r.status_label || r.outcome) + '</span>' +
                '<span class="text-[11px] text-slate-400">' + (r.signal_tag || '') + '</span>' +
              '</div>' +
              '<div class="text-[11px] text-slate-300">Entrada: <strong>' + r.entry + '</strong> · SL: <strong class="text-red-300">' + r.sl + '</strong> · TP1: <strong class="text-emerald-300">' + r.tp1 + '</strong></div>' +
            '</div>' +
            '<div class="text-[10px] text-slate-400">' + (r.date || '') + '</div>' +
          '</div>';
        }).join('') || '<div class="text-slate-400 text-center py-6">Aún no hay operaciones cerradas en este filtro durante la semana activa.</div>';
      }

      function renderVisionPanel() {
        if (!appData) return;
        const b = appData.brief || {};
        const hl = document.getElementById('pv-headline');
        const nar = document.getElementById('pv-narrative');
        if (hl) hl.textContent = b.headline || 'Radar Macro LATICCE';
        if (nar) nar.textContent = b.summary || '';

        const wsEl = document.getElementById('pv-wallstreet');
        if (wsEl) {
          const idxSyms = ['US30', 'USTEC', 'US500'];
          const idxAssets = (appData.assets || []).filter(function (a) { return idxSyms.indexOf(a.symbol) !== -1; });
          wsEl.innerHTML = idxAssets.map(function (w) {
            const pos = safeNum(w.chg_day, 0) >= 0;
            return '<div class="bg-[#050811] border border-slate-800 rounded-xl p-3">' +
              '<div class="text-[10px] text-slate-400">' + w.symbol + '</div>' +
              '<div class="font-hud font-bold text-sm text-white mt-0.5">' + w.price + '</div>' +
              '<div class="text-xs font-bold ' + (pos ? 'text-emerald-400' : 'text-red-400') + '">' + (pos ? '+' : '') + w.chg_day + '% · ' + w.chart_bias + '</div>' +
            '</div>';
          }).join('') || '<div class="text-slate-400">Datos de índices en actualización.</div>';
        }

        const qEl = document.getElementById('pv-quadrant');
        if (qEl) {
          const raw = (appData.currency_strength && appData.currency_strength.scores) || {};
          const lbls = (appData.currency_strength && appData.currency_strength.labels) || {};
          qEl.innerHTML = Object.keys(lbls).map(function (ccy) {
            const st = lbls[ccy];
            const val = safeNum(raw[ccy], 0);
            const cls = st === 'FUERTE' ? 'border-emerald-500/60 text-emerald-300' : (st === 'DEBIL' ? 'border-red-500/60 text-red-300' : 'border-slate-800 text-slate-300');
            return '<div class="bg-[#050811] border ' + cls + ' rounded-xl p-2.5 text-center">' +
              '<div class="font-hud font-bold text-sm text-white">' + ccy + '</div>' +
              '<div class="font-bold text-[11px] mt-0.5">' + st + '</div>' +
              '<div class="text-[10px] text-slate-400">' + (val >= 0 ? '+' : '') + val.toFixed(2) + '</div>' +
            '</div>';
          }).join('');
        }

        const banksEl = document.getElementById('pv-banks');
        if (banksEl) {
          banksEl.innerHTML = BANKS_INFO.map(function (bk) {
            const cls = bk.bias === 'BULLISH' ? 'text-emerald-400' : (bk.bias === 'BEARISH' ? 'text-red-400' : 'text-slate-300');
            return '<div class="bg-[#050811] border border-slate-800 rounded-xl p-3 space-y-1">' +
              '<div class="flex items-center justify-between"><strong class="text-white">' + bk.bank + '</strong><span class="font-bold ' + cls + '">' + bk.stance + '</span></div>' +
              '<p class="text-slate-400 text-[11px]">' + bk.detail + '</p>' +
            '</div>';
          }).join('');
        }

        const ratesEl = document.getElementById('pv-rates');
        if (ratesEl) {
          ratesEl.innerHTML =
            '<div class="bg-[#050811] border border-sky-500/40 rounded-xl p-3.5 space-y-1"><div class="text-[10px] text-sky-400 font-bold">ÍNDICE DEL DÓLAR (DXY)</div><div class="font-hud text-xl font-black text-white">' + (b.dxy || '--') + '</div></div>' +
            '<div class="bg-[#050811] border border-amber-500/40 rounded-xl p-3.5 space-y-1"><div class="text-[10px] text-amber-400 font-bold">BONO TESORO EE.UU. 10 AÑOS (US10Y)</div><div class="font-hud text-xl font-black text-white">' + (b.us10y || '--') + '%</div></div>';
        }

        const calEl = document.getElementById('pv-calendar');
        if (calEl) {
          calEl.innerHTML = (appData.calendar || []).map(function (ev) {
            return '<div class="bg-[#050811] border border-orange-500/50 rounded-lg p-2.5 flex items-center justify-between gap-2">' +
              '<div><span class="px-1.5 py-0.5 rounded bg-slate-800 text-amber-300 font-bold text-[10px]">' + ev.currency + '</span><span class="text-slate-200 ml-1.5">' + ev.title + '</span></div>' +
              '<span class="text-[10px] text-slate-400 shrink-0">' + ev.time + '</span>' +
            '</div>';
          }).join('') || '<div class="text-slate-400 col-span-2">Sin noticias de alto impacto programadas hoy.</div>';
        }

        const newsEl = document.getElementById('pv-news');
        if (newsEl) {
          newsEl.innerHTML = (appData.news || []).map(function (n) {
            return '<div class="bg-[#050811] border border-slate-800 rounded-xl p-3 space-y-1.5">' +
              '<div class="flex items-center justify-between"><span class="px-2 py-0.5 rounded bg-sky-500/15 text-sky-300 text-[10px] font-bold">' + (n.source || 'Mercado') + '</span><span class="text-[10px] text-slate-400">' + (n.time || '') + '</span></div>' +
              '<a href="' + n.link + '" target="_blank" rel="noopener" class="block font-bold text-white hover:text-sky-300 leading-snug">' + n.title + '</a>' +
              (n.plain_es ? '<p class="text-[11px] text-emerald-300/90 bg-emerald-950/30 border border-emerald-500/30 rounded p-2">💡 ' + n.plain_es + '</p>' : '') +
            '</div>';
          }).join('') || '<div class="text-slate-400">Sin titulares recientes.</div>';
        }
      }

      function renderUltronSelector() {
        const sel = document.getElementById('panel-ultron-selector');
        if (!sel || !appData) return;
        sel.innerHTML = (appData.assets || []).map(function (a) {
          const on = a.symbol === selectedSymbol;
          return '<button type="button" data-chart="' + a.symbol + '" class="px-2 py-1.5 rounded text-[11px] font-bold ' + (on ? 'bg-red-500 text-white' : 'bg-[#050811] border border-slate-800 text-slate-300') + '">' + a.symbol + '</button>';
        }).join('');
      }

      function renderUltronMetrics() {
        if (!appData) return;
        const a = appData.assets.find(function (x) { return x.symbol === selectedSymbol; }) || appData.assets[0];
        if (!a) return;
        selectedSymbol = a.symbol;
        const isWait = !a.has_valid_ob;
        const d = getDistUnits(a);
        const r = getRiskUnits(a);

        document.getElementById('pu-sym').textContent = a.symbol;
        document.getElementById('pu-price').textContent = a.price;
        document.getElementById('pu-status').textContent = a.confluence.verdict_title;
        document.getElementById('pu-tf-w').textContent = a.tf_bias.weekly;
        document.getElementById('pu-tf-d').textContent = a.tf_bias.daily;
        document.getElementById('pu-tf-4h').textContent = a.tf_bias.h4;
        document.getElementById('pu-atr').textContent = a.volatility.atr_units + ' ' + d.label;
        document.getElementById('pu-r20').textContent = a.volatility.range20_units + ' ' + d.label;

        const wb = document.getElementById('pu-wait-banner');
        const lvGrid = document.getElementById('pu-levels-grid');
        if (wb) {
          wb.classList.toggle('hidden', !isWait);
          wb.textContent = isWait ? ('⏳ GRÁFICO LIMPIO (ESPERAR): ' + a.macro_reason) : '';
        }
        if (lvGrid) lvGrid.classList.toggle('hidden', isWait);

        if (!isWait) {
          document.getElementById('pu-entry').textContent = a.setup.entry;
          document.getElementById('pu-dist').textContent = 'A ' + d.units + ' ' + d.label;
          document.getElementById('pu-sl').textContent = a.setup.sl;
          document.getElementById('pu-sl-pips').textContent = r.sl + ' ' + r.label;
          document.getElementById('pu-be').textContent = a.setup.be;
          document.getElementById('pu-tp1').textContent = a.setup.tp1;
          document.getElementById('pu-tp1-pips').textContent = '+' + r.tp1 + ' ' + r.label;
          document.getElementById('pu-tp2').textContent = a.setup.tp2;
        }

        const nb = document.getElementById('pu-news-banner');
        if (nb) {
          const nw = a.news_warning && a.news_warning.active;
          nb.classList.toggle('hidden', !nw);
          nb.textContent = nw ? ('⚠️ NOTICIA HOY (' + a.news_warning.currencies + '): ' + a.news_warning.events.join(' · ')) : '';
        }
        const sb = document.getElementById('pu-swing-banner');
        if (sb) {
          const sw = a.swing_potential && a.swing_potential.active;
          sb.classList.toggle('hidden', !sw);
          sb.textContent = sw ? ('🌊 ' + a.swing_potential.plan) : '';
        }
      }

      function drawUltronChart() {
        const canvas = document.getElementById('ultron-canvas');
        if (!canvas || !appData) return;
        const a = appData.assets.find(function (x) { return x.symbol === selectedSymbol; }) || appData.assets[0];
        if (!a) return;
        const candles = (a.candles && a.candles[chartTF]) || [];
        const ctx = canvas.getContext('2d');
        const W = canvas.width = canvas.clientWidth || 640;
        const H = canvas.height = 360;
        ctx.fillStyle = '#030509';
        ctx.fillRect(0, 0, W, H);
        if (!candles.length) return;

        const isWait = !a.has_valid_ob;
        const extraLevels = isWait
          ? [a.price, a.liquidity.bsl, a.liquidity.ssl, a.liquidity.eq50]
          : [a.price, a.setup.entry, a.setup.sl, a.setup.be, a.setup.tp1, a.setup.tp2, a.liquidity.bsl, a.liquidity.ssl];
        const validLevels = extraLevels.filter(function (v) { return typeof v === 'number'; });

        let hi = Math.max.apply(null, candles.map(function (c) { return c.h; }).concat(validLevels));
        let lo = Math.min.apply(null, candles.map(function (c) { return c.l; }).concat(validLevels));
        const pad = (hi - lo) * 0.1 || 1;
        hi += pad; lo -= pad;
        const padR = 72, padL = 12, padT = 18, padB = 18;
        const yOf = function (p) { return padT + ((hi - p) / (hi - lo)) * (H - padT - padB); };
        const cw = (W - padL - padR) / candles.length;

        if (!isWait && a.ob_high && a.ob_low) {
          const y1 = yOf(a.ob_high), y2 = yOf(a.ob_low);
          ctx.fillStyle = a.setup.direction === 'BUY' ? 'rgba(16,185,129,0.16)' : 'rgba(239,68,68,0.16)';
          ctx.fillRect(padL, Math.min(y1, y2), W - padL - padR, Math.max(5, Math.abs(y2 - y1)));
        }

        candles.forEach(function (c, i) {
          const x = padL + i * cw + cw * 0.5;
          const up = c.c >= c.o;
          ctx.strokeStyle = up ? '#10b981' : '#ef4444';
          ctx.fillStyle = up ? '#10b981' : '#ef4444';
          ctx.beginPath(); ctx.moveTo(x, yOf(c.h)); ctx.lineTo(x, yOf(c.l)); ctx.stroke();
          const top = yOf(Math.max(c.o, c.c)), bot = yOf(Math.min(c.o, c.c));
          ctx.fillRect(x - cw * 0.3, top, Math.max(2, cw * 0.6), Math.max(2, bot - top));
        });

        const drawLine = function (val, col, lbl, solid) {
          if (typeof val !== 'number') return;
          const y = yOf(val);
          ctx.strokeStyle = col;
          ctx.setLineDash(solid ? [] : [4, 4]);
          ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = col; ctx.font = 'bold 9px JetBrains Mono';
          ctx.fillText(lbl + ' ' + val, W - padR + 4, y + 3);
        };

        drawLine(a.liquidity.bsl, '#fb7185', 'BSL', false);
        drawLine(a.liquidity.ssl, '#2dd4bf', 'SSL', false);
        drawLine(a.price, '#fbbf24', 'ACT', true);

        if (isWait) {
          drawLine(a.liquidity.eq50, '#94a3b8', 'EQ50', false);
        } else {
          drawLine(a.setup.entry, '#38bdf8', 'ENT', true);
          drawLine(a.setup.sl, '#ef4444', 'SL', true);
          drawLine(a.setup.be, '#818cf8', 'BE', false);
          drawLine(a.setup.tp1, '#34d399', 'TP1', true);
          drawLine(a.setup.tp2, '#10b981', 'SWG', false);
        }
      }

      function renderFridayLessons() {
        const box = document.getElementById('panel-lessons-list');
        const pct = document.getElementById('panel-course-pct');
        if (pct) pct.textContent = Math.round((completedLessons.length / LESSONS.length) * 100) + '% COMPLETADO';
        if (!box) return;
        box.innerHTML = LESSONS.map(function (l, idx) {
          const done = completedLessons.indexOf(idx) !== -1;
          return '<div data-lesson="' + idx + '" class="cursor-pointer bg-[#050811] border ' + (done ? 'border-purple-400/70' : 'border-slate-800') + ' rounded-xl p-3 space-y-1">' +
            '<div class="flex items-center justify-between"><strong class="text-white">' + l.t + '</strong><span class="text-xs font-bold ' + (done ? 'text-emerald-400' : 'text-slate-500') + '">' + (done ? '✔ VISTO' : '○ ESTUDIAR') + '</span></div>' +
            '<p class="text-slate-400 text-[11px]">' + l.d + '</p>' +
            '<p class="text-purple-300 text-[10px] font-bold">' + l.r + '</p>' +
          '</div>';
        }).join('');
      }

      function getJournalMetrics() {
        let wins = 0, pnl = 0;
        trades.forEach(function (t) {
          if (t.res === 'WIN') { wins++; pnl += 2.5; }
          else if (t.res === 'LOSS') { pnl -= 1; }
        });
        const rate = trades.length ? Math.round((wins / trades.length) * 100) : 0;
        return { winRate: rate, pnlR: (pnl >= 0 ? '+' : '') + pnl.toFixed(1) + 'R' };
      }

      function renderTrades() {
        const h = getJournalMetrics();
        const badge = document.getElementById('homer-stats-badge');
        const list = document.getElementById('journal-list');
        if (badge) badge.textContent = 'BITÁCORA: ' + h.winRate + '% (' + h.pnlR + ')';
        if (!list) return;
        if (!trades.length) {
          list.innerHTML = '<div class="text-slate-500 text-center py-3">Sin anotaciones personales aún.</div>';
          return;
        }
        list.innerHTML = trades.map(function (t, i) {
          return '<div class="bg-[#050811] border border-slate-800 rounded p-2.5 flex items-center justify-between">' +
            '<div><strong class="text-white">' + t.pair + ' · ' + t.dir + '</strong> <span class="' + (t.res === 'WIN' ? 'text-emerald-400' : (t.res === 'LOSS' ? 'text-red-400' : 'text-amber-300')) + ' font-bold">[' + t.res + ']</span> <span class="text-slate-400">- ' + t.note + '</span>' + (t.date ? ' <span class="text-[10px] text-slate-500">(' + t.date + ')</span>' : '') + '</div>' +
            '<button type="button" data-del-trade="' + i + '" class="text-red-400 px-2 py-1 font-bold">✕</button>' +
          '</div>';
        }).join('');
      }

      function updateCloudBadge() {
        const b = document.getElementById('sync-status-badge');
        const info = document.getElementById('cloud-token-info');
        if (b) b.textContent = ghToken ? 'NUBE ACTIVA' : 'LOCAL';
        if (info) info.textContent = ghToken ? 'Sincronizado con bab9618-hash/ultra' : 'Pulsa VINCULAR NUBE para sincronizar journal.json';
      }

      async function loadCloudJournal() {
        try { localStorage.setItem('laticce_trades', JSON.stringify(trades)); } catch (e) {}
        renderTrades();
        if (!ghToken) return;
        try {
          const res = await fetch('https://api.github.com/repos/bab9618-hash/ultra/contents/journal.json?ref=principal&t=' + Date.now(), {
            headers: { Authorization: 'token ' + ghToken }
          });
          if (res.ok) {
            const d = await res.json();
            const parsed = decodeBase64Utf8(d.content);
            if (Array.isArray(parsed)) {
              trades = parsed;
              localStorage.setItem('laticce_trades', JSON.stringify(trades));
              renderTrades();
            }
          }
        } catch (e) {}
      }

      async function saveCloudJournal() {
        try { localStorage.setItem('laticce_trades', JSON.stringify(trades)); } catch (e) {}
        renderTrades();
        if (!ghToken) return;
        try {
          let sha = undefined;
          const getRes = await fetch('https://api.github.com/repos/bab9618-hash/ultra/contents/journal.json?ref=principal', {
            headers: { Authorization: 'token ' + ghToken }
          });
          if (getRes.ok) {
            const g = await getRes.json();
            sha = g.sha;
          }
          const contentB64 = btoa(unescape(encodeURIComponent(JSON.stringify(trades, null, 2))));
          await fetch('https://api.github.com/repos/bab9618-hash/ultra/contents/journal.json', {
            method: 'PUT',
            headers: { Authorization: 'token ' + ghToken, 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: 'Actualizar bitacora Karen', content: contentB64, branch: 'principal', sha: sha })
          });
        } catch (e) {}
      }

      document.addEventListener('click', function (ev) {
        const el = ev.target.closest('button, [data-lesson]');
        if (!el) return;

        const action = el.getAttribute('data-action');
        if (action === 'enter-boot') { hideBootScreen(); if (!appData) loadData(); return; }
        if (action === 'toggle-panel') { hideBootScreen(); togglePanelMode(); return; }
        if (action === 'open-module') { hideBootScreen(); if (!isPanelMode) togglePanelMode(); switchPanelTab((AGENTS[currentAgent] && AGENTS[currentAgent].tab) || 'jarvis'); return; }
        if (action === 'toggle-voice') {
          voiceOn = !voiceOn;
          el.textContent = voiceOn ? 'VOZ ON' : 'VOZ OFF';
          if (voiceOn) {
            const box = document.getElementById('agent-dialogue-box');
            speakText(box ? box.innerText : buildDetailedCharacterReply('resumen', currentAgent), currentAgent);
          } else if ('speechSynthesis' in window) {
            window.speechSynthesis.cancel();
          }
          return;
        }
        if (action === 'cycle-timbre') {
          timbreOffset = (timbreOffset + 1) % 3;
          const sample = 'Timbre calibrado para ' + ((AGENTS[currentAgent] && AGENTS[currentAgent].name.split('·')[0].trim()) || 'el agente') + '.';
          const box = document.getElementById('agent-dialogue-box');
          if (box) box.innerHTML = sample + '<span class="typing-cursor"></span>';
          speakText(sample, currentAgent);
          return;
        }
        if (action === 'stop-voice') { if ('speechSynthesis' in window) window.speechSynthesis.cancel(); return; }
        if (action === 'start-mic') {
          const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
          if (!SR) return;
          const rec = new SR();
          rec.lang = 'es-ES';
          rec.onresult = function (r) { const t = r.results[0][0].transcript; document.getElementById('cockpit-input').value = t; processChatText(t); };
          rec.start();
          return;
        }
        if (action === 'config-gemini') {
          const k = prompt('Clave API de Gemini (opcional; sin clave usa el motor analítico local en vivo):', geminiKey);
          if (k !== null) { geminiKey = k.trim(); localStorage.setItem('laticce_gemini_key', geminiKey); el.textContent = geminiKey ? '🧠 IA PRO' : '🧠 IA ON'; }
          return;
        }
        if (action === 'config-cloud') {
          const tk = prompt('GitHub Personal Access Token (permiso repo):', ghToken);
          if (tk !== null) { ghToken = tk.trim(); localStorage.setItem('laticce_gh_token', ghToken); updateCloudBadge(); if (ghToken) loadCloudJournal(); }
          return;
        }
        if (action === 'sync-cloud') { loadCloudJournal(); return; }
        if (action === 'clear-search') { pairSearch = ''; document.getElementById('pair-search-input').value = ''; el.classList.add('hidden'); renderJarvisPanel(); return; }

        const whySym = el.getAttribute('data-why');
        if (whySym) {
          openWhyMap[whySym] = !openWhyMap[whySym];
          renderJarvisPanel();
          return;
        }

        const ag = el.getAttribute('data-ag');
        if (ag) { hideBootScreen(); selectAgent(ag, true); return; }

        const tab = el.getAttribute('data-tab');
        if (tab) { switchPanelTab(tab); return; }

        const vtab = el.getAttribute('data-vtab');
        if (vtab) { setVisionSubTab(vtab); return; }

        const pf = el.getAttribute('data-pf');
        if (pf) {
          currentFilter = pf;
          document.querySelectorAll('.pf-btn').forEach(function (b) {
            const on = b.getAttribute('data-pf') === pf;
            b.className = on ? 'pf-btn px-2.5 py-1 rounded bg-amber-500 text-black font-bold' : 'pf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-slate-300';
          });
          renderJarvisPanel();
          return;
        }

        const sf = el.getAttribute('data-sf');
        if (sf) {
          streakFilter = sf;
          document.querySelectorAll('.sf-btn').forEach(function (b) {
            const on = b.getAttribute('data-sf') === sf;
            b.className = on ? 'sf-btn px-2.5 py-1 rounded bg-orange-500 text-black font-bold' : 'sf-btn px-2.5 py-1 rounded bg-[#0a0f1a] border border-slate-800 text-slate-300';
          });
          renderStreaksPanel();
          return;
        }

        const chartSym = el.getAttribute('data-chart');
        if (chartSym) { openChartFor(chartSym); return; }

        const tf = el.getAttribute('data-tf');
        if (tf) {
          chartTF = tf;
          document.querySelectorAll('.ctf').forEach(function (b) {
            const on = b.getAttribute('data-tf') === tf;
            b.className = on ? 'ctf px-2.5 py-1 rounded bg-red-500 text-white font-bold' : 'ctf px-2.5 py-1 rounded bg-[#090d16] border border-slate-800 text-slate-300';
          });
          drawUltronChart();
          return;
        }

        const quick = el.getAttribute('data-quick');
        if (quick) { handleQuickChip(quick); return; }

        const lessonIdx = el.getAttribute('data-lesson');
        if (lessonIdx !== null) {
          const idx = Number(lessonIdx);
          if (completedLessons.indexOf(idx) !== -1) completedLessons = completedLessons.filter(function (i) { return i !== idx; });
          else completedLessons.push(idx);
          localStorage.setItem('laticce_lessons', JSON.stringify(completedLessons));
          renderFridayLessons();
          return;
        }

        const delIdx = el.getAttribute('data-del-trade');
        if (delIdx !== null) {
          trades.splice(Number(delIdx), 1);
          saveCloudJournal();
        }
      });

      const searchInp = document.getElementById('pair-search-input');
      if (searchInp) {
        searchInp.addEventListener('input', function () {
          pairSearch = (this.value || '').trim().toUpperCase();
          const clr = document.getElementById('pair-search-clear');
          if (clr) clr.classList.toggle('hidden', !pairSearch);
          renderJarvisPanel();
        });
      }

      const cockpitForm = document.getElementById('cockpit-form');
      if (cockpitForm) {
        cockpitForm.addEventListener('submit', function (e) {
          e.preventDefault();
          const inp = document.getElementById('cockpit-input');
          const txt = (inp && inp.value || '').trim();
          if (!txt) return;
          inp.value = '';
          processChatText(txt);
        });
      }

      const journalForm = document.getElementById('journal-form');
      if (journalForm) {
        journalForm.addEventListener('submit', function (e) {
          e.preventDefault();
          const nowStr = new Date().toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
          trades.unshift({
            pair: document.getElementById('j-pair').value,
            dir: document.getElementById('j-dir').value,
            res: document.getElementById('j-res').value,
            note: document.getElementById('j-note').value,
            date: nowStr
          });
          e.target.reset();
          saveCloudJournal();
        });
      }

      if ('speechSynthesis' in window) {
        window.speechSynthesis.getVoices();
        window.speechSynthesis.onvoiceschanged = function () { window.speechSynthesis.getVoices(); };
      }

      if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('./sw.js?v=13.7').catch(function () {});
      }

      selectAgent('jarvis', false);
      renderTrades();
      updateCloudBadge();
      updateClockAndKillzone();
      setInterval(updateClockAndKillzone, 1000);
      loadCloudJournal();
      loadData();
      setInterval(refreshLivePrices, 5000);
      setInterval(loadCloudJournal, 15000);
      setInterval(loadData, 120000);
    })();
  </script>
</body>
</html>

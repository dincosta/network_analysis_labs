from flask import Flask, Response, render_template_string, stream_with_context, request
import subprocess
import sys
import os

app = Flask(__name__)

# ─── Regista aqui os teus labs ───────────────────────────────────────────────
LABS = [
    {
        "id": "lab1",
        "title": "Hands-On Lab 1",
        "description": "Análise de redes de comércio inter-setorial (CAE). "
                       "Construção e visualização de grafos dirigidos com NetworkX.",
        "file": "lab1.py",
        "tags": ["NetworkX", "Pandas", "Matplotlib"],
    },
    {
        "id": "lab2",
        "title": "Hands-On Lab 2",
        "description": "Rede de comércio doméstico entre setores CAE. "
                       "Agrega arestas, esparsa por avg_frac ≥ 0.05 e constrói "
                       "grafo não dirigido com métricas de densidade e grau médio.",
        "file": "lab2.py",
        "tags": ["NetworkX", "Pandas", "Matplotlib", "Undirected"],
    },
    # Adiciona novos labs aqui
]
# ─────────────────────────────────────────────────────────────────────────────

HTML = """
<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Network Analysis Labs</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg:       #0f1117;
    --surface:  #1a1d27;
    --surface2: #22263a;
    --border:   #2e3250;
    --accent:   #7c6af7;
    --accent2:  #4fc3f7;
    --text:     #e8eaf6;
    --muted:    #8892b0;
    --success:  #4caf87;
    --tag-bg:   #252a40;
    --radius:   12px;
  }

  html, body {
    height: 100%;
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', system-ui, sans-serif;
  }

  /* ── App shell: full-height flex column ── */
  .app {
    display: flex;
    flex-direction: column;
    height: 100dvh;          /* dynamic viewport height — respects mobile chrome */
    min-height: 0;
  }

  /* ── Header ── */
  header {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    gap: 1rem;
    padding: 1rem 1.25rem;
    border-bottom: 1px solid var(--border);
  }
  .logo {
    width: 38px; height: 38px;
    background: var(--accent);
    border-radius: 9px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px; flex-shrink: 0;
  }
  header h1 { font-size: 1.2rem; font-weight: 600; letter-spacing: -.3px; line-height: 1.2; }
  header p  { font-size: .78rem; color: var(--muted); margin-top: 2px; }

  /* ── Body: sidebar + console ── */
  .body {
    flex: 1;
    display: flex;
    min-height: 0;           /* critical: allows children to shrink below content size */
    overflow: hidden;
  }

  /* ── Sidebar ── */
  aside {
    width: 300px;
    flex-shrink: 0;
    border-right: 1px solid var(--border);
    overflow-y: auto;
    padding: 1.25rem .875rem;
  }
  aside h2 {
    font-size: .68rem;
    text-transform: uppercase;
    letter-spacing: 1.2px;
    color: var(--muted);
    margin-bottom: .875rem;
    padding: 0 .4rem;
  }

  /* ── Lab card ── */
  .lab-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: .875rem 1rem;
    margin-bottom: .625rem;
    cursor: pointer;
    transition: border-color .15s, background .15s;
    position: relative;
  }
  .lab-card:hover  { border-color: var(--accent); background: var(--surface2); }
  .lab-card.active { border-color: var(--accent); background: var(--surface2); }
  .lab-card.active::before {
    content: '';
    position: absolute;
    left: -1px; top: 18%; bottom: 18%;
    width: 3px;
    background: var(--accent);
    border-radius: 0 3px 3px 0;
  }
  .card-title {
    font-size: .9rem; font-weight: 600;
    margin-bottom: .35rem;
    display: flex; align-items: center; gap: .45rem;
  }
  .badge {
    font-size: .62rem;
    background: var(--accent); color: #fff;
    padding: 2px 6px; border-radius: 20px; font-weight: 500;
  }
  .card-desc {
    font-size: .77rem; color: var(--muted);
    line-height: 1.5; margin-bottom: .65rem;
  }
  .tags { display: flex; flex-wrap: wrap; gap: 4px; }
  .tag {
    font-size: .67rem;
    background: var(--tag-bg); color: var(--muted);
    border: 1px solid var(--border);
    padding: 2px 7px; border-radius: 20px;
  }

  /* ── Console panel ── */
  .console-panel {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    overflow: hidden;
  }

  .console-toolbar {
    flex-shrink: 0;
    display: flex;
    align-items: center;
    gap: .625rem;
    padding: .75rem 1.25rem;
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    flex-wrap: wrap;           /* wraps on very narrow screens */
  }
  .toolbar-title {
    font-size: .88rem; font-weight: 600;
    flex: 1; min-width: 100px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .file-pill {
    font-size: .72rem; color: var(--muted);
    font-family: monospace;
    background: var(--tag-bg);
    padding: 3px 8px; border-radius: 6px;
    white-space: nowrap;
  }
  .status-dot {
    width: 8px; height: 8px; border-radius: 50%;
    background: var(--border); flex-shrink: 0;
    transition: background .3s;
  }
  .status-dot.running { background: var(--accent2); box-shadow: 0 0 6px var(--accent2); }
  .status-dot.done    { background: var(--success); }
  .status-dot.error   { background: #ef5350; }

  .btn-clear {
    background: transparent; color: var(--muted);
    border: 1px solid var(--border);
    padding: .42rem .8rem; border-radius: 7px;
    font-size: .78rem; cursor: pointer;
    transition: color .15s, border-color .15s;
    white-space: nowrap;
  }
  .btn-clear:hover { color: var(--text); border-color: var(--muted); }

  .btn-run {
    background: var(--accent); color: #fff;
    border: none;
    padding: .42rem 1rem; border-radius: 7px;
    font-size: .82rem; font-weight: 600;
    cursor: pointer;
    display: flex; align-items: center; gap: .35rem;
    transition: opacity .15s; white-space: nowrap;
  }
  .btn-run:hover    { opacity: .85; }
  .btn-run:disabled { opacity: .4; cursor: not-allowed; }
  .spinner {
    display: none;
    width: 11px; height: 11px;
    border: 2px solid rgba(255,255,255,.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: spin .6s linear infinite;
  }
  .btn-run.running .spinner   { display: block; }
  .btn-run.running .run-icon  { display: none; }
  .btn-run.running .run-label { display: none; }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* ── Console output ── */
  .console-output {
    flex: 1;
    overflow-y: auto;
    padding: 1rem 1.25rem;
    background: #090c14;
    font-family: 'Cascadia Code', 'Fira Code', 'Consolas', monospace;
    font-size: .8rem; line-height: 1.7;
    color: #c9d1d9;
    word-break: break-word;
  }
  .line     { white-space: pre-wrap; }
  .line.err { color: #f97583; }
  .line.sys { color: var(--muted); font-style: italic; }
  .line.ok  { color: var(--success); }

  .placeholder {
    height: 100%;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    gap: .75rem; color: var(--muted);
  }
  .placeholder .icon { font-size: 2rem; opacity: .25; }
  .placeholder p { font-size: .85rem; }

  /* ── Mobile drawer toggle ── */
  .drawer-toggle {
    display: none;
    background: var(--surface2);
    border: 1px solid var(--border);
    color: var(--text);
    padding: .38rem .7rem;
    border-radius: 7px;
    font-size: .78rem;
    cursor: pointer;
    align-items: center; gap: .35rem;
    flex-shrink: 0;
  }

  /* ── Responsive breakpoints ── */
  @media (max-width: 700px) {
    /* Stack sidebar on top; collapse it by default */
    .body { flex-direction: column; }

    aside {
      width: 100%;
      border-right: none;
      border-bottom: 1px solid var(--border);
      max-height: 0;
      overflow: hidden;
      padding: 0;
      transition: max-height .25s ease, padding .25s;
    }
    aside.open {
      max-height: 60vh;
      padding: 1rem .875rem;
      overflow-y: auto;
    }

    .drawer-toggle { display: flex; }

    .console-panel { min-height: 0; flex: 1; }
  }

  @media (max-width: 400px) {
    header h1 { font-size: 1rem; }
    .console-toolbar { padding: .6rem .75rem; }
    .file-pill { display: none; }          /* hide filename on very small screens */
  }

  /* Scrollbar */
  ::-webkit-scrollbar       { width: 5px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
</style>
</head>
<body>
<div class="app">

  <header>
    <div class="logo">&#9638;</div>
    <div>
      <h1>Network Analysis Labs</h1>
      <p>Seleciona um lab e clica em Run para executar</p>
    </div>
  </header>

  <div class="body">

    <!-- ── Sidebar ── -->
    <aside id="sidebar">
      <h2>Hands-On Labs</h2>
      {% for lab in labs %}
      <div class="lab-card" id="card-{{ lab.id }}"
           onclick="selectLab('{{ lab.id }}','{{ lab.file }}','{{ lab.title }}')">
        <div class="card-title">
          {{ lab.title }}
          <span class="badge">#{{ loop.index }}</span>
        </div>
        <div class="card-desc">{{ lab.description }}</div>
        <div class="tags">
          {% for tag in lab.tags %}
          <span class="tag">{{ tag }}</span>
          {% endfor %}
        </div>
      </div>
      {% endfor %}
    </aside>

    <!-- ── Console ── -->
    <div class="console-panel">

      <div class="console-toolbar">
        <div class="status-dot" id="status-dot"></div>

        <!-- Mobile: toggle sidebar -->
        <button class="drawer-toggle" onclick="toggleSidebar()" id="drawer-btn">
          &#9776; Labs
        </button>

        <span class="toolbar-title" id="toolbar-title">Nenhum lab selecionado</span>
        <span class="file-pill" id="toolbar-file" style="display:none"></span>

        <button class="btn-clear" id="btn-clear" onclick="clearOutput()"
                style="display:none">Limpar</button>

        <button class="btn-run" id="btn-run" disabled onclick="runLab()">
          <span class="run-icon">&#9654;</span>
          <span class="run-label">Run</span>
          <span class="spinner"></span>
          <span class="running-text" style="display:none">A correr…</span>
        </button>
      </div>

      <div class="console-output" id="console-output">
        <div class="placeholder" id="placeholder">
          <div class="icon">&#11835;</div>
          <p>Seleciona um lab para começar</p>
        </div>
      </div>

    </div>
  </div>
</div>

<script>
  let currentFile = null;
  let currentReader = null;

  function toggleSidebar() {
    document.getElementById('sidebar').classList.toggle('open');
  }

  function selectLab(id, file, title) {
    document.querySelectorAll('.lab-card').forEach(c => c.classList.remove('active'));
    document.getElementById('card-' + id).classList.add('active');
    currentFile = file;
    document.getElementById('toolbar-title').textContent = title;
    const fp = document.getElementById('toolbar-file');
    fp.textContent = file; fp.style.display = '';
    document.getElementById('btn-clear').style.display = '';
    document.getElementById('btn-run').disabled = false;
    clearOutput(true);
    // Close sidebar on mobile after selection
    document.getElementById('sidebar').classList.remove('open');
  }

  function clearOutput(silent) {
    if (currentReader) { currentReader.cancel(); currentReader = null; }
    document.getElementById('console-output').innerHTML = '';
    if (!silent) appendLine('Consola limpa.', 'sys');
    setStatus('idle');
  }

  function appendLine(text, cls) {
    const ph = document.getElementById('placeholder');
    if (ph) ph.remove();
    const out = document.getElementById('console-output');
    const d = document.createElement('div');
    d.className = 'line' + (cls ? ' ' + cls : '');
    d.textContent = text;
    out.appendChild(d);
    out.scrollTop = out.scrollHeight;
  }

  function setStatus(state) {
    const dot = document.getElementById('status-dot');
    const btn = document.getElementById('btn-run');
    const rt  = btn.querySelector('.running-text');
    dot.className = 'status-dot' + (state !== 'idle' ? ' ' + state : '');
    if (state === 'running') {
      btn.classList.add('running'); btn.disabled = true; rt.style.display = '';
    } else {
      btn.classList.remove('running'); btn.disabled = !currentFile; rt.style.display = 'none';
    }
  }

  async function runLab() {
    if (!currentFile) return;
    clearOutput(true);
    setStatus('running');
    appendLine('$ python ' + currentFile, 'sys');
    appendLine('', '');
    try {
      const resp = await fetch('/run?file=' + encodeURIComponent(currentFile));
      if (!resp.ok) { appendLine('Erro HTTP ' + resp.status, 'err'); setStatus('error'); return; }
      const reader = resp.body.getReader();
      currentReader = reader;
      const dec = new TextDecoder();
      let buf = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split('\\n');
        buf = lines.pop();
        lines.forEach(l => appendLine(l, l.startsWith('[ERR]') ? 'err' : ''));
      }
      if (buf) appendLine(buf, '');
      appendLine('', '');
      appendLine('─── Processo terminado ───', 'ok');
      setStatus('done');
    } catch (e) {
      if (e.name !== 'AbortError') { appendLine('Erro: ' + e.message, 'err'); setStatus('error'); }
    }
    currentReader = null;
  }
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML, labs=LABS)


@app.route("/run")
def run_script():
    file = request.args.get("file", "")
    allowed = set(str(lab["file"]) for lab in LABS)
    if file not in allowed:
        return Response("[ERR] Ficheiro não autorizado.\n", status=403)
    script_path = os.path.join(os.path.dirname(__file__), file)
    if not os.path.isfile(script_path):
        return Response(f"[ERR] Ficheiro '{file}' não encontrado.\n", status=404)

    def generate():
        proc = subprocess.Popen(
            [sys.executable, "-u", script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True, bufsize=1,
            cwd=os.path.dirname(__file__),
        )
        for line in proc.stdout:
            yield line
        proc.wait()

    return Response(
        stream_with_context(generate()),
        mimetype="text/plain",
        headers={"X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
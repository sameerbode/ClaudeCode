"""Local gallery for Bullflow captures. Browse by date, view single-shots,
scrub through replay time-series.

Usage:
    pip install flask
    python gallery.py
    # open http://localhost:5000
"""
import json
from pathlib import Path
from flask import Flask, render_template_string, send_from_directory, abort

GEX_ROOT = Path(r"C:\gex")
ANNOTATIONS_ROOT = GEX_ROOT / "annotations"
app = Flask(__name__)


def list_dates():
    if not GEX_ROOT.exists():
        return []
    return sorted(
        [d.name for d in GEX_ROOT.iterdir() if d.is_dir() and len(d.name) == 10],
        reverse=True,
    )


def collect_captures(date: str):
    date_dir = GEX_ROOT / date
    if not date_dir.exists():
        return {}
    single = sorted(f.name for f in date_dir.iterdir() if f.suffix == ".png")
    replay_dir = date_dir / "replay"
    replay = sorted(f.name for f in replay_dir.iterdir() if f.suffix == ".png") if replay_dir.exists() else []
    watch_ticks = sorted(
        [d for d in date_dir.iterdir() if d.is_dir() and d.name != "replay" and d.name.isdigit()],
        key=lambda d: d.name,
    )
    watch = {}
    for tick in watch_ticks:
        watch[tick.name] = sorted(f.name for f in tick.iterdir() if f.suffix == ".png")
    return {"single": single, "replay": replay, "watch": watch}


@app.route("/")
def index():
    return render_template_string(INDEX_HTML, dates=list_dates())


@app.route("/date/<date>")
def date_view(date: str):
    data = collect_captures(date)
    if not data:
        abort(404)
    return render_template_string(DATE_HTML, date=date, **data, dates=list_dates())


@app.route("/img/<path:filepath>")
def serve_image(filepath):
    return send_from_directory(GEX_ROOT, filepath)


@app.route("/map")
def map_index():
    """List available annotated screenshots."""
    annotated = []
    if ANNOTATIONS_ROOT.exists():
        for jf in ANNOTATIONS_ROOT.rglob("*.json"):
            rel = jf.relative_to(ANNOTATIONS_ROOT).with_suffix(".png")
            annotated.append(str(rel).replace("\\", "/"))
    annotated.sort(reverse=True)
    return render_template_string(MAP_INDEX_HTML, annotated=annotated, dates=list_dates())


@app.route("/map/<path:imgpath>")
def map_view(imgpath):
    img_file = GEX_ROOT / imgpath
    ann_file = ANNOTATIONS_ROOT / Path(imgpath).with_suffix(".json")
    if not img_file.exists():
        abort(404)
    annotation = None
    if ann_file.exists():
        annotation = json.loads(ann_file.read_text(encoding="utf-8"))
    return render_template_string(
        MAP_VIEW_HTML,
        imgpath=imgpath,
        annotation=annotation,
        has_annotation=annotation is not None,
    )


INDEX_HTML = """
<!doctype html>
<html><head><title>GEX Gallery</title>
<style>
  body { font-family: -apple-system, Segoe UI, sans-serif; background:#111; color:#eee; padding:2em; }
  a { color:#4af; text-decoration:none; }
  a:hover { text-decoration:underline; }
  h1 { margin-top:0; }
  li { font-size: 1.2em; margin: 0.3em 0; }
  .nav { margin-bottom:1em; }
  .nav a { margin-right:1em; }
</style></head>
<body>
<h1>GEX Gallery</h1>
<div class="nav"><a href="/">Dates</a> <a href="/map">Map (annotated)</a></div>
<h2>Dates</h2>
<ul>
{% for d in dates %}
  <li><a href="/date/{{ d }}">{{ d }}</a></li>
{% else %}
  <li>No captures found in C:\\gex\\</li>
{% endfor %}
</ul>
</body></html>
"""


MAP_INDEX_HTML = """
<!doctype html>
<html><head><title>Map — GEX Gallery</title>
<style>
  body { font-family: -apple-system, Segoe UI, sans-serif; background:#111; color:#eee; padding:2em; }
  a { color:#4af; text-decoration:none; }
  a:hover { text-decoration:underline; }
  h1 { margin-top:0; }
  li { font-size: 1.1em; margin: 0.3em 0; }
  .nav { margin-bottom:1em; }
  .nav a { margin-right:1em; }
  code { background:#222; padding:2px 6px; border-radius:3px; }
</style></head>
<body>
<div class="nav"><a href="/">Dates</a> <a href="/map">Map (annotated)</a></div>
<h1>Map — Annotated Screenshots</h1>
<p>Interpret a GEX screenshot with levels, supply/demand zones, and trade framing.</p>
<h2>Annotations available</h2>
<ul>
{% for a in annotated %}
  <li><a href="/map/{{ a }}">{{ a }}</a></li>
{% else %}
  <li>No annotations yet. Create one at <code>C:\\gex\\annotations\\&lt;date&gt;\\...\\&lt;file&gt;.json</code></li>
{% endfor %}
</ul>
</body></html>
"""


MAP_VIEW_HTML = r"""
<!doctype html>
<html><head><title>{{ imgpath }} — Map</title>
<style>
  body { font-family: -apple-system, Segoe UI, sans-serif; background:#111; color:#eee; margin:0; padding:1.5em; }
  a { color:#4af; text-decoration:none; }
  .nav { margin-bottom:1em; }
  .nav a { margin-right:1em; }
  .layout { display:grid; grid-template-columns: 2fr 1fr; gap:1.5em; }
  .img-box { background:#1a1a1a; border:1px solid #333; border-radius:6px; padding:0.5em; }
  .img-box img { width:100%; display:block; cursor:zoom-in; border-radius:3px; }
  .annot { background:#1a1a1a; border:1px solid #333; border-radius:6px; padding:1em 1.3em; }
  .annot h2 { margin-top:0; }
  .annot h3 { margin-top:1.2em; margin-bottom:0.4em; color:#ccc; border-bottom:1px solid #333; padding-bottom:0.3em; }
  .level { padding:4px 10px; margin:3px 0; border-radius:4px; display:flex; justify-content:space-between; }
  .r { background:#3a1a1a; }
  .s { background:#1a3a2a; }
  .zone-supply { background:#2a1a3a; padding:6px 10px; margin:3px 0; border-radius:4px; }
  .zone-demand { background:#1a2a3a; padding:6px 10px; margin:3px 0; border-radius:4px; }
  .label { color:#aaa; font-size:0.9em; }
  .verdict { background:#2a2a1a; padding:0.8em 1em; border-left:4px solid #cc0; border-radius:3px; margin-top:1em; font-weight:500; }
  .meta { color:#888; font-size:0.9em; }
  .pill { display:inline-block; background:#333; padding:2px 8px; border-radius:12px; font-size:0.8em; margin-right:4px; }
  .pill.strong { background:#8a2a2a; }
  .pill.critical { background:#aa5a0a; }
  .pill.medium { background:#444; }
  .pill.weak { background:#333; color:#999; }
  ul { margin: 0.3em 0; padding-left: 1.3em; }
  .fullscreen { position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.95); display:none; align-items:center; justify-content:center; cursor:zoom-out; z-index:999; }
  .fullscreen img { max-width:98vw; max-height:98vh; }
</style></head>
<body>
<div class="nav"><a href="/">Dates</a> <a href="/map">Map (all)</a></div>
<h1 style="margin-top:0;">{{ imgpath }}</h1>

<div class="layout">
  <div class="img-box">
    <img src="/img/{{ imgpath }}" onclick="openFull(this.src)">
  </div>

  <div class="annot">
    {% if not has_annotation %}
      <p>No annotation yet for this screenshot.</p>
      <p>Create one at: <code>C:\gex\annotations\{{ imgpath.replace('.png', '.json') }}</code></p>
    {% else %}
      <h2>{{ annotation.ticker }} <span class="meta">@ ${{ annotation.spot }}</span></h2>
      <div class="meta">{{ annotation.timestamp }}</div>
      <div style="margin-top:0.6em;">
        <span class="pill {{ 'strong' if 'positive' in annotation.regime else 'critical' }}">{{ annotation.regime }}</span>
        <span class="pill medium">Net GEX {{ annotation.net_gex }}</span>
        <span class="pill medium">Flip ${{ annotation.gamma_flip }}</span>
      </div>

      {% if annotation.max_pos_gex or annotation.max_neg_gex %}
      <h3>Max GEX</h3>
      {% if annotation.max_pos_gex %}
      <div class="level s">
        <span>+GEX King</span>
        <span>${{ annotation.max_pos_gex.strike }} ({{ annotation.max_pos_gex.value }})</span>
      </div>
      {% endif %}
      {% if annotation.max_neg_gex %}
      <div class="level r">
        <span>-GEX King</span>
        <span>${{ annotation.max_neg_gex.strike }} ({{ annotation.max_neg_gex.value }})</span>
      </div>
      {% endif %}
      {% endif %}

      {% if annotation.resistance %}
      <h3>Resistance</h3>
      {% for r in annotation.resistance %}
      <div class="level r">
        <span>${{ r.strike }} <span class="pill {{ r.strength }}">{{ r.strength }}</span></span>
        <span class="label">{{ r.label }}</span>
      </div>
      {% endfor %}
      {% endif %}

      {% if annotation.support %}
      <h3>Support</h3>
      {% for s in annotation.support %}
      <div class="level s">
        <span>${{ s.strike }} <span class="pill {{ s.strength }}">{{ s.strength }}</span></span>
        <span class="label">{{ s.label }}</span>
      </div>
      {% endfor %}
      {% endif %}

      {% if annotation.supply_demand %}
      <h3>Supply / Demand Zones</h3>
      {% for z in annotation.supply_demand %}
      <div class="{{ 'zone-supply' if 'supply' in z.type else 'zone-demand' }}">
        <strong>${{ z.low }} – ${{ z.high }}</strong> <span class="pill medium">{{ z.type }}</span><br>
        <span class="label">{{ z.label }}</span>
      </div>
      {% endfor %}
      {% endif %}

      {% if annotation.trade_framing %}
      <h3>Trade Framing</h3>
      <ul>
      {% for t in annotation.trade_framing %}
        <li>{{ t }}</li>
      {% endfor %}
      </ul>
      {% endif %}

      {% if annotation.verdict %}
      <div class="verdict">{{ annotation.verdict }}</div>
      {% endif %}
    {% endif %}
  </div>
</div>

<div class="fullscreen" id="full" onclick="this.style.display='none'"><img id="full-img"></div>
<script>
  function openFull(src) {
    document.getElementById('full-img').src = src;
    document.getElementById('full').style.display = 'flex';
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') document.getElementById('full').style.display = 'none';
  });
</script>
</body></html>
"""


DATE_HTML = r"""
<!doctype html>
<html><head><title>{{ date }} — GEX Gallery</title>
<style>
  body { font-family: -apple-system, Segoe UI, sans-serif; background:#111; color:#eee; padding:1.5em; margin:0; }
  a { color:#4af; text-decoration:none; }
  h1 { margin-top:0; }
  h2 { margin-top: 1.5em; border-bottom: 1px solid #333; padding-bottom:0.3em; }
  .nav { margin-bottom:1em; }
  .grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap:12px; }
  .card { background:#1a1a1a; border:1px solid #333; border-radius:6px; overflow:hidden; }
  .card img { width:100%; display:block; cursor:zoom-in; }
  .card .label { padding: 6px 10px; font-size:0.9em; color:#aaa; }
  .replay-box { background:#1a1a1a; border:1px solid #333; border-radius:6px; padding:1em; }
  .replay-img { max-width:100%; display:block; margin:0 auto; cursor:zoom-in; }
  .replay-ctrls { margin-top:0.8em; display:flex; align-items:center; gap:12px; }
  .replay-ctrls input[type=range] { flex:1; }
  .replay-ctrls button { background:#333; color:#eee; border:none; padding:6px 14px; border-radius:4px; cursor:pointer; }
  .replay-ctrls button:hover { background:#444; }
  .ts { font-family: monospace; font-size:1.1em; min-width:60px; text-align:center; }
  .fullscreen { position:fixed; top:0; left:0; right:0; bottom:0; background:rgba(0,0,0,0.95); display:none; align-items:center; justify-content:center; cursor:zoom-out; z-index:999; }
  .fullscreen img { max-width:98vw; max-height:98vh; }
  .fs-btn { background:#2a4a7a !important; }
</style></head>
<body>
<div class="nav"><a href="/">&larr; dates</a></div>
<h1>{{ date }}</h1>

{% if replay %}
<h2>Replay ({{ replay|length }} snapshots)</h2>
<div class="replay-box" id="replay-box">
  <img id="replay-img" class="replay-img" src="/img/{{ date }}/replay/{{ replay[0] }}" onclick="openFull(this.src)">
  <div class="replay-ctrls">
    <button onclick="replayStep(-1)">&larr;</button>
    <input type="range" id="replay-slider" min="0" max="{{ replay|length - 1 }}" value="0">
    <button onclick="replayStep(1)">&rarr;</button>
    <button onclick="replayPlay()" id="play-btn">▶</button>
    <span class="ts" id="ts">{{ replay[0] }}</span>
    <button class="fs-btn" onclick="toggleReplayFullscreen()" title="Fullscreen (F)">⛶ Fullscreen</button>
  </div>
</div>
<script>
  const files = {{ replay|tojson }};
  const date = "{{ date }}";
  const img = document.getElementById('replay-img');
  const slider = document.getElementById('replay-slider');
  const ts = document.getElementById('ts');
  const playBtn = document.getElementById('play-btn');
  let playing = false, timer = null;
  function show(i) {
    i = Math.max(0, Math.min(files.length-1, i));
    slider.value = i;
    img.src = `/img/${date}/replay/${files[i]}`;
    ts.textContent = files[i].replace('.png', '').replace(/^.*_/, '');
  }
  slider.oninput = () => show(parseInt(slider.value));
  function replayStep(d) { show(parseInt(slider.value) + d); }
  function replayPlay() {
    if (playing) { clearInterval(timer); playing = false; playBtn.textContent = '▶'; return; }
    playing = true; playBtn.textContent = '⏸';
    timer = setInterval(() => {
      const next = (parseInt(slider.value) + 1) % files.length;
      show(next);
    }, 600);
  }
  function toggleReplayFullscreen() {
    const box = document.getElementById('replay-box');
    if (!document.fullscreenElement) {
      box.requestFullscreen();
      box.style.background = '#000';
      box.style.padding = '0';
      document.getElementById('replay-img').style.maxHeight = '92vh';
    } else {
      document.exitFullscreen();
    }
  }
  document.addEventListener('fullscreenchange', () => {
    const img = document.getElementById('replay-img');
    if (!document.fullscreenElement) img.style.maxHeight = '';
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') replayStep(-1);
    if (e.key === 'ArrowRight') replayStep(1);
    if (e.key === ' ') { e.preventDefault(); replayPlay(); }
    if (e.key === 'f' || e.key === 'F') toggleReplayFullscreen();
  });
</script>
{% endif %}

{% if single %}
<h2>Single-shot captures ({{ single|length }})</h2>
<div class="grid">
{% for f in single %}
  <div class="card">
    <img src="/img/{{ date }}/{{ f }}" onclick="openFull(this.src)">
    <div class="label">{{ f }}</div>
  </div>
{% endfor %}
</div>
{% endif %}

{% if watch %}
<h2>Watcher ticks</h2>
{% for tick, files in watch.items() %}
<h3 style="color:#aaa; margin-top:1em;">{{ tick }}</h3>
<div class="grid">
{% for f in files %}
  <div class="card">
    <img src="/img/{{ date }}/{{ tick }}/{{ f }}" onclick="openFull(this.src)">
    <div class="label">{{ f }}</div>
  </div>
{% endfor %}
</div>
{% endfor %}
{% endif %}

<div class="fullscreen" id="full" onclick="closeFull(event)">
  <img id="full-img">
  <button style="position:absolute; top:12px; right:16px; background:#333; color:#eee; border:none; padding:8px 14px; border-radius:4px; cursor:pointer;" onclick="trueFullscreen(event)">⛶ True Fullscreen</button>
</div>
<script>
  function openFull(src) {
    document.getElementById('full-img').src = src;
    document.getElementById('full').style.display = 'flex';
  }
  function closeFull(e) {
    if (e.target.tagName === 'DIV') document.getElementById('full').style.display = 'none';
  }
  function trueFullscreen(e) {
    e.stopPropagation();
    document.getElementById('full').requestFullscreen();
  }
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') document.getElementById('full').style.display = 'none';
  });
</script>
</body></html>
"""


if __name__ == "__main__":
    print(f"Serving {GEX_ROOT}")
    print("Open http://localhost:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)

"""
dashboard.py
Builds outputs/dashboard.html, a self-contained interactive dashboard (Field Notebook theme).
Reads only files written by run_pipeline.py. Needs no internet and no extra libraries.
Run: python -m garbha.dashboard
     python -m garbha.dashboard --label "Licensed dataset, de-identified"
"""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import datetime
import pandas as pd
from garbha.config import DB_PATH, OUTPUTS, POWERBI_DIR

OUT_FILE = OUTPUTS / "dashboard.html"
EXCEL_FILE = OUTPUTS / "Garbha_Analytics_Report.xlsx"

FEATURE_LABELS = {
    "age": "Age",
    "amh": "AMH (ng/mL)",
    "embryos_transferred": "Embryos transferred",
    "embryo_grade": "Embryo grade",
    "endometrium_mm": "Endometrium thickness",
}
BUCKETS = [0, 0.2, 0.4, 0.6, 0.8, 1.0001]
BUCKET_LABELS = ["0 to 20%", "20 to 40%", "40 to 60%", "60 to 80%", "80 to 100%"]


def require_outputs():
    needed = ["cycles_clean.csv", "model_predictions.csv", "model_metrics.csv", "data_quality.csv"]
    missing = [f for f in needed if not (POWERBI_DIR / f).exists()]
    if missing or not EXCEL_FILE.exists():
        raise SystemExit("Outputs are missing. Run first: python run_pipeline.py")


def build_payload(label):
    require_outputs()
    cycles = pd.read_csv(POWERBI_DIR / "cycles_clean.csv")
    preds = pd.read_csv(POWERBI_DIR / "model_predictions.csv")
    metrics = {k: float(v) for k, v in pd.read_csv(POWERBI_DIR / "model_metrics.csv").values}
    quality = {k: float(v) for k, v in pd.read_csv(POWERBI_DIR / "data_quality.csv").values}

    coef_df = pd.read_excel(EXCEL_FILE, sheet_name="Feature_Influence")
    coef = [{"label": FEATURE_LABELS.get(str(f), str(f)), "value": float(v)}
            for f, v in zip(coef_df.iloc[:, 0], coef_df.iloc[:, 1])]

    p = preds.copy()
    p["bucket"] = pd.cut(p["predicted_probability"], bins=BUCKETS, labels=BUCKET_LABELS, right=False)
    calib = []
    for lab in BUCKET_LABELS:
        sub = p[p["bucket"] == lab]
        n = int(len(sub))
        calib.append({
            "label": lab, "n": n,
            "actual": round(100 * float(sub["actual_success"].mean()), 1) if n else 0.0,
            "predicted": round(100 * float(sub["predicted_probability"].mean()), 1) if n else 0.0,
        })

    rows = [[str(b), int(g), int(s)] for b, g, s in
            zip(cycles["age_band"], cycles["embryo_grade"], cycles["successful"])]

    rejects, reject_total = [], 0
    if DB_PATH.exists():
        with closing(sqlite3.connect(DB_PATH)) as con:
            reject_total = int(con.execute("SELECT COUNT(*) FROM rejected_rows").fetchone()[0])
            rejects = pd.read_sql_query(
                "SELECT age, amh, embryo_grade, successful, reason FROM rejected_rows LIMIT 12", con
            ).fillna("").astype(str).values.tolist()

    return {
        "label": label,
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "metrics": metrics,
        "quality": quality,
        "coef": coef,
        "calib": calib,
        "cycles": rows,
        "rejects": rejects,
        "reject_total": reject_total,
    }


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Garbha Analytics | Field Notebook</title>
<style>
:root{
  --paper:#f4efe6; --card:#fbf8f2; --ink:#1d2a2d; --mute:#6b6f68;
  --teal:#0f5e63; --clay:#b4532a; --sage:#7d8f69; --rule:#d8cfbf;
}
*{box-sizing:border-box;margin:0;padding:0}
body{
  font-family:"Segoe UI",system-ui,sans-serif; color:var(--ink); line-height:1.5; min-height:100vh;
  background:var(--paper);
}
body::before{
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0; opacity:.55;
  background-image:radial-gradient(var(--rule) 1px, transparent 1px); background-size:22px 22px;
}
.wrap{position:relative; z-index:1; max-width:1180px; margin:0 auto; padding:34px 22px 64px}

header{
  display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-end; gap:16px;
  padding-bottom:16px; margin-bottom:20px; border-bottom:4px double var(--ink);
}
.eyebrow{font-size:12px; letter-spacing:.3em; text-transform:uppercase; color:var(--clay); font-weight:700}
h1{font-family:Georgia,"Times New Roman",serif; font-size:2.6rem; font-weight:700; letter-spacing:-.01em; line-height:1.05}
h1 em{font-weight:400; color:var(--teal)}
.meta{font-size:13px; color:var(--mute); text-align:right}
.meta b{color:var(--ink)}

.notice{
  background:var(--ink); color:var(--paper); padding:12px 16px; font-size:14px;
  margin-bottom:24px; border-left:8px solid var(--clay);
}

.kpis{display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:16px; margin-bottom:26px}
.kpi{
  background:var(--card); border:1.5px solid var(--ink); box-shadow:6px 6px 0 var(--ink);
  padding:16px 16px 14px; border-top:6px solid var(--teal);
}
.kpi:nth-child(2n){border-top-color:var(--clay)}
.kpi:nth-child(3n){border-top-color:var(--sage)}
.kpi .v{font-family:Georgia,serif; font-size:2.1rem; font-weight:700; line-height:1.1}
.kpi .l{font-size:11px; letter-spacing:.18em; text-transform:uppercase; color:var(--mute); margin-top:6px; font-weight:700}
.kpi .s{font-size:12px; color:var(--mute); margin-top:4px}

.toolbar{display:flex; flex-wrap:wrap; gap:14px; align-items:center; margin-bottom:22px}
.toolbar .lbl{font-size:12px; letter-spacing:.18em; text-transform:uppercase; font-weight:700; color:var(--mute)}
.seg{display:inline-flex; border:1.5px solid var(--ink); background:var(--card)}
.seg button{
  font:inherit; font-size:14px; padding:8px 16px; background:transparent; color:var(--ink);
  border:0; border-right:1.5px solid var(--ink); cursor:pointer;
}
.seg button:last-child{border-right:0}
.seg button:hover{background:var(--rule)}
.seg button.on{background:var(--ink); color:var(--paper)}
.toolbar .result{margin-left:auto; font-size:14px; color:var(--mute)}
.toolbar .result b{font-family:Georgia,serif; font-size:1.1rem; color:var(--teal)}

.grid{display:grid; grid-template-columns:1fr 1fr; gap:24px}
@media(max-width:860px){.grid{grid-template-columns:1fr}}
.card{
  background:var(--card); border:1.5px solid var(--ink); box-shadow:6px 6px 0 var(--ink);
  padding:22px 22px 20px;
}
.card h2{font-family:Georgia,serif; font-size:1.25rem; font-weight:700}
.card .hint{color:var(--mute); font-size:13px; margin:2px 0 16px; font-style:italic}
.muted{color:var(--mute)}

.vchart{display:flex; gap:12px; align-items:flex-end; height:240px}
.vb{flex:1; display:flex; flex-direction:column; align-items:center; height:100%; min-width:0}
.vtrack{
  flex:1; width:100%; max-width:74px; border:1.5px solid var(--ink); background:
  repeating-linear-gradient(90deg, transparent 0 7px, var(--rule) 7px 8px); position:relative; overflow:hidden;
}
.vfill{position:absolute; bottom:0; left:0; right:0; background:var(--teal); transition:height .7s cubic-bezier(.2,.8,.2,1)}
.vval{font-family:Georgia,serif; font-size:1.05rem; font-weight:700; margin-top:8px}
.vlab{font-size:13px; font-weight:600}
.vsub{font-size:11px; color:var(--mute)}

.cal{padding:12px 0; border-bottom:1px dashed var(--rule)}
.cal:last-child{border-bottom:0}
.cal-h{display:flex; justify-content:space-between; font-family:Georgia,serif; font-size:1rem; margin-bottom:6px}
.bar-row{display:flex; align-items:center; gap:10px; margin:5px 0}
.bl{width:72px; font-size:12px; color:var(--mute); text-transform:uppercase; letter-spacing:.08em}
.bt{flex:1; height:12px; border:1.5px solid var(--ink); background:var(--paper); overflow:hidden}
.bf{height:100%; transition:width .7s cubic-bezier(.2,.8,.2,1)}
.bf.actual{background:var(--teal)}
.bf.pred{background:repeating-linear-gradient(45deg, var(--clay) 0 4px, transparent 4px 8px)}
.bv{width:58px; text-align:right; font-size:13px; font-weight:600}

.inf{margin-bottom:16px}
.inf-h{display:flex; justify-content:space-between; font-size:14px; margin-bottom:5px}
.inf-h span:last-child{font-family:Georgia,serif; font-weight:700}
.dv{position:relative; height:14px; border:1.5px solid var(--ink); background:var(--paper)}
.dvf{position:absolute; top:0; bottom:0}
.axis{position:absolute; left:50%; top:-5px; bottom:-5px; width:2px; background:var(--ink)}
.pos{background:var(--teal)}
.neg{background:var(--clay)}

table{width:100%; border-collapse:collapse; font-size:14px}
th,td{padding:9px 8px; border-bottom:1px solid var(--rule); text-align:left; vertical-align:top}
th{font-size:11px; letter-spacing:.14em; text-transform:uppercase; color:var(--mute); border-bottom:1.5px solid var(--ink)}
td.num{font-family:Georgia,serif; font-weight:700}

.foot{margin-top:30px; padding-top:14px; border-top:1.5px solid var(--ink); font-size:12px; color:var(--mute); display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="eyebrow">Outcome analytics &middot; Field notebook</div>
      <h1>Garbha <em>Analytics</em></h1>
    </div>
    <div class="meta"><div>Data source: <b id="source"></b></div><div>Build: <b id="gen"></b></div></div>
  </header>

  <div class="notice">Results describe how the pipeline behaves on this dataset. They are not clinical evidence and must not be used for medical decisions.</div>

  <div class="kpis" id="kpis"></div>

  <div class="toolbar">
    <span class="lbl">Age group</span>
    <div class="seg" id="seg">
      <button data-band="all" class="on">All ages</button>
      <button data-band="under_35">Under 35</button>
      <button data-band="35_to_39">35 to 39</button>
      <button data-band="40_plus">40 and over</button>
    </div>
    <span class="result">Showing <b id="fCycles"></b> cycles &middot; success <b id="fRate"></b></span>
  </div>

  <div class="grid">
    <div class="card">
      <h2>Success by embryo grade</h2>
      <div class="hint">Follows the age group selected above</div>
      <div class="vchart" id="grades"></div>
    </div>

    <div class="card">
      <h2>Success by age group</h2>
      <div class="hint">Every cycle in the clean dataset</div>
      <div class="vchart" id="ages"></div>
    </div>

    <div class="card">
      <h2>Calibration</h2>
      <div class="hint">When the model predicts a range, how often did success actually happen? Solid is actual, hatched is predicted.</div>
      <div id="calib"></div>
    </div>

    <div class="card">
      <h2>Feature influence</h2>
      <div class="hint">Standardized logistic regression weights. Teal raises predicted success, clay lowers it.</div>
      <div id="coef"></div>
    </div>

    <div class="card">
      <h2>Data quality</h2>
      <div class="hint">What the ETL step read, kept, and removed</div>
      <table id="quality"></table>
    </div>

    <div class="card">
      <h2>Rejected rows</h2>
      <div class="hint" id="rejHint"></div>
      <table id="rejects"></table>
    </div>
  </div>

  <div class="foot">
    <span>Sources: outputs/powerbi and outputs/Garbha_Analytics_Report.xlsx</span>
    <span>Generated by garbha.dashboard</span>
  </div>
</div>

<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pct = v => (100 * v).toFixed(1) + '%';
const num = v => Number(v).toLocaleString('en-US');
const M = D.metrics, Q = D.quality;
const rows = D.cycles; // [ageBand, grade, success]

$('source').textContent = D.label;
$('gen').textContent = D.generated;

/* KPI cards */
const kpis = [
  [num(Q.rows_valid), 'Valid cycles', 'of ' + num(Q.rows_in) + ' rows read'],
  [pct(M.accuracy), 'Test accuracy', num(M.test_cases) + ' held-out cases'],
  [M.roc_auc.toFixed(3), 'Test ROC AUC', '0.5 is chance, 1.0 is perfect'],
  [M.cv_auc_mean.toFixed(3), '5-fold CV AUC', '\u00b1 ' + M.cv_auc_std.toFixed(3) + ' across folds'],
  [pct(M.precision), 'Precision', 'recall ' + pct(M.recall)],
  [num(Q.rows_rejected), 'Rows rejected', num(Q.duplicates_removed) + ' duplicates removed'],
];
$('kpis').innerHTML = kpis.map(k =>
  `<div class="kpi"><div class="v">${esc(k[0])}</div><div class="l">${esc(k[1])}</div><div class="s">${esc(k[2])}</div></div>`).join('');

function rateOf(list) {
  const w = list.reduce((a, r) => a + r[2], 0);
  return list.length ? 100 * w / list.length : 0;
}

/* Vertical bars */
function vbars(el, items) {
  el.innerHTML = items.map(it => {
    const h = Math.max(0, Math.min(100, it.value));
    return `<div class="vb"><div class="vtrack"><div class="vfill" style="height:${h}%"></div></div>` +
      `<div class="vval">${it.value ? it.value.toFixed(1) + '%' : '-'}</div>` +
      `<div class="vlab">${esc(it.label)}</div><div class="vsub">${esc(it.sub || '')}</div></div>`;
  }).join('');
}

/* Age filter: segmented buttons drive the grade chart and the summary */
function renderFiltered(band) {
  const f = band === 'all' ? rows : rows.filter(r => r[0] === band);
  $('fCycles').textContent = num(f.length);
  $('fRate').textContent = f.length ? pct(rateOf(f) / 100) : '-';
  vbars($('grades'), [1, 2, 3, 4, 5].map(g => {
    const sub = f.filter(r => r[1] === g);
    return { label: 'Grade ' + g, value: rateOf(sub), sub: sub.length ? num(sub.length) + ' cycles' : 'no cases' };
  }));
}
document.querySelectorAll('#seg button').forEach(btn => btn.addEventListener('click', () => {
  document.querySelectorAll('#seg button').forEach(b => b.classList.toggle('on', b === btn));
  renderFiltered(btn.dataset.band);
}));
renderFiltered('all');

/* Age group chart (unfiltered) */
const AGE_GROUPS = [['under_35', 'Under 35'], ['35_to_39', '35 to 39'], ['40_plus', '40 and over']];
vbars($('ages'), AGE_GROUPS.map(([key, label]) => {
  const sub = rows.filter(r => r[0] === key);
  return { label: label, value: rateOf(sub), sub: num(sub.length) + ' cycles' };
}));

/* Calibration */
$('calib').innerHTML = D.calib.map(c => `
  <div class="cal">
    <div class="cal-h"><span>Predicted ${esc(c.label)}</span><span class="muted">${num(c.n)} cases</span></div>
    <div class="bar-row"><span class="bl">Actual</span><div class="bt"><div class="bf actual" style="width:${c.actual}%"></div></div><span class="bv">${c.n ? c.actual.toFixed(1) + '%' : '-'}</span></div>
    <div class="bar-row"><span class="bl">Predicted</span><div class="bt"><div class="bf pred" style="width:${c.predicted}%"></div></div><span class="bv">${c.n ? c.predicted.toFixed(1) + '%' : '-'}</span></div>
  </div>`).join('');

/* Feature influence: diverging bars around a centre line */
const maxAbs = Math.max(...D.coef.map(c => Math.abs(c.value)), 1e-9);
$('coef').innerHTML = D.coef.map(c => {
  const w = 50 * Math.abs(c.value) / maxAbs;
  const side = c.value >= 0
    ? `left:50%;width:${w}%` : `right:50%;width:${w}%`;
  const cls = c.value >= 0 ? 'pos' : 'neg';
  return `<div class="inf"><div class="inf-h"><span>${esc(c.label)}</span>` +
    `<span>${c.value >= 0 ? '+' : ''}${c.value.toFixed(3)}</span></div>` +
    `<div class="dv"><div class="dvf ${cls}" style="${side}"></div><div class="axis"></div></div></div>`;
}).join('');

/* Data quality */
const qLabels = {
  rows_in: 'Rows read', rows_valid: 'Valid rows kept', rows_rejected: 'Rows rejected',
  duplicates_removed: 'Duplicates removed', success_rate_pct: 'Success rate, clean data (%)'
};
$('quality').innerHTML = '<tr><th>Item</th><th>Value</th></tr>' +
  Object.keys(qLabels).map(k => `<tr><td>${esc(qLabels[k])}</td><td class="num">${esc(Q[k])}</td></tr>`).join('');

/* Rejected rows sample */
$('rejHint').textContent = num(D.reject_total) + ' rows were rejected in total. The first 12 are shown.';
$('rejects').innerHTML = '<tr><th>Age</th><th>AMH</th><th>Grade</th><th>Outcome</th><th>Reason</th></tr>' +
  D.rejects.map(r => `<tr><td>${esc(r[0])}</td><td>${esc(r[1])}</td><td>${esc(r[2])}</td>` +
    `<td>${esc(r[3])}</td><td>${esc(r[4])}</td></tr>`).join('');
</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description="Build the Garbha Analytics web dashboard")
    parser.add_argument("--label", default="Synthetic demo data (not clinical)",
                        help="Label shown in the header, for example a de-identified licensed dataset name")
    args = parser.parse_args()

    payload = build_payload(args.label)
    data_json = json.dumps(payload).replace("</", "<\\/")
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(TEMPLATE.replace("__DATA__", data_json), encoding="utf-8")
    print(f"[OK] Dashboard written: {OUT_FILE}")


if __name__ == "__main__":
    main()
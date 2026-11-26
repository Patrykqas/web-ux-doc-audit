#!/usr/bin/env python3
"""Start the audit clock and build the report.

  build_report.py init  --out DIR            creates DIR/{app,docs,ux}, DIR/findings.json with started_at
  build_report.py build --findings FILE [--embed]
                                             writes raport.html + raport.md next to findings.json

Paths inside findings.json are relative to its folder. --embed puts images into the HTML
(one shareable file). Prints JSON with written paths, stats and `problems` found in the input.
"""
import argparse
import base64
import html
import json
import mimetypes
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from collections import Counter
from datetime import datetime

SEV = ["Krytyczny", "Wysoki", "Średni", "Niski"]
SEV_C = {"Krytyczny": "#b91c1c", "Wysoki": "#c2410c", "Średni": "#a16207", "Niski": "#64748b"}
STAT = ["Pass", "Fail", "Zablokowany", "Pominięty"]
STAT_C = {"Pass": "#15803d", "Fail": "#b91c1c", "Zablokowany": "#a16207", "Pominięty": "#64748b"}
PRIO = ["Wysoki", "Średni", "Niski"]
FMT = "%Y-%m-%dT%H:%M:%S"


def now():
    return datetime.now().strftime(FMT)


def parse(ts):
    return datetime.strptime(ts[:19], FMT) if ts else None


def human(sec):
    sec = int(max(0, sec))
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h} h {m:02d} min"
    if m >= 10:
        return f"{m} min"
    return f"{m} min {s:02d} s" if m else f"{s} s"


def lst(v):
    return [] if v is None else (v if isinstance(v, list) else [v])


def cmd_init(a):
    for sub in ("app", "docs", "ux"):
        os.makedirs(os.path.join(a.out, sub), exist_ok=True)
    fp = os.path.join(a.out, "findings.json")
    if os.path.exists(fp):
        data = json.load(open(fp, encoding="utf-8"))
        print(json.dumps({"ok": True, "findings": fp, "started_at": data.get("started_at"), "note": "already existed, not overwritten"}))
        return
    data = {"started_at": now(), "finished_at": None, "waits": [], "app": {}, "docs": [], "scope": "", "browser": "",
            "summary": "", "screens": [], "requirements": [], "bugs": [], "ux": [], "doc_issues": [], "skipped": [],
            "test_accounts": []}
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    with open(os.path.join(a.out, "notatki.md"), "a", encoding="utf-8") as f:
        f.write(f"# Notatki z audytu\n\nStart: {data['started_at']}\n\n")
    print(json.dumps({"ok": True, "findings": fp, "started_at": data["started_at"]}))


class Ctx:
    def __init__(self, base, embed):
        self.base, self.embed, self.problems, self.images = base, embed, [], set()

    def path(self, p):
        return p if os.path.isabs(p) else os.path.join(self.base, p)

    def src(self, p, tag):
        fp = self.path(p)
        if not os.path.exists(fp):
            self.problems.append(f"{tag}: file not found: {p}")
            return None
        self.images.add(os.path.abspath(fp))
        if self.embed:
            mt = mimetypes.guess_type(fp)[0] or "image/png"
            return f"data:{mt};base64," + base64.b64encode(open(fp, "rb").read()).decode()
        return os.path.relpath(fp, self.base).replace("\\", "/")


def validate(d, ctx):
    p = ctx.problems
    if not d.get("started_at"):
        p.append("missing started_at (run init at the start)")
    if not d.get("app", {}).get("url"):
        p.append("app.url is empty")
    if not d.get("docs"):
        p.append("docs is empty")
    for r in d.get("requirements", []):
        if r.get("status") not in STAT:
            p.append(f"{r.get('id')}: status must be one of {STAT}")
        if not r.get("source"):
            p.append(f"{r.get('id')}: no source in documentation")
    for b in d.get("bugs", []):
        t = b.get("id", "?")
        if b.get("severity") not in SEV:
            p.append(f"{t}: severity must be one of {SEV}")
        ev = b.get("evidence", {})
        if not lst(ev.get("app")):
            p.append(f"{t}: missing evidence.app (screenshot of the app)")
        if not lst(ev.get("doc")):
            p.append(f"{t}: missing evidence.doc (screenshot of the documentation)")
        if not b.get("doc_source"):
            p.append(f"{t}: missing doc_source")
    for u in d.get("ux", []):
        t = u.get("id", "?")
        if u.get("priority") not in PRIO:
            p.append(f"{t}: priority must be one of {PRIO}")
        for k in ("problem", "proposal", "rationale"):
            if not u.get(k):
                p.append(f"{t}: missing {k}")


def stats(d, ctx):
    reqs = d.get("requirements", [])
    sc = Counter(r.get("status") for r in reqs)
    checked = sc["Pass"] + sc["Fail"]
    bugs = d.get("bugs", [])
    start, end = parse(d.get("started_at")), parse(d.get("finished_at"))
    total = (end - start).total_seconds() if start and end else 0
    wait = 0
    for w in d.get("waits", []):
        f, t = parse(w.get("from")), parse(w.get("to"))
        if f and t:
            wait += (t - f).total_seconds()
    return {
        "requirements": len(reqs),
        "req_status": {s: sc.get(s, 0) for s in STAT},
        "coverage_pct": round(100 * checked / len(reqs), 1) if reqs else 0,
        "compliance_pct": round(100 * sc["Pass"] / checked, 1) if checked else 0,
        "bugs": len(bugs),
        "bugs_by_severity": {s: sum(1 for b in bugs if b.get("severity") == s) for s in SEV},
        "bugs_by_category": dict(Counter(b.get("category", "—") for b in bugs).most_common()),
        "ux": len(d.get("ux", [])),
        "ux_by_priority": {s: sum(1 for u in d.get("ux", []) if u.get("priority") == s) for s in PRIO},
        "doc_issues": len(d.get("doc_issues", [])),
        "skipped": len(d.get("skipped", [])),
        "screens": len(d.get("screens", [])),
        "screenshots": len({os.path.abspath(ctx.path(p)) for b in d.get("bugs", []) for k in ("app", "doc")
                            for p in lst(b.get("evidence", {}).get(k)) if os.path.exists(ctx.path(p))}
                           | {os.path.abspath(ctx.path(p)) for u in d.get("ux", []) for p in lst(u.get("evidence"))
                              if os.path.exists(ctx.path(p))}),
        "duration_total": human(total),
        "duration_wait": human(wait),
        "duration_work": human(total - wait),
        "started_at": d.get("started_at"),
        "finished_at": d.get("finished_at"),
    }


E = lambda s: html.escape(str(s if s is not None else ""))

# Style: "achromatic ledger" (taste-skill app sheet, report screen). Chrome in ink and greys,
# colour only on status (severity, requirement status). One centred 1088px column:
# 4 x 263 + 3 x 12 = 1088 for the figure strip; two-up panels 2 x 538 + 12 = 1088.
CSS = """
:root{color-scheme:light;--ground:#f2f4f7;--surface:#fff;--raised:#eef0f3;--border:#e3e6eb;--rule:#eef0f3;--control:#cfd4db;
--text:#0a0a0a;--muted:#5f6670;--accent:#141414;--negative:#c4242a;--warning:#a15c07;--positive:#2e7d32;--hue:#1d5fbf;
--pn-bg:#ffedea;--pn-ink:#831c1e;--pw-bg:#fff4e0;--pw-ink:#7a3d00;--pp-bg:#dcfae5;--pp-ink:#04250e;--px-bg:#eceef1;--px-ink:#3d3d3d;
--r-card:8px;--r-ctl:6px;--gap:12px;--pad:24px}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:64px}
body{margin:0;background:var(--ground);color:var(--text);font:14px/1.5 "Geist",Inter,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--control);text-underline-offset:3px}
a:hover{text-decoration-color:var(--text)}
:focus-visible{outline:2px solid var(--hue);outline-offset:2px;border-radius:2px}
.num,td.n,.fig{font-variant-numeric:tabular-nums}
.bar-top{position:sticky;top:0;z-index:5;height:48px;background:var(--surface);border-bottom:1px solid var(--border)}
.bar-in{max-width:1136px;margin:0 auto;padding:0 24px;height:100%;display:flex;align-items:center;gap:20px}
.mark{display:flex;align-items:center;gap:10px;font-weight:600;white-space:nowrap}
.mark svg{flex:none}
.bar-top nav{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;flex:1}
.bar-top nav a{color:var(--muted);text-decoration:none;padding:6px 10px;border-radius:var(--r-ctl);white-space:nowrap;font-size:13px}
.bar-top nav a:hover{background:var(--raised);color:var(--text)}
.btn{flex:none;height:30px;padding:0 12px;border:1px solid var(--control);background:var(--surface);border-radius:var(--r-ctl);font:inherit;font-size:13px;color:var(--text);cursor:pointer}
.btn:hover{background:var(--raised)}
main{max-width:1136px;margin:0 auto;padding:32px 24px 96px}
.title h1{font-size:24px;line-height:1.25;font-weight:600;margin:0;letter-spacing:-.01em}
.title .meta{margin:6px 0 0;color:var(--muted);font-size:13px}
.finding{margin:16px 0 0;font-size:16px;max-width:820px}
.panel{background:var(--surface);border:1px solid var(--border);border-radius:var(--r-card)}
.strip{display:grid;grid-template-columns:repeat(4,1fr);margin-top:24px}
.strip>div{padding:18px var(--pad);border-left:1px solid var(--border)}
.strip>div:first-child{border-left:0}
.lab{color:var(--muted);font-size:12px}
.fig{font-size:24px;font-weight:500;line-height:1.2;margin-top:6px;letter-spacing:-.01em}
.fig.lead{font-size:30px}
.fig small{font-size:14px;color:var(--muted);font-weight:400;margin-left:4px}
.sub{color:var(--muted);font-size:12px;margin-top:4px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap);margin-top:var(--gap);align-items:stretch}
.panel h3{font-size:14px;font-weight:600;margin:0}
.ph{display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:18px var(--pad) 0}
.pb{padding:14px var(--pad) 20px}
.stack{display:flex;height:8px;border-radius:4px;overflow:hidden;background:var(--raised);gap:2px}
.stack i{display:block;height:100%}
.kv{list-style:none;margin:14px 0 0;padding:0}
.kv li{display:flex;align-items:center;gap:10px;height:32px;border-top:1px solid var(--rule)}
.kv li:first-child{border-top:0}
.kv .dot{width:8px;height:8px;border-radius:50%;flex:none}
.kv .v{margin-left:auto;font-variant-numeric:tabular-nums}
.kv .p{width:56px;text-align:right;color:var(--muted);font-variant-numeric:tabular-nums}
.bl{list-style:none;margin:0;padding:0}
.bl li{display:grid;grid-template-columns:1fr 32px;align-items:center;column-gap:12px;padding:3px 0}
.bl .t{height:6px;background:var(--raised);border-radius:3px;overflow:hidden;grid-column:1}
.bl .t i{display:block;height:100%;background:var(--accent)}
.bl .n{grid-row:1/3;grid-column:2;text-align:right;font-variant-numeric:tabular-nums}
.bl .l{font-size:13px;margin-bottom:4px}
section{margin-top:56px}
.sh{display:flex;align-items:baseline;gap:10px;margin:0 0 14px}
.sh h2{font-size:18px;font-weight:600;margin:0;letter-spacing:-.01em}
.sh .c{color:var(--muted);font-size:14px}
.sh p{margin:0 0 0 auto;color:var(--muted);font-size:13px}
.intro{color:var(--muted);margin:-6px 0 16px;max-width:760px}
table{width:100%;border-collapse:collapse}
th{font-size:12px;font-weight:400;color:var(--muted);text-align:left;padding:10px 12px;border-bottom:1px solid var(--border);white-space:nowrap}
td{padding:11px 12px;border-bottom:1px solid var(--rule);vertical-align:top}
tr:last-child td{border-bottom:0}
th:first-child,td:first-child{padding-left:var(--pad)}
th:last-child,td:last-child{padding-right:var(--pad)}
td.id{white-space:nowrap;color:var(--muted);font-variant-numeric:tabular-nums}
td.g{color:var(--muted)}
tr.row-link{cursor:pointer}
tr.row-link:hover td{background:#f8f9fb}
.tw{overflow-x:auto}
.pill{display:inline-flex;align-items:center;height:22px;padding:0 9px;border-radius:999px;font-size:12px;font-weight:500;white-space:nowrap;flex:none}
.p-n{background:var(--pn-bg);color:var(--pn-ink)}.p-w{background:var(--pw-bg);color:var(--pw-ink)}
.p-p{background:var(--pp-bg);color:var(--pp-ink)}.p-x{background:var(--px-bg);color:var(--px-ink)}
.st{display:inline-flex;align-items:center;gap:7px;white-space:nowrap}
.st::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--sc)}
.item{margin-top:var(--gap);scroll-margin-top:64px}
.ih{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:20px var(--pad) 0}
.ih h3{font-size:16px;font-weight:600;margin:0;flex:1 1 320px}
.ih .id{color:var(--muted);font-variant-numeric:tabular-nums}
.im{padding:4px var(--pad) 0;color:var(--muted);font-size:13px;display:flex;flex-wrap:wrap;gap:2px 16px}
.im span{white-space:nowrap}
.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;padding:18px var(--pad) 0}
.cols h4{font-size:12px;font-weight:400;color:var(--muted);margin:0 0 4px}
.cols p,.cols ol{margin:0}
.cols ol{padding-left:18px}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:var(--gap);padding:20px var(--pad) var(--pad)}
.shot{margin:0;min-width:0}
.shot figcaption{display:flex;justify-content:space-between;gap:12px;font-size:13px;margin-bottom:8px}
.shot figcaption b{font-weight:600}
.shot figcaption span{color:var(--muted);text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.frame{background:var(--ground);border:1px solid var(--border);border-radius:var(--r-ctl);height:340px;display:flex;align-items:center;justify-content:center;overflow:hidden;cursor:zoom-in;padding:8px}
.frame+.frame{margin-top:8px}
.frame img{max-width:100%;max-height:100%;object-fit:contain;display:block}
.shot.is .frame{border-top:3px solid var(--negative)}
.shot.should .frame{border-top:3px solid var(--text)}
.ux-shots{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:var(--gap);padding:20px var(--pad) var(--pad)}
.ux-shots .frame{height:260px}
.nil{padding:0 var(--pad) var(--pad);color:var(--muted);font-size:13px}
details.x{padding:14px var(--pad) 0;font-size:13px}
details.x summary{cursor:pointer;color:var(--muted)}
details.x pre{white-space:pre-wrap;font:12px/1.5 ui-monospace,Consolas,monospace;background:var(--ground);padding:12px;border-radius:var(--r-ctl);max-height:260px;overflow:auto}
.empty{padding:20px var(--pad);color:var(--muted)}
.src dl{display:grid;grid-template-columns:180px 1fr;margin:0}
.src dt,.src dd{margin:0;padding:11px 0;border-top:1px solid var(--rule)}
.src dt{color:var(--muted);padding-left:var(--pad)}
.src dd{padding-right:var(--pad)}
.src dt:first-of-type,.src dd:first-of-type{border-top:0}
footer{margin-top:40px;color:var(--muted);font-size:12px}
#lb{position:fixed;inset:0;background:rgba(10,10,10,.88);display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out;padding:24px}
#lb.on{display:flex}
#lb img{max-width:100%;max-height:100%;background:#fff}
@media (max-width:900px){.strip{grid-template-columns:1fr 1fr}.strip>div:nth-child(3){border-left:0}.strip>div:nth-child(n+3){border-top:1px solid var(--border)}
.two,.pair{grid-template-columns:1fr}.cols{grid-template-columns:1fr;gap:14px}}
@media (max-width:600px){main{padding:20px 16px 64px}.bar-in{padding:0 16px}.bar-top nav{display:none}:root{--pad:16px}
.frame{height:240px}.src dl{grid-template-columns:1fr}.src dt{padding-bottom:0;border-top:1px solid var(--rule)}.src dd{padding-left:var(--pad);border-top:0}
.sh{flex-wrap:wrap}.sh p{margin:0;flex-basis:100%}.hide-sm{display:none}td .sm{display:block}}
td .sm{display:none;color:var(--muted);font-size:12px;margin-top:2px}
@media print{.bar-top,#lb,.btn{display:none}body{background:#fff}main{padding:0}.item,.panel{break-inside:avoid}.frame{height:260px}}
"""

SEV_PILL = {"Krytyczny": "p-n", "Wysoki": "p-w", "Średni": "p-x", "Niski": "p-x"}
PRIO_PILL = {"Wysoki": "p-w", "Średni": "p-x", "Niski": "p-x"}
STAT_DOT = {"Pass": "#141414", "Fail": "#c4242a", "Zablokowany": "#a15c07", "Pominięty": "#a3a9b1"}

MARK = ('<svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><rect x="1" y="3" width="9" height="16" rx="2" '
        'fill="none" stroke="#141414" stroke-width="1.6"/><rect x="12" y="3" width="9" height="16" rx="2" fill="#141414"/>'
        '<path d="M14.5 11h4" stroke="#fff" stroke-width="1.6"/></svg>')


def pct(n, total):
    return f"{(100 * n / total):.0f}%" if total else "—"


def shots(paths, ctx, tag):
    out = []
    for p in lst(paths):
        s = ctx.src(p, tag)
        if s:
            out.append(f'<div class="frame" tabindex="0" role="button" aria-label="Powiększ {E(os.path.basename(p))}">'
                       f'<img src="{s}" alt="{E(os.path.basename(p))}" loading="lazy"></div>')
    return "".join(out) or '<div class="frame"><span class="lab">Brak pliku</span></div>'


def build_html(d, st, ctx):
    app = d.get("app", {})
    name = app.get("name") or app.get("url") or "Aplikacja"
    bugs = sorted(d.get("bugs", []), key=lambda b: (SEV.index(b["severity"]) if b.get("severity") in SEV else 9, b.get("id", "")))
    ux = sorted(d.get("ux", []), key=lambda u: (PRIO.index(u["priority"]) if u.get("priority") in PRIO else 9, u.get("id", "")))
    reqs = d.get("requirements", [])
    h = ['<!doctype html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         f'<title>Audyt UX/UI · {E(name)}</title>',
         '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
         '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&display=swap" rel="stylesheet">',
         f'<style>{CSS}</style></head><body>']
    nav = [("stat", "Podsumowanie"), ("bugs", f"Rozjazdy {st['bugs']}"), ("ux", f"Rekomendacje {st['ux']}")]
    if d.get("doc_issues"):
        nav.append(("doc", "Niejasności"))
    if d.get("skipped"):
        nav.append(("skip", "Pominięte"))
    nav += [("cov", "Pokrycie"), ("src", "Źródła")]
    h.append(f'<header class="bar-top"><div class="bar-in"><div class="mark">{MARK}<span>Audyt UX/UI</span></div><nav aria-label="Sekcje raportu">'
             + "".join(f'<a href="#{k}">{E(v)}</a>' for k, v in nav)
             + '</nav><button class="btn" onclick="window.print()">Drukuj / PDF</button></div></header><main>')

    # Title row
    docs = ", ".join(x.get("name", "") for x in d.get("docs", []))
    h.append(f'<div class="title" id="stat"><h1>Zgodność z dokumentacją: {E(name)}</h1>'
             f'<p class="meta"><a href="{E(app.get("url"))}">{E(app.get("url"))}</a>'
             f'{(" · " + E(app.get("env"))) if app.get("env") else ""}{(" · " + E(app.get("version"))) if app.get("version") else ""}'
             f' · dokumentacja: {E(docs) or "—"} · {E((st["started_at"] or "")[:16].replace("T", " "))}</p>')
    if d.get("summary"):
        h.append(f'<p class="finding">{E(d["summary"])}</p>')
    h.append('</div>')

    # Figure strip: the lead figure answers "how far is the app from the docs?"
    sev = st["bugs_by_severity"]
    hi = sev["Krytyczny"] + sev["Wysoki"]
    rs = st["req_status"]
    checked = rs["Pass"] + rs["Fail"]
    h.append('<div class="panel strip">'
             f'<div><div class="lab">Rozjazdy z dokumentacją</div><div class="fig lead">{st["bugs"]}</div>'
             f'<div class="sub">{hi} krytycznych lub wysokich</div></div>'
             f'<div><div class="lab">Zgodność sprawdzonych wymagań</div><div class="fig">{st["compliance_pct"]:.0f}<small>%</small></div>'
             f'<div class="sub">{rs["Pass"]} z {checked} spełnionych</div></div>'
             f'<div><div class="lab">Rekomendacje UX</div><div class="fig">{st["ux"]}</div>'
             f'<div class="sub">{st["ux_by_priority"]["Wysoki"]} o wysokim priorytecie</div></div>'
             f'<div><div class="lab">Czas trwania</div><div class="fig">{E(st["duration_total"])}</div>'
             f'<div class="sub">praca {E(st["duration_work"])} · oczekiwanie {E(st["duration_wait"])}</div></div></div>')

    # Two panels: requirement status (stacked bar + table) and mismatches by severity/category
    total = st["requirements"]
    seg = "".join(f'<i style="width:{100 * rs[s] / total:.2f}%;background:{STAT_DOT[s]}" title="{E(s)}: {rs[s]}"></i>' for s in STAT if total and rs[s])
    kv = "".join(f'<li><span class="dot" style="background:{STAT_DOT[s]}"></span>{E(s)}<span class="v">{rs[s]}</span><span class="p">{pct(rs[s], total)}</span></li>' for s in STAT)
    h.append('<div class="two"><div class="panel"><div class="ph"><h3>Wymagania z dokumentacji</h3>'
             f'<span class="lab">{total} · pokrycie {st["coverage_pct"]:.0f}%</span></div>'
             f'<div class="pb"><div class="stack" role="img" aria-label="Status wymagań">{seg}</div><ul class="kv">{kv}</ul></div></div>')
    mx = max([*sev.values(), *st["bugs_by_category"].values(), 1])
    sev_rows = "".join(f'<li><div class="l">{E(s)}</div><div class="t"><i style="width:{100 * sev[s] / mx:.1f}%"></i></div><div class="n">{sev[s]}</div></li>' for s in SEV)
    cat_rows = "".join(f'<li><div class="l">{E(k)}</div><div class="t"><i style="width:{100 * v / mx:.1f}%"></i></div><div class="n">{v}</div></li>'
                       for k, v in list(st["bugs_by_category"].items())[:6])
    h.append('<div class="panel"><div class="ph"><h3>Rozjazdy wg wagi i kategorii</h3>'
             f'<span class="lab">{st["screens"]} ekranów · {st["screenshots"]} screenów</span></div>'
             f'<div class="pb" style="display:grid;grid-template-columns:1fr 1fr;gap:24px"><ul class="bl">{sev_rows}</ul>'
             f'<ul class="bl">{cat_rows or "<li class=lab>Brak</li>"}</ul></div></div></div>')

    # Mismatches: index table, then one card per mismatch
    h.append(f'<section id="bugs"><div class="sh"><h2>Rozjazdy z dokumentacją</h2><span class="c">{st["bugs"]}</span>'
             '<p>Od najpoważniejszych. Kliknij wiersz, by przejść do dowodów.</p></div>')
    if not bugs:
        h.append('<div class="panel empty">Nie znaleziono rozjazdów między aplikacją a dokumentacją.</div>')
    else:
        h.append('<div class="panel tw"><table><thead><tr><th>ID</th><th>Rozjazd</th><th class="hide-sm">Ekran</th><th class="hide-sm">Kategoria</th><th>Waga</th></tr></thead><tbody>')
        for b in bugs:
            h.append(f'<tr class="row-link" onclick="location.hash=\'{E(b.get("id"))}\'"><td class="id">{E(b.get("id"))}</td>'
                     f'<td><a href="#{E(b.get("id"))}" style="text-decoration:none">{E(b.get("title"))}</a><span class="sm">{E(b.get("screen"))} · {E(b.get("category"))}</span></td>'
                     f'<td class="g hide-sm">{E(b.get("screen"))}</td><td class="g hide-sm">{E(b.get("category"))}</td><td><span class="pill {SEV_PILL.get(b.get("severity"), "p-x")}">{E(b.get("severity"))}</span></td></tr>')
        h.append('</tbody></table></div>')
    for b in bugs:
        t = b.get("id", "?")
        ev = b.get("evidence", {})
        meta = [b.get("screen"), b.get("category"), ", ".join(lst(b.get("reqs"))), b.get("viewport"),
                f'powtarzalność {b["repro"]}' if b.get("repro") else None]
        h.append(f'<article class="panel item" id="{E(t)}"><div class="ih"><span class="pill {SEV_PILL.get(b.get("severity"), "p-x")}">{E(b.get("severity"))}</span>'
                 f'<span class="id">{E(t)}</span><h3>{E(b.get("title"))}</h3></div>'
                 '<div class="im">' + "".join(f"<span>{E(m)}</span>" for m in meta if m) + '</div>'
                 f'<div class="cols"><div><h4>Według dokumentacji</h4><p>{E(b.get("expected"))}</p></div>'
                 f'<div><h4>W aplikacji</h4><p>{E(b.get("actual"))}</p></div><div><h4>Kroki</h4>')
        if b.get("steps"):
            h.append("<ol>" + "".join(f"<li>{E(s)}</li>" for s in b["steps"]) + "</ol>")
        else:
            h.append('<p class="lab">—</p>')
        if b.get("occurrences"):
            h.append(f'<h4 style="margin-top:12px">Wystąpienia</h4><p>{E("; ".join(b["occurrences"]))}</p>')
        h.append('</div></div>')
        app_cap = E(b.get("url") or b.get("screen") or "")
        h.append('<div class="pair">'
                 f'<figure class="shot is"><figcaption><b>Jak jest w aplikacji</b><span>{app_cap}</span></figcaption>{shots(ev.get("app"), ctx, t)}</figure>'
                 f'<figure class="shot should"><figcaption><b>Jak powinno być</b><span>{E(b.get("doc_source"))}</span></figcaption>{shots(ev.get("doc"), ctx, t)}</figure></div>')
        extra = lst(ev.get("extra"))
        for p in extra:
            fp = ctx.path(p)
            if not os.path.exists(fp):
                ctx.problems.append(f"{t}: file not found: {p}")
            elif p.lower().endswith(".json") and os.path.getsize(fp) < 20000:
                h.append(f'<details class="x"><summary>Dane techniczne: {E(os.path.basename(p))}</summary><pre>{E(open(fp, encoding="utf-8").read())}</pre></details>')
            else:
                h.append(f'<details class="x" open><summary>Plik</summary><a href="{E(os.path.relpath(fp, ctx.base))}">{E(os.path.basename(p))}</a></details>')
        if extra:
            h.append('<div style="height:20px"></div>')
        h.append('</article>')
    h.append('</section>')

    # UX recommendations
    h.append(f'<section id="ux"><div class="sh"><h2>Rekomendacje UX/UI</h2><span class="c">{st["ux"]}</span></div>'
             '<p class="intro">Miejsca, które nie są rozjazdem z dokumentacją, ale według dobrych praktyk mogą mylić użytkownika '
             'lub pogarszać odbiór aplikacji. To propozycje: w aplikacji niczego nie zmieniono.</p>')
    if not ux:
        h.append('<div class="panel empty">Brak rekomendacji.</div>')
    for u in ux:
        t = u.get("id", "?")
        comp = {True: "zgodne z dokumentacją", None: "dokumentacja tego nie opisuje"}.get(u.get("doc_compliant"), "")
        meta = [u.get("screen"), f'wysiłek {u["effort"]}' if u.get("effort") else None, comp or None]
        h.append(f'<article class="panel item" id="{E(t)}"><div class="ih"><span class="pill {PRIO_PILL.get(u.get("priority"), "p-x")}">{E(u.get("priority"))}</span>'
                 f'<span class="id">{E(t)}</span><h3>{E(u.get("title"))}</h3></div>'
                 '<div class="im">' + "".join(f"<span>{E(m)}</span>" for m in meta if m) + '</div>'
                 f'<div class="cols"><div><h4>Problem</h4><p>{E(u.get("problem"))}</p></div>'
                 f'<div><h4>Proponowana zmiana</h4><p>{E(u.get("proposal"))}</p></div>'
                 f'<div><h4>Dlaczego</h4><p>{E(u.get("rationale"))}</p></div></div>')
        if u.get("evidence"):
            h.append(f'<div class="ux-shots">{shots(u.get("evidence"), ctx, t)}</div>')
        else:
            h.append('<div style="height:24px"></div>')
        h.append('</article>')
    h.append('</section>')

    def table(sid, title, cols, rows, empty):
        out = [f'<section id="{sid}"><div class="sh"><h2>{E(title)}</h2><span class="c">{len(rows)}</span></div>']
        if not rows:
            out.append(f'<div class="panel empty">{E(empty)}</div></section>')
            return "".join(out)
        out.append('<div class="panel tw"><table><thead><tr>' + "".join(f"<th>{E(c)}</th>" for c in cols) + '</tr></thead><tbody>')
        out += ["<tr>" + "".join(r) + "</tr>" for r in rows]
        out.append('</tbody></table></div></section>')
        return "".join(out)

    if d.get("doc_issues"):
        h.append(table("doc", "Niejasności w dokumentacji", ["ID", "Opis", "Źródło", "Decyzja"],
                       [[f'<td class="id">{E(x.get("id"))}</td>', f'<td>{E(x.get("text"))}</td>', f'<td class="g">{E(x.get("source"))}</td>',
                         f'<td>{E(x.get("decision")) or "—"}</td>'] for x in d["doc_issues"]], ""))
    if d.get("skipped"):
        h.append(table("skip", "Pominięte i niezweryfikowane", ["Co", "Dlaczego", "Próby", "Co próbowano"],
                       [[f'<td>{E(x.get("what"))}</td>', f'<td>{E(x.get("why"))}</td>', f'<td class="n">{E(x.get("attempts"))}</td>',
                         f'<td class="g">{E(x.get("tried"))}</td>'] for x in d["skipped"]], ""))
    h.append(table("cov", "Pokrycie wymagań", ["ID", "Ekran", "Wymaganie", "Źródło", "Status", "Uwagi"],
                   [[f'<td class="id">{E(r.get("id"))}</td>', f'<td class="g">{E(r.get("screen"))}</td>',
                     f'<td>{E(r.get("text"))}<div class="sub">{E(r.get("category"))}</div></td>', f'<td class="g">{E(r.get("source"))}</td>',
                     f'<td><span class="st" style="--sc:{STAT_DOT.get(r.get("status"), "#a3a9b1")}">{E(r.get("status"))}</span></td>',
                     f'<td class="g">{E(" ".join(x for x in [", ".join(lst(r.get("bugs"))), r.get("notes") or ""] if x)) or "—"}</td>'] for r in reqs],
                   "Brak wymagań."))

    rows = [("Zakres", d.get("scope")), ("Przeglądarka", d.get("browser"))]
    rows += [(f'Dokumentacja ({x.get("type", "")})', " · ".join(v for v in [x.get("name"), x.get("location"), x.get("version")] if v)) for x in d.get("docs", [])]
    rows += [("Start", (st["started_at"] or "").replace("T", " ")), ("Koniec", (st["finished_at"] or "").replace("T", " "))]
    if d.get("test_accounts"):
        rows.append(("Konta testowe", "; ".join(d["test_accounts"])))
    h.append('<section id="src"><div class="sh"><h2>Źródła i zakres</h2></div><div class="panel src"><dl>'
             + "".join(f"<dt>{E(k)}</dt><dd>{E(v) or '—'}</dd>" for k, v in rows) + '</dl></div></section>')
    h.append(f'<footer>Wygenerowano {E(now().replace("T", " "))} · skill web-ux-doc-audit</footer></main>'
             '<div id="lb" role="dialog" aria-label="Podgląd screena"><img alt=""></div><script>'
             'const lb=document.getElementById("lb"),li=lb.querySelector("img");'
             'const fit=i=>{const f=i.parentElement,w=f.clientWidth-18,h=f.clientHeight-18;if(!i.naturalWidth)return;'
             'const k=Math.min(2,w/i.naturalWidth,h/i.naturalHeight);if(k>1){i.style.width=Math.round(i.naturalWidth*k)+"px";i.style.maxHeight="none"}};'
             'document.querySelectorAll(".frame img").forEach(i=>{i.complete?fit(i):i.addEventListener("load",()=>fit(i))});'
             'document.querySelectorAll(".frame").forEach(f=>{const i=f.querySelector("img");if(!i)return;'
             'const o=()=>{li.src=i.src;li.alt=i.alt;lb.classList.add("on")};f.addEventListener("click",o);'
             'f.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();o()}})});'
             'lb.addEventListener("click",()=>lb.classList.remove("on"));'
             'document.addEventListener("keydown",e=>{if(e.key==="Escape")lb.classList.remove("on")});</script></body></html>')
    return "".join(h)


def build_md(d, st):
    app = d.get("app", {})
    L = [f"# Audyt zgodności UX/UI z dokumentacją — {app.get('name') or app.get('url')}", "",
         f"- Aplikacja: {app.get('url')} ({app.get('env', '')})", f"- Start: {st['started_at']} · Koniec: {st['finished_at']}",
         f"- Czas: {st['duration_total']} (praca {st['duration_work']}, oczekiwanie {st['duration_wait']})", "",
         d.get("summary", ""), "", "## Statystyki", "",
         f"- Wymagania: {st['requirements']} — " + ", ".join(f"{k}: {v}" for k, v in st["req_status"].items()),
         f"- Pokrycie: {st['coverage_pct']}% · zgodność sprawdzonych: {st['compliance_pct']}%",
         f"- Rozjazdy: {st['bugs']} — " + ", ".join(f"{k}: {v}" for k, v in st["bugs_by_severity"].items()),
         f"- Rekomendacje UX: {st['ux']} — " + ", ".join(f"{k}: {v}" for k, v in st["ux_by_priority"].items()),
         f"- Niejasności w dokumentacji: {st['doc_issues']} · pominięte: {st['skipped']} · ekrany: {st['screens']}", "", "## Rozjazdy", ""]
    for b in d.get("bugs", []):
        ev = b.get("evidence", {})
        L += [f"### {b.get('id')} [{b.get('severity')}] {b.get('title')}", "",
              f"- Ekran: {b.get('screen')} ({b.get('url', '')}) · kategoria: {b.get('category')} · {b.get('viewport', '')}",
              f"- Źródło: {b.get('doc_source')}", f"- Oczekiwane: {b.get('expected')}", f"- Faktyczne: {b.get('actual')}",
              "- Jak jest: " + ", ".join(f"![]({p})" for p in lst(ev.get("app"))),
              "- Jak powinno być: " + ", ".join(f"![]({p})" for p in lst(ev.get("doc"))), ""]
    L += ["## Rekomendacje UX/UI", ""]
    for u in d.get("ux", []):
        L += [f"### {u.get('id')} [{u.get('priority')}, {u.get('effort')}] {u.get('title')}", "",
              f"- Ekran: {u.get('screen')}", f"- Problem: {u.get('problem')}", f"- Propozycja: {u.get('proposal')}",
              f"- Argumentacja: {u.get('rationale')}", ""]
    if d.get("doc_issues"):
        L += ["## Niejasności w dokumentacji", ""] + [f"- {x.get('id')}: {x.get('text')} ({x.get('source')}) → {x.get('decision', '')}" for x in d["doc_issues"]] + [""]
    if d.get("skipped"):
        L += ["## Pominięte", ""] + [f"- {x.get('what')}: {x.get('why')} (prób: {x.get('attempts')}; {x.get('tried', '')})" for x in d["skipped"]] + [""]
    return "\n".join(L)


def cmd_build(a):
    fp = a.findings
    base = os.path.dirname(os.path.abspath(fp))
    d = json.load(open(fp, encoding="utf-8"))
    if not d.get("finished_at"):
        d["finished_at"] = now()
        with open(fp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    ctx = Ctx(base, a.embed)
    validate(d, ctx)
    st = stats(d, ctx)
    page = build_html(d, st, ctx)
    hp, mp = os.path.join(base, "raport.html"), os.path.join(base, "raport.md")
    open(hp, "w", encoding="utf-8").write(page)
    open(mp, "w", encoding="utf-8").write(build_md(d, st))
    print(json.dumps({"ok": not ctx.problems, "html": hp, "md": mp, "stats": st, "problems": ctx.problems}, ensure_ascii=False, indent=2))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init"); i.add_argument("--out", required=True)
    b = sub.add_parser("build"); b.add_argument("--findings", required=True); b.add_argument("--embed", action="store_true")
    a = ap.parse_args()
    (cmd_init if a.cmd == "init" else cmd_build)(a)


if __name__ == "__main__":
    main()

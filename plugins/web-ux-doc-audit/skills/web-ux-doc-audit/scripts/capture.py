#!/usr/bin/env python3
"""Evidence capture from a web app with Playwright (Chromium).

  capture.py check
  capture.py login  --url URL --state FILE [--until-not login] [--success S] [--timeout 300]
                   without --steps: opens a window and waits for the USER to log in;
                   with --steps: logs in headless with the given test credentials ("env:NAME" reads a variable)
  capture.py shot   --url URL --out PNG [--selector S] [--nth N] [--highlight] [--crop] [--full-page]
  capture.py styles --url URL --selector S [--out JSON]
  capture.py text   --url URL [--selector S]
Common: --width 1440 --height 900 --state FILE --steps JSON --wait-for S --timeout 30

Prints one JSON object. Never performs actions on its own beyond the given --steps.
"""
import argparse
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
import time


def out(obj, code=0):
    print(json.dumps(obj, ensure_ascii=False, indent=2))
    sys.exit(code)


def load_pw():
    try:
        from playwright.sync_api import sync_playwright  # noqa
        return sync_playwright
    except ImportError:
        out({"ok": False, "error": "playwright not installed",
             "fix": "Ask the user for consent, then: python -m pip install playwright && python -m playwright install chromium"}, 2)


STYLE_JS = r"""
(el) => {
  const hex = (c) => {
    const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return c;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
    const h = p.slice(0,3).map(v => Math.round(v).toString(16).padStart(2,'0')).join('');
    return (p.length > 3 && p[3] < 1) ? '#' + h + ' (alpha ' + p[3] + ')' : '#' + h;
  };
  const rgb = (c) => { const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return {r:p[0],g:p[1],b:p[2],a:p.length>3?p[3]:1}; };
  const lum = (c) => { const f = v => { v/=255; return v<=0.03928? v/12.92 : Math.pow((v+0.055)/1.055,2.4); };
    return 0.2126*f(c.r)+0.7152*f(c.g)+0.0722*f(c.b); };
  const cs = getComputedStyle(el);
  let bgEl = el, bg = null;
  while (bgEl) { const b = rgb(getComputedStyle(bgEl).backgroundColor); if (b && b.a > 0.99) { bg = b; break; } bgEl = bgEl.parentElement; }
  if (!bg) bg = {r:255,g:255,b:255,a:1};
  const fg = rgb(cs.color);
  let contrast = null;
  if (fg) { const a = lum(fg), b = lum(bg); contrast = Math.round(((Math.max(a,b)+0.05)/(Math.min(a,b)+0.05))*100)/100; }
  const r = el.getBoundingClientRect();
  const keys = ['color','backgroundColor','borderColor','borderWidth','borderStyle','borderRadius','fontFamily','fontSize',
    'fontWeight','fontStyle','lineHeight','letterSpacing','textTransform','textAlign','textDecorationLine',
    'paddingTop','paddingRight','paddingBottom','paddingLeft','marginTop','marginRight','marginBottom','marginLeft',
    'gap','display','opacity','boxShadow','cursor','outlineColor','outlineWidth','outlineStyle','outlineOffset'];
  const styles = {}; for (const k of keys) { const v = cs[k]; styles[k] = /color/i.test(k) ? hex(v) : v; }
  return { tag: el.tagName.toLowerCase(), text: (el.innerText || el.value || '').trim().slice(0, 300),
    aria_label: el.getAttribute('aria-label'), role: el.getAttribute('role'),
    box: {x: Math.round(r.x), y: Math.round(r.y), width: Math.round(r.width*10)/10, height: Math.round(r.height*10)/10},
    styles, effective_background: hex(`rgb(${bg.r}, ${bg.g}, ${bg.b})`), contrast_ratio: contrast };
}
"""


def run_steps(page, steps, timeout_ms):
    done = []
    for step in steps or []:
        (kind, arg), = step.items()
        if kind == "click":
            page.locator(arg).first.click(timeout=timeout_ms)
        elif kind == "hover":
            page.locator(arg).first.hover(timeout=timeout_ms)
        elif kind == "focus":
            page.locator(arg).first.focus(timeout=timeout_ms)
        elif kind == "fill":
            val = arg[1]
            if isinstance(val, str) and val.startswith("env:"):
                val = os.environ.get(val[4:])
                if val is None:
                    raise KeyError(f"environment variable not set: {arg[1][4:]}")
            page.locator(arg[0]).first.fill(val, timeout=timeout_ms)
        elif kind == "press":
            page.locator(arg[0]).first.press(arg[1], timeout=timeout_ms)
        elif kind == "key":
            page.keyboard.press(arg)
        elif kind == "scroll":
            page.mouse.wheel(0, int(arg))
        elif kind == "wait":
            page.wait_for_timeout(int(arg))
        elif kind == "goto":
            page.goto(arg, wait_until="networkidle", timeout=timeout_ms)
        else:
            raise ValueError(f"unknown step: {kind}")
        done.append(kind)
    return done


def open_page(p, a, headless=True):
    browser = p.chromium.launch(headless=headless)
    kw = {"viewport": {"width": a.width, "height": a.height}, "device_scale_factor": 1, "locale": "pl-PL"}
    if getattr(a, "state", None) and os.path.exists(a.state):
        kw["storage_state"] = a.state
    ctx = browser.new_context(**kw)
    page = ctx.new_page()
    return browser, ctx, page


def prepare(page, a):
    t = a.timeout * 1000
    if a.url and os.path.exists(a.url):
        import pathlib
        a.url = pathlib.Path(a.url).resolve().as_uri()
    try:
        page.goto(a.url, wait_until="networkidle", timeout=t)
    except Exception:
        page.goto(a.url, wait_until="load", timeout=t)
    try:
        page.evaluate("document.fonts && document.fonts.ready")
    except Exception:
        pass
    if a.wait_for:
        page.locator(a.wait_for).first.wait_for(state="visible", timeout=t)
    steps = json.loads(a.steps) if a.steps else []
    return run_steps(page, steps, t)


def pick(page, a):
    loc = page.locator(a.selector)
    n = loc.count()
    if n == 0:
        raise LookupError(f"selector matched 0 elements: {a.selector}")
    return loc.nth(a.nth) if a.nth is not None else loc.first, n


def cmd_check(_a):
    sp = load_pw()
    with sp() as p:
        try:
            b = p.chromium.launch(headless=True)
            v = b.version
            b.close()
            out({"ok": True, "chromium": v})
        except Exception as e:
            out({"ok": False, "error": str(e).splitlines()[0],
                 "fix": "Ask the user for consent, then: python -m playwright install chromium"}, 2)


def cmd_login(a):
    sp = load_pw()
    os.makedirs(os.path.dirname(os.path.abspath(a.state)), exist_ok=True)
    auto = bool(a.steps)
    alert = None
    with sp() as p:
        browser, ctx, page = open_page(p, a, headless=auto)
        if auto:
            prepare(page, a)  # goto + fill/click steps with the test credentials
        else:
            page.goto(a.url)
        deadline = time.time() + (min(a.timeout, 45) if auto else a.timeout)
        ok = False

        def logged_in():
            if a.success:
                return page.locator(a.success).first.is_visible()
            return a.until_not.lower() not in page.url.lower()

        while time.time() < deadline:
            page.wait_for_timeout(1000 if auto else 2000)
            try:
                if logged_in():
                    ok = True
                    break
            except Exception:
                break
        if ok:
            page.wait_for_timeout(1500)
            ctx.storage_state(path=a.state)
        elif auto:
            try:
                loc = page.locator('[role=alert], .error, .alert, [aria-invalid=true] ~ *')
                alert = loc.first.inner_text(timeout=1000).strip()[:200] if loc.count() else None
            except Exception:
                pass
            page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(a.state)), "login-failed.png"))
        url = page.url
        browser.close()
    note = "Do not include the state file in the report."
    if not ok:
        note = ("Automatic login did not reach the logged-in state; see login-failed.png next to the state file."
                if auto else "Timed out waiting for the user to log in.")
    out({"ok": ok, "mode": "automatic" if auto else "manual", "state": a.state if ok else None,
         "final_url": url, "page_message": alert, "note": note}, 0 if ok else 1)


def cmd_shot(a):
    sp = load_pw()
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with sp() as p:
        browser, ctx, page = open_page(p, a)
        steps = prepare(page, a)
        info = {"ok": True, "out": a.out, "url": page.url, "viewport": f"{a.width}x{a.height}", "steps": steps}
        if a.selector:
            el, n = pick(page, a)
            el.scroll_into_view_if_needed()
            info["matches"] = n
            box = el.bounding_box()
            info["box"] = box
            if a.highlight:
                el.evaluate("e => { e.style.outline = '3px solid #e11d48'; e.style.outlineOffset = '3px'; }")
            if a.crop and box:
                m = 24
                vw = page.viewport_size
                clip = {"x": max(0, box["x"] - m), "y": max(0, box["y"] - m)}
                clip["width"] = min(vw["width"] - clip["x"], box["width"] + 2 * m)
                clip["height"] = box["height"] + 2 * m
                page.screenshot(path=a.out, clip=clip, full_page=True)
            else:
                page.screenshot(path=a.out, full_page=a.full_page)
        else:
            page.screenshot(path=a.out, full_page=a.full_page)
        browser.close()
    out(info)


def cmd_styles(a):
    sp = load_pw()
    with sp() as p:
        browser, ctx, page = open_page(p, a)
        steps = prepare(page, a)
        el, n = pick(page, a)
        data = el.evaluate(STYLE_JS)
        browser.close()
    data.update({"ok": True, "url": a.url, "selector": a.selector, "matches": n, "steps": steps,
                 "viewport": f"{a.width}x{a.height}"})
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    out(data)


def cmd_text(a):
    sp = load_pw()
    with sp() as p:
        browser, ctx, page = open_page(p, a)
        prepare(page, a)
        if a.selector:
            el, _ = pick(page, a)
            text = el.inner_text()
        else:
            text = page.locator("body").inner_text()
        title = page.title()
        browser.close()
    out({"ok": True, "url": a.url, "title": title, "text": text})


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")

    def common(sp, need_url=True):
        sp.add_argument("--url", required=need_url)
        sp.add_argument("--width", type=int, default=1440)
        sp.add_argument("--height", type=int, default=900)
        sp.add_argument("--state")
        sp.add_argument("--steps")
        sp.add_argument("--wait-for", dest="wait_for")
        sp.add_argument("--timeout", type=int, default=30)
        sp.add_argument("--selector")
        sp.add_argument("--nth", type=int)

    lg = sub.add_parser("login"); common(lg)
    lg.add_argument("--until-not", dest="until_not", default="login")
    lg.add_argument("--success", help="selector visible only when logged in")
    lg.set_defaults(timeout=300)
    sh = sub.add_parser("shot"); common(sh)
    sh.add_argument("--out", required=True)
    sh.add_argument("--highlight", action="store_true")
    sh.add_argument("--crop", action="store_true")
    sh.add_argument("--full-page", dest="full_page", action="store_true")
    st = sub.add_parser("styles"); common(st)
    st.add_argument("--out")
    tx = sub.add_parser("text"); common(tx)
    a = ap.parse_args()
    if a.cmd == "login" and not a.state:
        out({"ok": False, "error": "--state is required"}, 2)
    if a.cmd == "styles" and not a.selector:
        out({"ok": False, "error": "--selector is required"}, 2)
    try:
        {"check": cmd_check, "login": cmd_login, "shot": cmd_shot, "styles": cmd_styles, "text": cmd_text}[a.cmd](a)
    except SystemExit:
        raise
    except Exception as e:
        out({"ok": False, "error": f"{type(e).__name__}: {str(e).splitlines()[0] if str(e) else ''}"}, 1)


if __name__ == "__main__":
    main()

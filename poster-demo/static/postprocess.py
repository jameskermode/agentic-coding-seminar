"""Finish an exported site directory:  python postprocess.py SITE

Drops the notebook-assistant prompt marimo adds, tells GitHub Pages not to run Jekyll, and adds a diagnostic overlay
that appears only with ?debug=1 in the address: on a device with no developer console (an iPad) it shows the
browser, how far loading got, and any script error.
"""
import pathlib
import sys

OVERLAY = """<script>
(function () {
  if (!/[?&]debug=1/.test(location.search)) return;
  var t0 = Date.now(), lines = [];
  function box() {
    var b = document.getElementById("bp-debug");
    if (!b && document.body) {
      b = document.createElement("pre"); b.id = "bp-debug";
      b.style.cssText = "position:fixed;left:0;right:0;bottom:0;max-height:45vh;overflow:auto;margin:0;padding:8px;" +
        "background:#111;color:#0f0;font:12px monospace;z-index:99999;white-space:pre-wrap";
      document.body.appendChild(b);
    }
    return b;
  }
  function say(s) {
    lines.push(((Date.now() - t0) / 1000).toFixed(1) + "s  " + s);
    var b = box(); if (b) b.textContent = lines.join("\\n");
  }
  say(navigator.userAgent);
  say("wasm: " + (typeof WebAssembly) + "; worker: " + (typeof Worker) + "; serviceWorker: " + ("serviceWorker" in navigator) +
      "; secure: " + window.isSecureContext + "; memory: " + (navigator.deviceMemory || "?"));
  var probed = {}, okCount = 0;
  function timing(url) {                            // what the browser recorded for its own attempts at this address
    return performance.getEntriesByName(url).map(function (e) {
      return "[" + e.initiatorType + " " + Math.round(e.startTime) + "ms+" + Math.round(e.duration) + "ms, status " +
        e.responseStatus + ", " + (e.nextHopProtocol || "?") + ", transfer " + e.transferSize + ", body " + e.decodedBodySize +
        (e.deliveryType ? ", " + e.deliveryType : "") + "]";
    }).join(" ") || "[no timing entry]";
  }
  function probe(url, depth) {                      // why did this module fail?  fetch it, import it, then its imports
    if (probed[url] || depth > 8) return; probed[url] = 1;
    var name = url.split("/").pop();
    fetch(url, {cache: "no-store"}).then(function (r) {
      return r.text().then(function (t) {
        return import(url).then(function () { okCount++; }, function (err) {
          say("IMPORT FAILS " + name + " (" + (err && err.message) + "); fetch says http " + r.status + ", " + t.length +
              " chars; browser timing " + timing(url));
          import(url + "?again=" + Date.now()).then(
            function () { say("  ...but a fresh address for " + name + " imports fine: its first load failed and was remembered"); },
            function (e2) { say("  ...and a fresh address for " + name + " fails too: " + (e2 && e2.message)); });
          var re = /(?:from|import)\s*"(\.\/[^"]+)"|import\("(\.\/[^"]+)"\)/g, m;
          while ((m = re.exec(t))) probe(new URL(m[1] || m[2], url).href, depth + 1);
        });
      });
    }, function (err) { say("FETCH FAILS " + name + ": " + err); });
  }
  setTimeout(function () { say("probe summary: " + okCount + " modules import fine; failures are listed above. " +
    "resources seen: " + performance.getEntriesByType("resource").length); }, 12000);
  window.addEventListener("error", function (e) {
    var res = e.target && (e.target.src || e.target.href);
    say("ERROR " + (e.message || "") + " @ " + (e.filename || res || "") + ":" + (e.lineno || ""));
    if (res) say("  browser timing " + timing(res));
    if (res && /\.js(\?|$)/.test(res)) probe(res, 0);
  }, true);
  window.addEventListener("unhandledrejection", function (e) {
    var r = e.reason; say("REJECTION " + (r && (r.stack || r.message) || r));
  });
  ["error", "warn"].forEach(function (k) {
    var orig = console[k];
    console[k] = function () { try { say(k.toUpperCase() + " " + Array.prototype.map.call(arguments, String).join(" ").slice(0, 500)); } catch (_) {} return orig.apply(console, arguments); };
  });
  var W = window.Worker;
  if (W) window.Worker = function (url, opts) {
    say("worker start " + String(url).slice(-60));
    var w = new W(url, opts);
    w.addEventListener("error", function (e) { say("WORKER ERROR " + (e.message || "(no message)") + " " + (e.filename || "") + ":" + (e.lineno || "")); });
    return w;
  };
  document.addEventListener("DOMContentLoaded", function () { say("DOM ready"); });
  window.addEventListener("load", function () { say("window load"); });
  setInterval(function () {
    var t = document.body ? document.body.innerText.replace(/\\s+/g, " ").replace(/\\d+\\.\\ds .*/, "").slice(0, 60) : "";
    if (t !== say.last) { say.last = t; say("page text: " + (t || "(empty)")); }
  }, 1000);
})();
</script>
"""


def rename_suffixed(site: pathlib.Path) -> dict:
    """Rename assets called name_N.js to nameN.js, and every reference to them.

    Safari on an iPad refused to load assets/dist-5WwcIZ_2.js as a script from github.io (no error message, at
    0.0 s) although fetch() returned it intact and the same file loads from the live server, which points to a
    content-blocking rule on the address rather than to the file.  The names are content hashes, unique, so a plain
    text replacement is safe."""
    import re
    assets = site / "assets"
    names = {f.name: re.sub(r"_(\d+)\.js$", r"\1.js", f.name) for f in assets.glob("*_[0-9]*.js")
             if re.search(r"_\d+\.js$", f.name)}
    if not names:
        return names
    for new in names.values():
        assert not (assets / new).exists(), new
    for f in [site / "index.html", *assets.glob("*.js"), *assets.glob("*.css"), *site.glob("*.js")]:
        try:
            t = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        u = t
        for old, new in names.items():
            u = u.replace(old, new)
        if u != t:
            f.write_text(u, encoding="utf-8")
    for old, new in names.items():
        (assets / old).rename(assets / new)
    return names


def finish(site) -> None:
    site = pathlib.Path(site)
    print("renamed:", rename_suffixed(site))
    (site / "CLAUDE.md").unlink(missing_ok=True)
    (site / ".nojekyll").touch()
    index = site / "index.html"
    html = index.read_text()
    if "bp-debug" not in html:
        assert "<head>" in html
        index.write_text(html.replace("<head>", "<head>\n" + OVERLAY, 1))


if __name__ == "__main__":
    finish(sys.argv[1])

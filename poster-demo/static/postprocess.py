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


RETRY = """<script>
(function () {                // a module that fails to load is never retried by the browser: reload, a few times
  var key = "bp-retries", n = +(sessionStorage.getItem(key) || 0), debug = /[?&]debug=1/.test(location.search);
  function again() {
    if (debug || n >= 4) return;
    sessionStorage.setItem(key, n + 1);
    setTimeout(function () { location.reload(); }, 300 * (n + 1));
  }
  window.addEventListener("error", function (e) {
    var t = e.target; if (t && t.tagName === "SCRIPT" && t.type === "module") again();
  }, true);
  window.addEventListener("vite:preloadError", again);
  setTimeout(function () {
    var r = document.getElementById("root"); if (r && r.children.length) sessionStorage.removeItem(key);
  }, 30000);
})();
</script>
"""


def drop_modulepreload(html: str) -> tuple[str, int]:
    """Remove the <link rel="modulepreload"> tags.

    marimo's page asks for about 130 scripts at once this way.  Over HTTP/2 from GitHub Pages, Safari on an iPad
    failed one or two of them on every visit (a different one each time, at 0 ms, nothing transferred), and a module
    that failed once stays failed, so the page stayed blank.  Without the tags the same scripts load as the import
    graph asks for them, fewer at a time."""
    import re
    return re.subn(r'[ \t]*<link rel="modulepreload"[^>]*>\n?', "", html)


def finish(site) -> None:
    site = pathlib.Path(site)
    (site / "CLAUDE.md").unlink(missing_ok=True)
    (site / ".nojekyll").touch()
    index = site / "index.html"
    html = index.read_text()
    html, n = drop_modulepreload(html)
    print("modulepreload tags removed:", n)
    if "bp-debug" not in html:
        assert "<head>" in html
        html = html.replace("<head>", "<head>\n" + RETRY + OVERLAY, 1)
    index.write_text(html)


if __name__ == "__main__":
    finish(sys.argv[1])

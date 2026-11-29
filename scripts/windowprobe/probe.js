// One look at the page as an expression whose value is a JSON string: the map's canvas and
// container, whether a fresh canvas gets WebGL 2 or 1 (with its renderer and a clear read back),
// what record.js has recorded, and the resources the page has loaded. `drawn` is true when the last
// map frame read back holds two or more opaque colours (the world map's water and land).
(() => {
  const r = { at: new Date().toISOString(), href: location.href, ua: navigator.userAgent, dpr: devicePixelRatio };
  r.viewport = [innerWidth, innerHeight];
  const canvas = document.querySelector("canvas.maplibregl-canvas");
  r.canvas = canvas
    ? { width: canvas.width, height: canvas.height, cssWidth: canvas.clientWidth, cssHeight: canvas.clientHeight }
    : null;
  const container = document.querySelector(".maplibregl-map");
  r.container = container ? { className: container.className, children: container.children.length } : null;
  r.canvasCount = document.querySelectorAll("canvas").length;
  r.mapNote = Array.from(document.querySelectorAll("[class*='mapnote'], [class*='map-note'], [class*='note']"))
    .map((e) => e.textContent.trim())
    .filter((t) => t)
    .slice(0, 5);
  r.gl = {};
  for (const kind of ["webgl2", "webgl"]) {
    const fresh = document.createElement("canvas");
    fresh.width = 4;
    fresh.height = 4;
    const o = { ok: false };
    let created = null;
    const onError = (e) => (o.creationError = e.statusMessage || "webglcontextcreationerror");
    fresh.addEventListener("webglcontextcreationerror", onError);
    try {
      created = fresh.getContext(kind);
    } catch (e) {
      o.thrown = String(e);
    }
    if (created) {
      o.ok = true;
      o.vendor = created.getParameter(created.VENDOR);
      o.renderer = created.getParameter(created.RENDERER);
      o.version = created.getParameter(created.VERSION);
      const debug = created.getExtension("WEBGL_debug_renderer_info");
      if (debug) {
        o.unmaskedVendor = created.getParameter(debug.UNMASKED_VENDOR_WEBGL);
        o.unmaskedRenderer = created.getParameter(debug.UNMASKED_RENDERER_WEBGL);
      }
      o.maxTexture = created.getParameter(created.MAX_TEXTURE_SIZE);
      created.clearColor(1, 0, 0, 1);
      created.clear(created.COLOR_BUFFER_BIT);
      const pixel = new Uint8Array(4);
      created.readPixels(0, 0, 1, 1, created.RGBA, created.UNSIGNED_BYTE, pixel);
      o.clearReadBack = Array.from(pixel);
      o.lost = created.isContextLost();
      const lose = created.getExtension("WEBGL_lose_context");
      if (lose) lose.loseContext();
    }
    r.gl[kind] = o;
  }
  const rec = window.__neoProbe;
  r.recorder = rec ? { since: new Date(rec.since).toISOString(), frames: rec.frames, lastFrame: rec.lastFrame, read: rec.read } : null;
  r.errors = rec ? rec.errors : null;
  r.fetches = rec ? rec.fetches.slice(-40) : null;
  r.resources = performance
    .getEntriesByType("resource")
    .slice(-60)
    .map((e) => ({
      name: e.name.replace(location.origin, "").slice(0, 160),
      type: e.initiatorType,
      ms: Math.round(e.duration),
      status: e.responseStatus,
      bytes: e.decodedBodySize,
    }));
  const colours = rec && rec.read && rec.read.colours ? Object.keys(rec.read.colours) : [];
  r.drawn = colours.filter((c) => c.endsWith(",255")).length >= 2;
  return JSON.stringify(r);
})()

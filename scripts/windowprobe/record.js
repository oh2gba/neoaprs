// Put into a page before its own scripts (or later, then it sees only what follows): records the
// page's errors, failed and finished fetches, WebGL context events, CSP refusals, and after every
// animation frame in which the map's WebGL context drew, a 5x5 grid of the map canvas's pixels read in that same task,
// before the frame is shown and the drawing buffer cleared. probe.js reads window.__neoProbe.
(() => {
  if (window.__neoProbe) return;
  const rec = { since: Date.now(), errors: [], fetches: [], frames: 0, lastFrame: null, read: null };
  window.__neoProbe = rec;
  const keep = (list, item, most) => {
    list.push(item);
    if (list.length > most) list.splice(0, list.length - most);
  };
  const at = () => Date.now() - rec.since;
  const text = (v) => {
    try {
      return v instanceof Error ? `${v.name}: ${v.message}` : typeof v === "string" ? v : JSON.stringify(v);
    } catch {
      return String(v);
    }
  };
  const error = (kind, detail) => keep(rec.errors, { t: at(), kind, detail: String(detail).slice(0, 400) }, 60);

  addEventListener(
    "error",
    (e) => {
      const target = e.target;
      if (target && target !== window) error("resource", target.src || target.href || target.tagName);
      else error("error", `${e.message} at ${e.filename}:${e.lineno}`);
    },
    true,
  );
  addEventListener("unhandledrejection", (e) => error("rejection", text(e.reason)), true);
  addEventListener("securitypolicyviolation", (e) => error("csp", `${e.violatedDirective} ${e.blockedURI}`), true);
  for (const name of ["webglcontextlost", "webglcontextrestored", "webglcontextcreationerror"]) {
    addEventListener(name, (e) => error(name, e.statusMessage || ""), true);
  }
  for (const level of ["error", "warn"]) {
    const original = console[level].bind(console);
    console[level] = (...args) => {
      error(`console.${level}`, args.map(text).join(" "));
      original(...args);
    };
  }

  const originalFetch = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = String(input instanceof Request ? input.url : input).replace(location.origin, "");
    const headers = new Headers((init && init.headers) || (input instanceof Request ? input.headers : undefined));
    const item = { t: at(), url: url.slice(0, 160), range: headers.get("range"), status: null, ms: null };
    keep(rec.fetches, item, 120);
    const start = performance.now();
    try {
      const answer = await originalFetch(input, init);
      item.status = answer.status;
      item.ms = Math.round(performance.now() - start);
      return answer;
    } catch (e) {
      item.status = `failed: ${text(e)}`;
      throw e;
    }
  };

  const drew = new WeakSet();
  for (const kind of [window.WebGLRenderingContext, window.WebGL2RenderingContext]) {
    if (!kind) continue;
    for (const name of ["clear", "drawArrays", "drawElements", "drawArraysInstanced", "drawElementsInstanced"]) {
      const original = kind.prototype[name];
      if (!original) continue;
      kind.prototype[name] = function (...args) {
        drew.add(this);
        return original.apply(this, args);
      };
    }
  }
  let gl = null;
  const readMap = () => {
    const canvas = document.querySelector("canvas.maplibregl-canvas");
    if (!canvas) return;
    if (!gl || gl.canvas !== canvas) gl = canvas.getContext("webgl2") || canvas.getContext("webgl");
    if (!gl) {
      rec.read = { t: at(), error: "no context on the map canvas" };
      return;
    }
    if (!drew.has(gl)) return;
    drew.delete(gl);
    rec.frames += 1;
    rec.lastFrame = at();
    const w = gl.drawingBufferWidth;
    const h = gl.drawingBufferHeight;
    const pixel = new Uint8Array(4);
    const colours = new Map();
    for (let i = 0; i < 5; i++) {
      for (let j = 0; j < 5; j++) {
        const x = Math.floor(((i + 0.5) * w) / 5);
        const y = Math.floor(((j + 0.5) * h) / 5);
        gl.readPixels(x, y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
        const key = Array.from(pixel).join(",");
        colours.set(key, (colours.get(key) || 0) + 1);
      }
    }
    rec.read = { t: at(), w, h, lost: gl.isContextLost(), colours: Object.fromEntries(colours) };
  };
  const originalFrame = window.requestAnimationFrame.bind(window);
  window.requestAnimationFrame = (callback) =>
    originalFrame((time) => {
      callback(time);
      try {
        readMap();
      } catch (e) {
        rec.read = { t: at(), error: text(e) };
      }
    });
})();

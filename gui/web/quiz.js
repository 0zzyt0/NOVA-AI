/* NOVA AI · Puente con STAR CITIZEN QUIZ! (Ajustes › QUIZ!).
   Encender/apagar, puerto y clave de emparejamiento. La clave nunca se pinta en pantalla: solo se copia. */
(() => {
  "use strict";
  const $ = (q, r) => (r || document).querySelector(q);
  const T = (s, v) => (window.T ? window.T(s, v) : s.replace(/\{(\w+)\}/g, (m, k) => (v && k in v ? v[k] : m)));
  const call = (fn, args) => (typeof api === "function" ? api(fn, args) : Promise.reject(new Error("api")));
  const say = (text, kind) => { if (typeof toast === "function") toast(text, kind || ""); };
  if (!$("#qzOn")) return;

  function paint(st) {
    if (!st) return;
    $("#qzOn").checked = !!st.activo;
    if (document.activeElement !== $("#qzPort")) $("#qzPort").value = st.puerto;
    const chip = $("#qzChip");
    if (!st.activo) { chip.textContent = T("APAGADO"); chip.className = "chip"; }
    else if (st.escuchando) { chip.textContent = T("ESCUCHANDO"); chip.className = "chip ok"; }
    else { chip.textContent = T("ERROR"); chip.className = "chip bad"; }
    let msg = "";
    if (st.error) msg = "⚠ " + T(st.error);
    else if (st.escuchando) {
      msg = T("Escuchando en 127.0.0.1:{p}.", { p: st.puerto });
      if (st.frases) msg += " " + T("Frases dichas en esta sesión: {n}.", { n: st.frases });
      if (st.rechazadas) msg += " " + T("Peticiones rechazadas: {n}.", { n: st.rechazadas });
    }
    $("#qzMsg").textContent = msg;
  }

  async function refresh() {
    try { paint(await call("quiz_bridge")); } catch (e) { /* ventana recién abierta: se reintenta luego */ }
  }

  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch (e) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (e2) { ok = false; }
      ta.remove();
      return ok;
    }
  }

  $("#qzOn").addEventListener("change", async () => {
    try {
      const port = parseInt($("#qzPort").value, 10);
      paint(await call("quiz_bridge_set", { activo: $("#qzOn").checked, puerto: Number.isFinite(port) ? port : null }));
    } catch (e) { say(e.message, "bad"); refresh(); }
  });
  $("#qzPort").addEventListener("change", async () => {
    const port = parseInt($("#qzPort").value, 10);
    if (!Number.isFinite(port)) return refresh();
    try { paint(await call("quiz_bridge_set", { activo: $("#qzOn").checked, puerto: port })); } catch (e) { say(e.message, "bad"); refresh(); }
  });
  $("#btnQzCopy").addEventListener("click", async () => {
    try {
      const r = await call("quiz_bridge_key", { nueva: false });
      say((await copyText(r.clave)) ? T("Clave copiada. Pégala en STAR CITIZEN QUIZ!") : T("No se pudo copiar la clave"),
        "");
      paint(r.estado);
    } catch (e) { say(e.message, "bad"); }
  });
  $("#btnQzNew").addEventListener("click", async () => {
    if (!confirm(T("¿Crear una clave nueva? QUIZ! dejará de poder usar a Nova hasta que pegues la nueva."))) return;
    try {
      const r = await call("quiz_bridge_key", { nueva: true });
      say((await copyText(r.clave)) ? T("Clave nueva copiada. Pégala en STAR CITIZEN QUIZ!") : T("No se pudo copiar la clave"), "");
      paint(r.estado);
    } catch (e) { say(e.message, "bad"); }
  });
  $("#btnQzTest").addEventListener("click", async () => {
    try { await call("quiz_bridge_test"); } catch (e) { say(e.message, "bad"); }
  });

  refresh();
  setInterval(() => { if (!document.hidden && $("#qzMsg").offsetParent) refresh(); }, 5000);
})();

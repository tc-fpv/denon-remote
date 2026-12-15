/* Denon Remote card - custom Lovelace card for the denon_remote integration.
 * Usage:  type: custom:denon-remote-card
 *         prefix: office_denon_192_168_0_46_   # entity id part shared by all Denon Remote entities
 *         title: Denon AVR                     # optional
 */
const CH = [
  ["front_left_level", "Front L"], ["front_right_level", "Front R"], ["centre_level", "Centre"],
  ["subwoofer_level", "Sub"], ["surround_left_level", "Surr L"], ["surround_right_level", "Surr R"],
];
const SETTINGS = [
  { g: "Playback" },
  { d: "select", k: "input_source", n: "Input source" },
  { d: "select", k: "eco_mode", n: "Eco mode" },
  { g: "Tone" },
  { d: "switch", k: "tone_control", n: "Tone control" },
  { d: "number", k: "bass", n: "Bass" },
  { d: "number", k: "treble", n: "Treble" },
  { g: "Sound processing" },
  { d: "switch", k: "dynamic_eq", n: "Dynamic EQ" },
  { d: "select", k: "dynamic_volume", n: "Dynamic volume" },
  { d: "select", k: "reference_level", n: "Reference level" },
  { d: "select", k: "multeq", n: "MultEQ" },
  { d: "select", k: "dynamic_range_compression", n: "Dynamic range compression" },
  { d: "switch", k: "cinema_eq", n: "Cinema EQ" },
  { g: "Subwoofer" },
  { d: "number", k: "lfe_level", n: "LFE level" },
  { d: "switch", k: "subwoofer_output", n: "Subwoofer output" },
];

const CSS = `
:host{display:block}
ha-card{padding:16px;--acc:var(--primary-color,#03a9f4);--dim:var(--secondary-text-color,#9b9b9b);--line:var(--divider-color,#333);--tile:var(--secondary-background-color,#252525)}
.h{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:14px}
.t{font-size:1.15rem;font-weight:500}.s{font-size:.78rem;color:var(--dim)}
.pw{width:40px;height:40px;border-radius:50%;border:2px solid var(--line);background:var(--tile);color:var(--dim);cursor:pointer;display:grid;place-items:center;padding:0;transition:all .2s}
.pw.on{color:#fff;background:var(--acc);border-color:var(--acc);box-shadow:0 0 14px #03a9f488}
.pw svg{width:20px;height:20px}
.body{transition:opacity .25s}.standby .body{opacity:.3;pointer-events:none}
.selrow{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:16px}
select{background:var(--tile);color:var(--primary-text-color);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:inherit;font-size:.88rem;min-width:170px;cursor:pointer}
.rows{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}
.col{background:var(--tile);border-radius:10px;padding:12px 2px 8px;display:flex;flex-direction:column;align-items:center;gap:8px}
.cn{font-weight:500;font-size:.72rem;text-align:center;min-height:2.1em;display:flex;align-items:center;color:var(--dim)}
.cv{font-size:.76rem;font-variant-numeric:tabular-nums}
.col.off input,.col.off .cv{opacity:.35}.col.off input{cursor:not-allowed}
.col.off .cn{font-size:0;color:transparent}
.col.off .cn::before{content:"";display:block;width:20px;height:20px;border:2px solid #ff4d4f;border-radius:50%;background:linear-gradient(135deg,transparent 42%,#ff4d4f 42%,#ff4d4f 58%,transparent 58%)}
input[type=range]{-webkit-appearance:none;appearance:none;outline:none;cursor:pointer;border-radius:6px;--a:50%;--b:50%;background:linear-gradient(0deg,#3a3a3a var(--a),var(--acc) var(--a),var(--acc) var(--b),#3a3a3a var(--b))}
.rows input[type=range]{writing-mode:vertical-lr;direction:rtl;width:12px;height:180px}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:20px;height:20px;border-radius:50%;background:#fff;border:3px solid var(--acc);box-shadow:0 1px 5px #000a}
input[type=range]::-moz-range-thumb{width:14px;height:14px;border-radius:50%;background:#fff;border:3px solid var(--acc)}
.row{display:grid;grid-template-columns:64px 1fr 70px;align-items:center;gap:12px;margin-top:14px;padding-top:14px;border-top:1px solid var(--line)}
.row .cn{font-weight:500;font-size:.85rem;min-height:0;color:var(--primary-text-color)}
.row .cv{display:flex;align-items:center;justify-content:flex-end;gap:8px;font-size:.8rem}
.row input[type=range],.srow input[type=range]{writing-mode:horizontal-tb;direction:ltr;width:100%;height:12px;background:linear-gradient(90deg,#3a3a3a var(--a),var(--acc) var(--a),var(--acc) var(--b),#3a3a3a var(--b))}
.bal{margin-top:12px;padding-top:0;border-top:0}
.mute{width:20px;height:20px;border-radius:50%;border:2px solid #777;padding:0;cursor:pointer;flex:none;background:linear-gradient(135deg,transparent 42%,#777 42%,#777 58%,transparent 58%);transition:all .15s}
.mute.on{border-color:#ff4d4f;background:linear-gradient(135deg,transparent 42%,#ff4d4f 42%,#ff4d4f 58%,transparent 58%);box-shadow:0 0 8px #ff4d4f88}
.muted input{opacity:.4}
.lr{display:flex;align-items:center;gap:8px}.lr input{flex:1}
.lrb{width:26px;height:26px;border-radius:50%;border:1px solid var(--line);background:var(--tile);color:var(--dim);font:500 .75rem inherit;font-family:inherit;cursor:pointer;padding:0;flex:none}
.lrb:active{background:var(--acc);color:#fff}
details{margin-top:14px;border-top:1px solid var(--line)}
summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;padding:12px 2px 6px;font-weight:500;font-size:.9rem;user-select:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"";width:8px;height:8px;border-right:2px solid var(--dim);border-bottom:2px solid var(--dim);transform:rotate(45deg);transition:transform .2s;margin-right:4px}
details[open] summary::after{transform:rotate(-135deg)}
.gt{font-size:.68rem;text-transform:uppercase;letter-spacing:.12em;color:var(--dim);margin:14px 0 2px}
.srow{display:grid;grid-template-columns:1fr minmax(120px,170px) 58px;align-items:center;gap:12px;padding:8px 0;border-bottom:1px solid var(--line)}
.srow:last-child{border-bottom:0}
.sn{font-size:.88rem}.sv{text-align:right;font-size:.78rem;color:var(--dim);font-variant-numeric:tabular-nums}
.srow select{min-width:0;width:100%}.ctl{display:flex;justify-content:flex-end}
.tg{-webkit-appearance:none;appearance:none;width:40px;height:22px;border-radius:11px;background:#444;position:relative;cursor:pointer;transition:background .2s;margin:0}
.tg::after{content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:left .2s}
.tg:checked{background:var(--acc)}.tg:checked::after{left:21px}
@media(max-width:520px){.rows{grid-template-columns:repeat(3,1fr)}select{min-width:130px}.srow{grid-template-columns:1fr 130px 48px}}
`;

class DenonRemoteCard extends HTMLElement {
  setConfig(config) {
    this._cfg = { prefix: "office_denon_192_168_0_46_", title: "Denon AVR", ...config };
    this._built = false;
  }
  getCardSize() { return 8; }
  static getStubConfig() { return { prefix: "office_denon_192_168_0_46_" }; }

  id(domain, key) { return `${domain}.${this._cfg.prefix}${key}`; }
  st(domain, key) { return this._hass && this._hass.states[this.id(domain, key)]; }
  call(domain, service, key, data = {}) {
    this._hass.callService(domain, service, { entity_id: this.id(domain, key), ...data });
  }
  fmt(v, a) { const n = +v; return (n > 0 ? "+" : "") + n.toFixed(a === 0 ? 0 : 1) + " dB"; }
  paint(el) {
    const mn = +el.min, mx = +el.max, v = +el.value;
    const p = x => ((x - mn) / (mx - mn)) * 100 + "%";
    const zero = mn < 0 ? Math.min(0, v) : mn, hi = mn < 0 ? Math.max(0, v) : v;
    el.style.setProperty("--a", p(zero)); el.style.setProperty("--b", p(hi));
  }
  // bind a range input: live label, throttled service call, and drag guard
  bindRange(el, onValue, label) {
    let timer = null;
    el.addEventListener("pointerdown", () => (this._active = el));
    el.addEventListener("pointerup", () => (this._active = null));
    el.addEventListener("input", () => {
      this.paint(el); label(+el.value);
      clearTimeout(timer); timer = setTimeout(() => onValue(+el.value), 150);
    });
    el.addEventListener("change", () => { clearTimeout(timer); onValue(+el.value); });
  }
  setRange(el, st, lab, fmt) {
    if (!st) return;
    el.min = st.attributes.min; el.max = st.attributes.max; el.step = st.attributes.step || 1;
    if (el !== this._active && st.state !== "unavailable" && st.state !== "unknown") {
      el.value = st.state; this.paint(el);
    }
    lab.textContent = st.state === "unavailable" ? "n/a" : fmt(+st.state);
  }

  build() {
    const r = this.attachShadow ? (this.shadowRoot || this.attachShadow({ mode: "open" })) : this;
    const chHtml = CH.map(([k, n]) => `<div class=col data-k=${k}><input type=range min=-12 max=12 step=0.5 value=0><span class=cn>${n}</span><span class=cv></span></div>`).join("");
    const setHtml = SETTINGS.map(s => {
      if (s.g) return `<div class=gt>${s.g}</div>`;
      const c = s.d === "number" ? `<input type=range>` : s.d === "switch" ? `<input type=checkbox class=tg>` : `<select></select>`;
      return `<div class=srow data-k=${s.k} data-d=${s.d}><span class=sn>${s.n}</span><span class=ctl>${c}</span><span class=sv></span></div>`;
    }).join("");
    r.innerHTML = `<style>${CSS}</style><ha-card><div class=wrap>
      <div class=h><div><div class=t>${this._cfg.title}</div><div class=s id=sub>Speaker levels</div></div>
        <button class=pw id=pw title=Power><svg viewBox="0 0 24 24" fill=none stroke=currentColor stroke-width=2.4 stroke-linecap=round><path d="M12 3v8"/><path d="M6.4 6.8a8 8 0 1 0 11.2 0"/></svg></button></div>
      <div class=body>
        <div class=selrow><span>Surround mode</span><select id=mode></select></div>
        <div class=rows id=rows>${chHtml}</div>
        <div class=row id=volrow><span class=cn>Volume</span><span class=lr><button class=lrb data-v=-1 title="Volume down">&minus;</button><input type=range id=vol><button class=lrb data-v=1 title="Volume up">+</button></span><span class=cv><button class=mute id=mute title=Mute></button><span id=vv></span></span></div>
        <div class="row bal"><span class=cn>Balance</span><span class=lr><button class=lrb data-d=-1 title="One step left">L</button><input type=range id=bal><button class=lrb data-d=1 title="One step right">R</button></span><span class=cv id=bv></span></div>
        <details><summary>More settings</summary>${setHtml}</details>
      </div></div></ha-card>`;
    this._r = r; const $ = s => r.querySelector(s);

    $("#pw").onclick = () => this.call("switch", this.st("switch", "power")?.state === "on" ? "turn_off" : "turn_on", "power");
    $("#mode").onchange = e => this.call("select", "select_option", "surround_mode", { option: e.target.value });
    $("#mute").onclick = () => this.call("switch", "toggle", "mute");
    for (const [k] of CH) {
      const el = $(`[data-k=${k}] input`), lab = $(`[data-k=${k}] .cv`);
      this.bindRange(el, v => this.call("number", "set_value", k, { value: v }), v => (lab.textContent = this.fmt(v, 1)));
    }
    const vol = $("#vol");
    this.bindRange(vol, v => this.call("number", "set_value", "volume", { value: v }), v => ($("#vv").textContent = v));
    const bal = $("#bal");
    this.bindRange(bal, v => this.call("number", "set_value", "balance", { value: v }), v => ($("#bv").textContent = this.fmt(v, 1)));
    r.querySelectorAll(".lrb[data-v]").forEach(b => (b.onclick = () => {
      const step = +vol.step || 1;
      vol.value = Math.max(+vol.min, Math.min(+vol.max, +vol.value + step * +b.dataset.v));
      this.paint(vol); $("#vv").textContent = vol.value;
      this.call("number", "set_value", "volume", { value: +vol.value });
    }));
    r.querySelectorAll(".lrb[data-d]").forEach(b => (b.onclick = () => {
      const step = +bal.step || 0.5;
      bal.value = Math.max(+bal.min, Math.min(+bal.max, +bal.value + step * +b.dataset.d));
      this.paint(bal); $("#bv").textContent = this.fmt(+bal.value, 1);
      this.call("number", "set_value", "balance", { value: +bal.value });
    }));
    r.querySelectorAll(".srow").forEach(row => {
      const k = row.dataset.k, d = row.dataset.d, c = row.querySelector("input,select");
      if (d === "switch") c.onchange = () => this.call("switch", c.checked ? "turn_on" : "turn_off", k);
      if (d === "select") c.onchange = () => this.call("select", "select_option", k, { option: c.value });
      if (d === "number") this.bindRange(c, v => this.call("number", "set_value", k, { value: v }), v => (row.querySelector(".sv").textContent = this.fmt(v, 0)));
    });
    this._built = true;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) this.build();
    const r = this._r, $ = s => r.querySelector(s);
    const pwr = this.st("switch", "power"), on = pwr && pwr.state === "on";
    $("#pw").classList.toggle("on", !!on);
    r.querySelector(".wrap").classList.toggle("standby", !on);
    $("#sub").textContent = !pwr ? "Entities not found - check prefix" : on ? "Speaker levels" : "Standby";

    const mode = this.st("select", "surround_mode"), ms = $("#mode");
    if (mode) {
      const key = (mode.attributes.options || []).join("|");
      if (ms._k !== key) { ms._k = key; ms.innerHTML = (mode.attributes.options || []).map(o => `<option>${o}</option>`).join(""); }
      if (this._r.activeElement !== ms) ms.value = mode.state;
    }
    for (const [k] of CH) {
      const col = $(`[data-k=${k}]`), s = this.st("number", k);
      const off = !s || s.state === "unavailable";
      col.classList.toggle("off", off); col.querySelector("input").disabled = off;
      this.setRange(col.querySelector("input"), s, col.querySelector(".cv"), v => this.fmt(v, 1));
    }
    this.setRange($("#vol"), this.st("number", "volume"), $("#vv"), v => v);
    const mu = this.st("switch", "mute")?.state === "on";
    $("#mute").classList.toggle("on", mu); $("#volrow").classList.toggle("muted", mu);
    this.setRange($("#bal"), this.st("number", "balance"), $("#bv"), v => this.fmt(v, 1));

    r.querySelectorAll(".srow").forEach(row => {
      const k = row.dataset.k, d = row.dataset.d, s = this.st(d, k), c = row.querySelector("input,select");
      row.style.display = s ? "" : "none"; if (!s) return;
      if (d === "switch") c.checked = s.state === "on";
      if (d === "select") {
        const key = (s.attributes.options || []).join("|");
        if (c._k !== key) { c._k = key; c.innerHTML = (s.attributes.options || []).map(o => `<option>${o}</option>`).join(""); }
        if (r.activeElement !== c) c.value = s.state;
      }
      if (d === "number") this.setRange(c, s, row.querySelector(".sv"), v => this.fmt(v, 0));
    });
  }
}
customElements.define("denon-remote-card", DenonRemoteCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: "denon-remote-card", name: "Denon Remote", description: "Denon AVR controls (denon_remote integration)" });

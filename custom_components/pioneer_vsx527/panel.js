// Local Home Assistant panel. Only static markup and icon paths enter innerHTML.
const shapes = {
  menu:"M3 6h18M3 12h18M3 18h18",
  power:"M12 2v10 M6.5 5.5a9 9 0 1 0 11 0",
  edit:"M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4",
  mute:"M3 9h4l5-4v14l-5-4H3z M16 9l6 6M22 9l-6 6",
  minus:"M5 12h14", plus:"M5 12h14M12 5v14",
  save:"M4 12l5 5L20 6", reset:"M4 4v6h6M4 10a8 8 0 1 1 2 8",
  auto:"M2 12h3l3-8 5 16 3-8h6",
  standard:"M4 7v10M9 3v18M15 7v10M20 5v14",
  surround:"M8 5a8 8 0 0 0 0 14M16 5a8 8 0 0 1 0 14M12 9a3 3 0 1 0 .1 0",
};
const icon = name => '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+shapes[name]+'"/></svg>';
const modes = ["Auto / Direct", "Standard / ALC", "Advanced Surround"];
const labels = {
  up:"↑ Hoch",down:"↓ Runter",left:"← Links",right:"→ Rechts",enter:"OK",back:"Zurück",
  menu:"Menü",audio:"Audio",status:"Status",channel:"Kanalpegel",play:"Wiedergabe",
  pause:"Pause",stop:"Stopp",previous:"Vorheriger Titel",next:"Nächster Titel",
  forward:"Vorspulen",rewind:"Zurückspulen",display:"Anzeige",repeat:"Wiederholen",
  shuffle:"Zufall",program:"Programm",clear:"Eingabe löschen",edit:"Bearbeiten",class:"Klasse",
  control:"Steuerung",ipod_direct:"iPod Direct",retriever:"Sound Retriever",fm:"UKW",am:"MW",
  preset_next:"Sender +",preset_previous:"Sender −",tune_up:"Frequenz +",tune_down:"Frequenz −",
  mpx:"MPX",search:"PTY-Suche",direct_access:"Direkteingabe"
};
function choices(select, values, active) {
  const key = JSON.stringify(values);
  if (select.dataset.options !== key) {
    select.replaceChildren(...values.map(([id, label]) => new Option(label, id)));
    select.dataset.options = key;
  }
  select.value = active;
}
class PioneerPanel extends HTMLElement {
  constructor() {
    super();
    const root = this.attachShadow({mode:"open"});
    this.el = id => root.getElementById(id);
    const el = this.el;
    root.innerHTML = `<style>
:host{display:block;height:100%;overflow:auto;background:var(--primary-background-color,#101318);color:var(--primary-text-color,#e8ebee);font:15px/1.45 var(--primary-font-family,system-ui,sans-serif);--edge:var(--divider-color,#42464b);--hint:var(--secondary-text-color,#aeb5bf);--card:var(--card-background-color,#21242a);--accent:#5de7c5}
*{box-sizing:border-box}
[hidden]{display:none!important}
header,section,.row,.keys,.range,.head{display:flex;align-items:center;gap:12px}
header{height:60px;padding:0 16px;border-bottom:1px solid var(--edge);background:var(--card)}
header button{background:transparent;border:0;padding:6px;min-height:36px}
header strong{font-size:18px;font-weight:550}
main{width:min(810px,100%);margin:0 auto;padding:clamp(12px,3vw,30px) 16px 70px}
section,details,.notice{display:block;margin:14px 0;background:var(--card);border:1px solid var(--edge);border-radius:18px;padding:20px}
.hero{margin-top:0;background:linear-gradient(125deg,#202c35,#10181e 72%);color:#f4f8fa;border-color:#37454f;padding:clamp(20px,4vw,32px);box-shadow:0 8px 26px #0001}
.head{justify-content:space-between}
.small,small{font-size:13px;color:var(--hint)}
h2{font-size:17px;font-weight:600;margin:0}
.model{font-size:13px;letter-spacing:1.9px;font-weight:650;color:#acbdc7}
#status{display:inline-flex;align-items:center;gap:7px;color:#c9d5db;font-size:13px;margin-left:auto}
#status:before{content:"";width:8px;height:8px;border-radius:100%;background:#90a0aa}
.on #status:before{background:var(--accent);box-shadow:0 0 10px #5de7c580}
#power{border-radius:50%;min-height:48px;width:48px;border:1px solid #53616b;background:#ffffff09;color:#fff}
.on #power{color:var(--accent);border-color:#5de7c566}
.hero .readout{display:grid;grid-template-columns:1fr auto;gap:10px;margin:20px 0 24px;align-items:end}
.readout .caption{color:#a7b9c3;font-size:12px;letter-spacing:1.6px;text-transform:uppercase;margin-bottom:4px}
#active,#level{font-size:clamp(32px,5vw,47px);font-weight:550;letter-spacing:-1px;line-height:1.16;overflow-wrap:anywhere}
#level{font-variant-numeric:tabular-nums;color:var(--accent);text-align:right}
#level small{color:#a7b9c3;font-size:16px;letter-spacing:0}
#hardware{display:block;margin-top:3px;color:#b1c6ce;font-size:13px}
button,input,select{font:inherit;color:inherit;min-width:0}
button,select,input[type=text]{min-height:46px;padding:10px 14px;border:1px solid var(--edge);background:var(--card);border-radius:11px}
button,select,summary,input[type=range]{cursor:pointer}
button{display:inline-flex;gap:9px;justify-content:center;align-items:center;font-weight:500;line-height:1.25}
button:disabled,select:disabled,input:disabled{opacity:.42;cursor:default}
button:hover:not(:disabled),summary:hover{filter:brightness(1.15);background-color:color-mix(in srgb,currentColor 7%,transparent)}
button:active:not(:disabled){transform:translateY(1px)}
:focus-visible{outline:2px solid #16ae98;outline-offset:3px}
svg{height:22px;width:22px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex-shrink:0}
#device{max-width:45%;margin-left:auto}
.hero select,.hero button:not(#power){background:#ffffff0b;border-color:#53616b;color:#f5f8fc}
.hero select{flex:1;font-size:16px;height:50px}
.hero option{background:#1d2730;color:#f5f8fc}
.hero button:not(#power):hover:not(:disabled){background:#ffffff20}
.range{gap:10px;margin-top:20px;padding-top:20px;border-top:1px solid #ffffff20}
.range button{padding:9px;min-width:44px}
.range #mute[aria-pressed=true]{color:#ffb692;background:#ffb69220}
input[type=range]{width:100%;margin:0;accent-color:var(--accent);height:38px;flex:1}
.keys{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:16px 0 8px}
.keys button{flex-direction:column;min-height:80px;text-align:center;padding:10px 4px;font-size:14px}
.keys svg{color:var(--primary-color,#31c8b1);height:25px;width:25px}
summary{font-size:16px;font-weight:550;cursor:pointer}
#names{display:grid;grid-template-columns:1fr 1fr;gap:16px 24px;margin-top:16px}
#names label{display:block;font-size:13px;font-weight:550;margin-bottom:5px}
#names .row{gap:6px}
#names input{width:100%;flex:1}
#names button{padding:8px;min-width:40px}
#names button:first-of-type:not(:disabled){color:var(--primary-color,#32bdab)}
#extra{display:grid;grid-template-columns:repeat(auto-fit,minmax(116px,1fr));gap:8px}
#extra button{font-size:14px;padding:8px}
#hint{margin:0 0 12px;color:var(--hint);font-size:14px}
#message{position:sticky;bottom:10px;display:block;padding:12px 16px;background:#233940;color:#fff;border-radius:12px;box-shadow:0 3px 14px #0004}
#message.error{background:#862b35}
@media(max-width:600px){main{padding:12px 10px 45px}section,details,.hero{padding:16px}#names{grid-template-columns:1fr}.row,.head,.range{gap:7px}.model{font-size:11px}.range button{min-width:37px;padding:6px}.keys{gap:6px}.keys button{font-size:13px}.caption{font-size:10px!important}#edit span{display:none}header strong{font-size:16px}}
</style>
      <header><button id="nav" aria-label="Menü öffnen">${icon("menu")}</button>
        <strong>Pioneer VSX-527</strong><select id="device" aria-label="Receiver" hidden></select>
      </header>
      <main>
        <div id="empty" class="notice">Warte auf den Receiver …</div>
        <div id="controls" hidden>
          <section class="hero" id="hero">
            <div class="head"><div class="model">PIONEER &nbsp; VSX-527</div><span id="status"></span>
              <button id="power" aria-label="Ein oder aus">${icon("power")}</button></div>
            <div class="readout"><div><div class="caption">Aktiver Eingang</div>
              <div id="active" aria-live="polite"></div></div>
              <div><div class="caption">Lautstärke</div><div id="level"><span id="value"></span><small> / 80</small></div></div>
            </div>
            <div class="row"><select id="source" aria-label="Eingang wählen"></select>
              <button id="edit" aria-label="Eingänge umbenennen">${icon("edit")}<span>Umbenennen</span></button></div>
            <div class="range">
              <button id="minus" aria-label="Leiser">${icon("minus")}</button>
              <input id="volume" type="range" min="0" max="80" step="1" aria-label="Lautstärke">
              <button id="plus" aria-label="Lauter">${icon("plus")}</button>
              <button id="mute" aria-label="Stummschalten" aria-pressed="false">${icon("mute")}</button>
            </div>
          </section>
          <section><h2>Klangmodus</h2><div class="keys" id="modes">
            ${modes.map((name,i)=>'<button>'+icon(["auto","standard","surround"][i])+name+'</button>').join("")}
          </div><small>Jeder Druck schaltet die jeweilige Gruppe weiter. Den aktiven Modus zeigt der Receiver am Gerät an.</small></section>
          <details id="aliases"><summary>Eingänge umbenennen</summary>
            <p class="small">Die Namen gelten in Home Assistant. Mit dem Pfeil stellst du die ursprüngliche Bezeichnung wieder her.</p>
            <div id="names"></div></details>
          <details id="tests"><summary>Weitere Fernbedienungstasten testen</summary>
            <p class="small">Diese Tasten sind am VSX-527 ungeprüft. Sie hängen von Quelle und Zubehör ab. Prüfe die Wirkung am Gerät.</p>
            <div id="extra"></div></details>
          <output id="message" hidden></output>
        </div>
      </main>`;
    el("nav").onclick = () => this.dispatchEvent(new CustomEvent("hass-toggle-menu",{bubbles:true,composed:true}));
    el("device").onchange = () => {this.player = el("device").value; this.render();};
    el("source").onchange = () => this.media("select_source",{source:el("source").value});
    el("power").onclick = () => this.media(this.on ? "turn_off" : "turn_on");
    el("minus").onclick = () => this.media("volume_down");
    el("plus").onclick = () => this.media("volume_up");
    el("mute").onclick = () => this.media("volume_mute",{is_volume_muted:!this.attrs.is_volume_muted});
    el("volume").oninput = () => {this.dragging = true; el("value").textContent = el("volume").value;};
    el("volume").onchange = () => {
      this.dragging = false;
      this.media("volume_set",{volume_level:Number(el("volume").value)/80});
    };
    el("volume").onpointercancel = () => {this.dragging = false; this.render();};
    el("edit").onclick = () => {
      el("aliases").open = true;
      const item = this.editors?.get(this.attrs.vsx527_input) || this.editors?.values().next().value;
      item?.input.focus(); item?.input.select();
    };
  }

  set hass(value) {
    this.ha = value;
    if (this.last === value.states) return;
    this.last = value.states;
    this.render();
  }

  message(text, error=false) {
    const msg = this.el("message");
    msg.textContent = text; msg.hidden = false;
    msg.classList.toggle("error",error);
    clearTimeout(this.timer);
    this.timer = setTimeout(()=>msg.hidden=true, error ? 8500 : 4000);
  }

  async send(domain, action, entity, params={}, note="") {
    if (!entity || this.busy) return;
    this.busy = true;
    const pending = setTimeout(()=>this.message("Warte auf Rückmeldung …"),900);
    this.render();
    try {
      await this.ha.callService(domain, action, {entity_id:entity,...params});
      if (note) this.message(note);
      else this.el("message").hidden = true;
    } catch (e) {
      this.message(e.message || "Aktion fehlgeschlagen. Prüfe den Receiver.",true);
    } finally {
      clearTimeout(pending); this.busy = false; this.render();
    }
  }

  media(action, params) {
    return this.send("media_player",action,this.player,params);
  }

  render() {
    const el = this.el;
    const all = Object.values(this.ha.states).filter(s=>s.attributes.vsx527_id);
    const players = all.filter(s=>s.entity_id.startsWith("media_player."));
    const p = players.find(s=>s.entity_id===this.player) || players[0];
    el("empty").hidden = !!p; el("controls").hidden = !p;
    if (!p) {el("empty").textContent = "Kein Pioneer-Receiver verfügbar. Prüfe die Integration unter Geräte & Dienste."; return;}
    this.player = p.entity_id;
    const a = this.attrs = p.attributes;
    const related = all.filter(s=>s.attributes.vsx527_id===a.vsx527_id);
    choices(el("device"), players.map(s=>[s.entity_id,s.attributes.friendly_name || s.entity_id]),this.player);
    el("device").hidden = players.length<2;
    el("device").disabled = !!this.busy;
    const on = this.on = ["on","idle","paused","playing"].includes(p.state);
    const off = p.state==="off";
    const block = !on || !!this.busy;
    el("hero").classList.toggle("on",on);
    el("status").textContent = on ? (a.is_volume_muted?"Stumm":"Ein") : off ? "Standby" : "Nicht verfügbar";
    el("power").disabled = !!this.busy || (!on && !off);
    el("power").setAttribute("aria-label",on?"Ausschalten":"Einschalten");
    const names = a.vsx527_inputs || {};
    const raw = a.vsx527_input;
    const selected = names[raw] || raw || a.source;
    el("active").textContent = on ? selected || "Unbekannt" : "–";
    const sources = Object.entries(names).map(([port,name])=>[name,port===name?name:name+" · "+port]);
    if (!on || !selected || !Object.hasOwn(names,raw)) sources.unshift(["",on && selected ? selected : "Eingang wählen"]);
    choices(el("source"),sources,on && names[raw] ? selected : "");
    el("source").disabled = block;
    const volume = Number.isFinite(a.volume_level) ? Math.round(a.volume_level*80) : null;
    if (!this.dragging) {
      el("volume").value = volume ?? 0;
      el("value").textContent = on && volume!==null ? volume : "–";
    }
    for(const id of ["minus","plus","volume"]) el(id).disabled = block || volume===null;
    el("mute").disabled = block || typeof a.is_volume_muted!=="boolean";
    el("mute").setAttribute("aria-pressed",String(!!a.is_volume_muted));
    el("mute").setAttribute("aria-label",a.is_volume_muted?"Ton einschalten":"Stummschalten");
    [...el("modes").children].forEach((btn,i)=>{
      const key = related.find(s=>s.entity_id.startsWith("button.") && s.attributes.vsx527_mode_key===modes[i]);
      btn.disabled = block || !key || key.state==="unavailable";
      btn.onclick = ()=>this.send("button","press",key.entity_id,{},modes[i]+" gesendet · Modus am Gerät ablesen");
    });
    this.renderNames(related);
    const remote = related.find(s=>s.entity_id.startsWith("remote."));
    const keys = (remote?.attributes.vsx527_keys || []).filter(key=>!modes.includes(key));
    el("tests").hidden = !keys.length;
    const sig = JSON.stringify([remote?.entity_id,keys]);
    if(this.lastKeys!==sig){
      this.lastKeys=sig;
      el("extra").replaceChildren(...keys.map(key=>{
        const btn = document.createElement("button");
        btn.textContent = labels[key] || key;
        btn.onclick = ()=>this.send("remote","send_command",remote.entity_id,{command:[key]},"Taste gesendet · Wirkung am Gerät prüfen");
        return btn;
      }));
    }
    for(const button of el("extra").children) button.disabled=block;
  }

  renderNames(related) {
    const el=this.el;
    const entries=related.filter(s=>s.entity_id.startsWith("text.") && s.attributes.vsx527_port);
    el("edit").hidden=el("aliases").hidden=!entries.length;
    const signature=JSON.stringify(entries.map(s=>s.entity_id));
    if (signature!==this.lastNames) {
      this.lastNames=signature;
      this.editors=new Map();
      el("names").replaceChildren();
      for(const entry of entries){
        const port=entry.attributes.vsx527_port;
        const row=document.createElement("div");
        row.innerHTML='<label></label><div class="row"><input type="text" maxlength="40"><button>'+icon("save")+'</button><button>'+icon("reset")+'</button></div>';
        const input=row.querySelector("input");
        const [save,reset]=row.querySelectorAll("button");
        const label=row.querySelector("label");
        input.id=label.htmlFor="port-"+this.editors.size;
        label.textContent=port;
        save.title=port+" speichern"; reset.title=port+" zurücksetzen";
        save.setAttribute("aria-label",save.title); reset.setAttribute("aria-label",reset.title);
        const item={input,save,reset,dirty:false};
        this.editors.set(port,item);
        input.oninput=()=>{item.dirty=true; save.disabled=!!this.busy;};
        input.onkeydown=e=>{
          if(e.key==="Enter") save.click();
          if(e.key==="Escape"){item.dirty=false; this.render();}
        };
        const apply=async name=>{
          if(this.busy) return;
          const collision=Object.entries(this.attrs.vsx527_inputs).some(([k,v])=>
            k!==port && [k,v].some(s=>s.toLowerCase()===name.toLowerCase()));
          if(collision){this.message("Dieser Name ist bereits belegt.",true);return;}
          await this.send("text","set_value",entry.entity_id,{value:name},"Eingangsname gespeichert");
          if(!el("message").classList.contains("error")){item.dirty=false;this.render();}
        };
        save.onclick=()=>apply(input.value.trim()||port);
        reset.onclick=()=>apply(port);
        el("names").append(row);
      }
    }
    for(const entry of entries){
      const port=entry.attributes.vsx527_port;
      const item=this.editors.get(port);
      if(!item.dirty) item.input.value=entry.state;
      item.save.disabled=!!this.busy || !item.dirty;
      item.reset.disabled=!!this.busy || (entry.state===port && !item.dirty);
    }
  }
}

if (!customElements.get("vsx527-panel")) customElements.define("vsx527-panel",PioneerPanel);

// Lightweight DOM contract test; NOT a browser layout or real iframe test.
const assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path");
const html=fs.readFileSync(path.join(__dirname,"../../views/setup/index.html"),"utf8");
const ids=new Map();
class Element{
 constructor(id){this.id=id;this._value="";this.hidden=false;this.disabled=false;this.options=[];this.checked=false;this.handlers={}}
 get value(){return this._value}
 set value(v){this._value=v}
 replaceChildren(){this.options=[];this._value=""}
 append(el){this.options.push(el);if(this.options.length===1)this._value=el.value}
 addEventListener(name,fn){this.handlers[name]=fn}
 focus(){this.focused=true}
 select(){this.selected=true}
}
for(const item of html.matchAll(/id="([^"]+)"/g))ids.set(item[1],new Element(item[1]));
const jwt=new Element("jwt"),api=new Element("api_key");jwt.value="jwt";api.value="api_key";jwt.checked=true;
const radios=[jwt,api];
Object.defineProperty(jwt,"checked",{get(){return this._checked},set(v){this._checked=v;if(v)api._checked=false}});jwt.checked=true;
Object.defineProperty(api,"checked",{get(){return this._checked},set(v){this._checked=v;if(v)jwt._checked=false}});api.checked=false;
const state={mode:"jwt",host:"",developer:"",project:"",credential:"",active:null,draft:null,has_api_key:false};
const draft={id:"a".repeat(64),pem:"-----BEGIN PUBLIC KEY-----\nTEST\n-----END PUBLIC KEY-----"};
let gen=0,calls=[];
const bridge={
 async ready(){return {theme:"dark"}},onContext(){},
 async apiGet(endpoint){assert.equal(endpoint,"auth/state");return {...state}},
 async apiPost(endpoint,payload){calls.push({endpoint,payload});
   if(endpoint==="auth/generate"){gen++;state.draft={...draft,id:String(gen).repeat(64)};return {...state}}
   if(endpoint==="auth/test")return {place:"广州",hours:12};
   if(endpoint==="auth/save"){state.mode=payload.mode;state.host=payload.host;state.credential=payload.credential;if(payload.mode==="jwt"){state.active=state.draft;state.draft=null}else state.has_api_key=true;return {...state}}
   throw Error(endpoint);
 }
};
const document={documentElement:{dataset:{}},getElementById:id=>ids.get(id),createElement:id=>new Element(id),querySelector:q=>q.endsWith(":checked")?radios.find(r=>r.checked):radios.find(r=>q.includes('value="'+r.value+'"')),querySelectorAll:()=>[...ids.values(),...radios],execCommand:()=>false};
const window={};
const delayed=process.argv.includes("--delayed");
if(!delayed)window.AstrBotPluginView=bridge;
const ctx=vm.createContext({window,document,navigator:{clipboard:{writeText:async()=>{throw Error("sandbox")}}},setTimeout:(fn,ms)=>{if(ms===100){window.AstrBotPluginView=bridge;queueMicrotask(fn)}return 0},console,Promise,Error});
vm.runInContext(html.split("<script>")[1].split("</script>")[0],ctx);
const el=id=>ids.get(id),tick=()=>new Promise(resolve=>setImmediate(resolve));
async function main(){
 await tick();assert.equal(el("savedStatus").textContent,"尚未配置");assert.equal(document.documentElement.dataset.theme,"dark");
 await el("generate").onclick();await tick();assert.equal(gen,1);assert.match(el("publicKey").value,/BEGIN PUBLIC KEY/);
 await el("copy").onclick();assert(el("publicKey").selected);assert.match(el("status").textContent,/Ctrl\+C/);
 el("rotate").onclick();assert.equal(gen,1);assert.equal(el("confirmRotate").hidden,false);
 el("cancelGenerate").onclick();assert.equal(gen,1);assert.equal(el("confirmRotate").hidden,true);
 el("rotate").onclick();await el("confirmGenerate").onclick();await tick();assert.equal(gen,2);
 for(const [id,v] of [["host","qa.qweatherapi.com"],["developer","QTEST"],["project","project"],["credential","kid"],["apiKey","not-for-jwt"]])el(id).value=v;
 assert(el("save").disabled);await el("test").onclick();await tick();assert.equal(el("save").disabled,false);assert.equal(calls.at(-1).payload.api_key,"");
 el("form").handlers.input();assert(el("save").disabled);
 await el("test").onclick();await tick();await el("save").onclick();await tick();assert.equal(el("savedStatus").textContent,"已有配置");
 api.checked=true;el("form").handlers.input();assert(!el("apiPanel").hidden);el("apiKey").value="test";
 await el("test").onclick();await tick();await el("save").onclick();await tick();assert.match(el("apiKey").placeholder,/已保存/);
 console.log("Simulated DOM: generation, inline rotation, clipboard fallback, test/save gating, JWT and API Key flows passed");
}
main().catch(e=>{console.error(e);process.exitCode=1});

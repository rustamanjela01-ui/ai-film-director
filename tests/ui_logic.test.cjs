/* Optional Node 18+ logic smoke tests. This is not a real browser render. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {spawn} = require("node:child_process");
const root = path.resolve(__dirname, "..");
const sleep = ms => new Promise(r => setTimeout(r, ms));

class Element {
  constructor(tag = "div") {
    this.tag = tag;
    this.children = [];
    this.style = {};
    this.events = {};
    this.value = "";
    this.textContent = "";
    this.hidden = false;
    this.disabled = false;
    const set = new Set();
    this.classList = {
      add: k => set.add(k), remove: k => set.delete(k), contains:k=>set.has(k),
      toggle: (k,on) => on === undefined ? (set.has(k) ? (set.delete(k),false) : (set.add(k),true)) : (on ? set.add(k) : set.delete(k),!!on)
    };
  }
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;}
  setAttribute(key,val){this[key]=val;}
  addEventListener(key,fn){this.events[key]=fn;}
  click(){if (!this.disabled) return this.events.click?.();}
  remove(){}
}
async function main() {
  const child = spawn(process.env.PYTHON || "python", ["-m","film_director","editor","--no-browser"], {cwd:root,stdio:["ignore","pipe","pipe"]});
  try {
    const url = await new Promise((resolve,reject)=>{
      const timeout=setTimeout(()=>reject(Error("Server start timeout")),5000);
      child.stdout.on("data", d=>{
        const match=d.toString().match(/http:\/\/127\.0\.0\.1:\d+/);
        if(match){clearTimeout(timeout);resolve(match[0]);}
      });
      child.on("error",reject);
      child.on("exit",code=>reject(Error("Server exited: "+code)));
    });
    const html=await (await fetch(url)).text();
    const token=html.match(/<meta name="editor-token" content="([^"]+)"/)[1];
    const map=new Map();
    const get=id=>{if(!map.has(id))map.set(id,new Element());return map.get(id);};
    const document={
      querySelector:()=>({content:token}),
      getElementById:get, createElement:t=>new Element(t),body:new Element("body")
    };
    const ctx=vm.createContext({
      document,window:{confirm:()=>true,addEventListener(){}},confirm:()=>true,
      fetch:(uri,opts={})=>fetch(url+uri,{...opts,headers:{...opts.headers,Origin:url}}),
      setTimeout,clearTimeout,URL,Blob,console,structuredClone
    });
    const code=fs.readFileSync(path.join(root,"film_director/web/editor.js"),"utf8");
    vm.runInContext(code,ctx);
    const run=js=>vm.runInContext(js,ctx);
    async function until(test, label) {
      for(let i=0;i<100;i++){if(run(test))return;await sleep(30);}
      throw Error("Timed out: "+label);
    }
    await until("findings?.errors === 0 && findings?.warnings === 0","clean example");
    assert.equal(get("shots-list").children.length,3);
    await run('loadSample("/api/broken", false)');
    await until("findings?.errors === 3 && findings?.warnings === 1","broken example");
    assert.equal(get("export-csv").disabled,true);
    run('selectShot(1); current().start_frame=72; changed();');
    get("copy-previous").click();
    run("selectShot(2)");
    get("copy-previous").click();
    await until("findings?.errors === 0 && findings?.warnings === 0","repair");
    assert.equal(get("export-csv").disabled,false);
    get("add-shot").click();
    run('current().action="Looks toward the window"; current().camera="Medium shot"; changed();');
    await until("findings?.errors === 0 && plan.shots.length===4","added shot");
    assert.equal(run("plan.target_frames"),240);
    run("globalThis.savedFile=null; download=(blob,name)=>{globalThis.savedFile={blob,name};};");
    get("save-plan").click();
    const saved=JSON.parse(await ctx.savedFile.blob.text());
    assert.equal(saved.shots.length,4);
    assert.equal(saved.target_frames,240);
    await run("exportCSV()");
    assert.match(await ctx.savedFile.blob.text(),/out_exclusive/);
    await run('loadSample("/api/template",true)');
    await until("findings?.warnings === 16","new plan");
    run("loadPlan("+JSON.stringify(saved)+")");
    await until("findings?.errors === 0","restore JSON");
    run("move(1)");
    assert.equal(run("plan.shots[1].id"),"S01");
    run("deleteShot()");
    assert.equal(run("plan.shots.length"),3);
    run("reflow(); changed(true)");
    await until("findings!==null","reflow");
    assert.equal(run("plan.shots[0].start_frame"),0);
    assert.equal(run("plan.shots[1].start_frame"),run("plan.shots[0].end_frame"));
    console.log("UI logic passed: demo, repair, add, save, CSV, new, restore, reorder, delete, reflow.");
  } finally {
    child.kill();
  }
}
main().catch(e=>{console.error(e);process.exitCode=1;});

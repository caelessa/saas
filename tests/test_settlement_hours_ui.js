// Exercise the actual input handler with mocked DOM/fetch; no browser or network.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const handlers = {};
const values = {};
const status = {}, panel = {hidden:true}, fallback = {};
const form = {action:'/repasses/conferir-horas/1',elements:{
  weekly:{value:'900'},paid:{value:'',name:'paid'},confirmed:{required:true}
},addEventListener:(name,fn)=>handlers[name]=fn};
const root = {querySelector(selector){
  if(selector==='form') return form;
  if(selector==='[data-hours-status]') return status;
  if(selector==='[data-hours-result]') return panel;
  if(selector==='[data-hours-fallback]') return fallback;
  return values[selector] ||= {};
}};
let calls=0, queued, resolve;
const context={document:{querySelectorAll:()=>[root]},window:{fetch:true,AbortController:true},
  AbortController,FormData:class {set(k,v){assert.equal(k,'automatic');assert.equal(v,'1');}},
  setTimeout:fn=>{queued=fn;return 1;},clearTimeout:()=>{queued=null;},
  fetch:async()=>{calls++;return {ok:true,json:()=>new Promise(r=>resolve=r)};}};
(async()=>{
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../static/settlement_hours.js'),'utf8'),context);
  assert.equal(calls,0);assert.equal(fallback.hidden,true);
  form.elements.paid.value='710,89';
  handlers.input({target:form.elements.paid});
  assert.equal(panel.hidden,true);assert.equal(calls,0);
  const pending=queued();await new Promise(setImmediate);assert.equal(calls,1);
  resolve({result:{hours:6,remaining_minutes:10,expected:'738.00',paid:'710.89',difference:'27.11',hourly:'4.39'}});
  await pending;
  assert.equal(panel.hidden,false);
  assert.equal(values['[data-hours-value="duration"]'].textContent,'6h10min');
  form.elements.paid.value='';handlers.input({target:form.elements.paid});
  assert.equal(panel.hidden,true);assert.equal(queued,null);
  // A stale response cannot restore a result after a newer edit.
  form.elements.paid.value='700';handlers.input({target:form.elements.paid});
  const stale=queued();await new Promise(setImmediate);
  form.elements.paid.value='';handlers.input({target:form.elements.paid});
  resolve({result:{hours:1,remaining_minutes:0}});await stale;
  assert.equal(panel.hidden,true);
  console.log('automatic input, clearing and stale response: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});

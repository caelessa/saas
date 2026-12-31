// Exercise the actual input handler with mocked DOM/fetch; no browser or network.
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const handlers = {}, fieldHandlers = {}, windowHandlers = {};
const values = {};
const status = {}, panel = {hidden:true}, fallback = {};
const save = {hidden:true,elements:{token:{value:''},confirmed:{checked:false}},addEventListener:(name,fn)=>handlers['save:'+name]=fn};
const form = {action:'/repasses/conferir-horas/1',elements:{
  weekly:{value:'900',addEventListener:(name,fn)=>fieldHandlers['weekly:'+name]=fn},paid:{value:'',name:'paid',addEventListener:(name,fn)=>fieldHandlers['paid:'+name]=fn},confirmed:{required:true}
},addEventListener:(name,fn)=>handlers[name]=fn};
const root = {querySelector(selector){
  if(selector==='form') return form;
  if(selector==='[data-hours-status]') return status;
  if(selector==='[data-hours-result]') return panel;
  if(selector==='[data-hours-fallback]') return fallback;
  if(selector==='[data-hours-save]') return save;
  return values[selector] ||= {};
}};
let calls=0, queued, resolve, interval;
const context={document:{querySelectorAll:()=>[root],addEventListener:()=>{},hidden:false},window:{fetch:true,AbortController:true,addEventListener:(name,fn)=>windowHandlers[name]=fn,setInterval:fn=>{interval=fn;}},
  AbortController,FormData:class {set(k,v){assert.equal(k,'automatic');assert.equal(v,'1');}},
  setTimeout:fn=>{queued=fn;return 1;},clearTimeout:()=>{queued=null;},
  fetch:async()=>{calls++;return {ok:true,json:()=>new Promise(r=>resolve=r)};}};
(async()=>{
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../static/settlement_hours.js'),'utf8'),context);
  assert.equal(calls,0);assert.equal(fallback.hidden,true);
  form.elements.paid.value='710,89';
  fieldHandlers['paid:input']();
  assert.equal(panel.hidden,true);assert.equal(calls,0);
  const pending=queued();await new Promise(setImmediate);assert.equal(calls,1);
  resolve({save_token:'signed',result:{hours:6,remaining_minutes:10,expected:'738.00',paid:'710.89',difference:'27.11',hourly:'4.39'}});
  await pending;
  assert.equal(panel.hidden,false);assert.equal(save.hidden,false);assert.equal(save.elements.token.value,'signed');
  assert.equal(values['[data-hours-value="duration"]'].textContent,'6h10min');
  form.elements.paid.value='';fieldHandlers['paid:input']();
  assert.equal(panel.hidden,true);assert.equal(save.hidden,true);assert.equal(save.elements.token.value,'');assert.equal(queued,null);
  // A stale response cannot restore a result after a newer edit.
  form.elements.paid.value='700';fieldHandlers['paid:input']();
  const stale=queued();await new Promise(setImmediate);
  form.elements.paid.value='';fieldHandlers['paid:input']();
  resolve({result:{hours:1,remaining_minutes:0}});await stale;
  assert.equal(panel.hidden,true);
  // Chrome can restore inputs after script initialization with no input event.
  form.elements.paid.value='710,89';interval();
  assert.equal(typeof queued,'function');
  const restored=queued();await new Promise(setImmediate);
  resolve({save_token:'signed',result:{hours:6,remaining_minutes:10,expected:'738.00',paid:'710.89',difference:'27.11',hourly:'4.39'}});
  await restored;
  assert.equal(panel.hidden,false);assert.equal(save.hidden,false);assert.equal(save.elements.token.value,'signed');
  const count=calls;queued=null;interval();interval();
  assert.equal(queued,null);assert.equal(calls,count);
  form.elements.paid.value='720';fieldHandlers['paid:change']();
  assert.equal(panel.hidden,true);assert.equal(typeof queued,'function');
  console.log('automatic input, change, silent restoration, clearing and stale response: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});

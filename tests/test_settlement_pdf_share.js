const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const source = fs.readFileSync(require('node:path').join(__dirname, '../static/settlement_pdf_share.js'), 'utf8');
function fixture({type='application/pdf',share=true,canShare=true,shareError=null,ok=true,version=null}={}) {
  const link={href:'https://test.invalid/portal-proprietario/repasses/1/demonstrativo'};
  const button={hidden:true,disabled:false,addEventListener(name,fn){this.click=fn;}};
  const status={textContent:''};
  const root={dataset:{filename:'repasse-2026-12-21-1.pdf'},querySelector(s){return ({a:link,button,'[role="status"]':status})[s];}};
  let count=0,shares=0;
  const File=class {constructor(parts,name,opts){this.name=name;this.type=opts.type;}};
  const navigator=share?{canShare(payload){assert.equal(payload.files[0].type,'application/pdf');return canShare;},async share(payload){shares++;assert.equal(payload.files[0].name,version?root.dataset.filename.replace('.pdf','-v'+version+'.pdf'):root.dataset.filename);if(shareError)throw shareError;}}:{};
  vm.runInNewContext(source,{document:{querySelectorAll:()=>[root]},window:{fetch:true,File},File,navigator,fetch:async(url,opts)=>{count++;assert.equal(url,link.href);assert.equal(opts.credentials,'same-origin');assert.equal(opts.cache,'no-store');return {ok,headers:{get:key=>key==='X-Report-Version'?version:type},blob:async()=>({size:100})};}});
  return {button,status,counts:()=>[count,shares]};
}
(async()=>{
  let f=fixture();
  assert.equal(f.button.hidden,false);
  await f.button.click();assert.deepEqual(f.counts(),[1,0]);assert.match(f.button.textContent,/Salvar em Arquivos/);
  await f.button.click();assert.deepEqual(f.counts(),[1,1]);assert.match(f.button.textContent,/Preparar/);
  f=fixture({version:'4'});await f.button.click();await f.button.click();assert.deepEqual(f.counts(),[1,1]);
  f=fixture({type:'text/html'});await f.button.click();assert.match(f.status.textContent,/Não foi possível/);assert.deepEqual(f.counts(),[1,0]);
  f=fixture({share:false});assert.equal(f.button.hidden,true);assert.match(f.status.textContent,/Safari/);assert.deepEqual(f.counts(),[0,0]);
  f=fixture({canShare:false});await f.button.click();assert.match(f.status.textContent,/não permite/);assert.deepEqual(f.counts(),[1,0]);
  f=fixture({shareError:{name:'AbortError'}});await f.button.click();await f.button.click();assert.match(f.status.textContent,/cancelado/);assert.equal(f.button.disabled,false);
  console.log('PDF share: authenticated preparation, distinct gesture, unusable response and fallback: OK');
})().catch(error=>{console.error(error);process.exitCode=1;});

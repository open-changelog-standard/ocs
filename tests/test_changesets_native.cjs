'use strict';
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const fs=require('node:fs'), os=require('node:os'), path=require('node:path');
const {fromChangesets}=require('../npm/release-tools/index.cjs');
const plan={releases:[{name:'@example/web',type:'minor',newVersion:'1.2.0',changesets:['a','b']}],changesets:[{id:'a',summary:'Fixed: Correct pagination.',releases:[{name:'@example/web',type:'minor'}]},{id:'b',summary:'Support remote configuration.',releases:[{name:'@example/web',type:'patch'}]}]};
const meta={published:true,publishedPackages:[{name:'@example/web',version:'1.2.0'}]};
const opts={product:'@example/web',date:'2027-01-01',typeMap:{b:'added'}};
const doc=fromChangesets(plan,meta,opts);
assert.deepEqual(doc.releases[0].changes,[{type:'fixed',description:'Correct pagination.'},{type:'added',description:'Support remote configuration.'}]);
for(const [p,m,o] of [[plan,meta,{...opts,typeMap:{}}],[plan,meta,{...opts,date:'2027-02-30'}],[plan,{...meta,published:false},opts],[{...plan,preState:{}},meta,opts],[plan,meta,{...opts,typeMap:{a:'added',b:'added'}}],[{...plan,changesets:[...plan.changesets,plan.changesets[0]]},meta,opts]]) assert.throws(()=>fromChangesets(p,m,o));
const d=fs.mkdtempSync(path.join(os.tmpdir(),'ocs-native-'));
try {
  const file=path.join(d,'changelog.json');fs.writeFileSync(file,JSON.stringify(doc));
  const result=spawnSync(process.env.PYTHON || 'python',['ocs/validate_ocs.py',file],{encoding:'utf8'});assert.equal(result.status,0,result.stderr+result.stdout);
} finally {fs.rmSync(d,{recursive:true,force:true});}
console.log('Native Changesets tests passed; generated JSON checked by OCS Python validator.');

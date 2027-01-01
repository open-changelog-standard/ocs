#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const {parseArgs} = require('node:util');
const {fromChangesets} = require('./index.cjs');
function read(path) {
  if (!path || !fs.statSync(path).isFile() || fs.statSync(path).size > 512*1024) throw Error('Expected local JSON file up to 512 KiB');
  return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(path)));
}
try {
  const {values} = parseArgs({options:Object.fromEntries(['plan','metadata','product','date','type-map','out'].map(k=>[k,{type:'string'}]).concat([['help',{type:'boolean'}]]))});
  if (values.help) console.log('ocs-changesets --plan plan.json --metadata published.json --product @scope/package --date YYYY-MM-DD [--type-map types.json] --out changelog.json');
  else {
    if (!values.out) throw Error('New output path required');
    const doc = fromChangesets(read(values.plan),read(values.metadata),{product:values.product,date:values.date,typeMap:values['type-map'] ? read(values['type-map']) : {}});
    fs.writeFileSync(values.out,JSON.stringify(doc,null,2)+'\n',{flag:'wx'});
    console.log('Review English, scope, categories and publication evidence before publishing. Validate with ocs-validator.');
  }
} catch (error) { console.error('Export failed: '+error.message); process.exitCode=1; }

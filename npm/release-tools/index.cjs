'use strict';
const schema = require('./v1.json');
const kinds = new Set(schema.properties.releases.items.properties.changes.items.properties.type.enum);
const aliases = new Map(Object.entries({feat:'added',fix:'fixed',perf:'performance',docs:'documentation',refactor:'refactoring',test:'testing',build:'build',ci:'build',chore:'maintenance',style:'maintenance',revert:'reverted',security:'security',sec:'security',change:'changed',improve:'improved',remove:'removed',deprecate:'deprecated',hardening:'hardening',deps:'dependency',breaking:'breaking',migration:'migration',feature:'added',bugfix:'fixed',fixes:'fixed',enhancement:'improved',improvement:'improved',dependencies:'dependency'}));
const fail = message => { throw new Error(message); };
const object = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const idOK = value => typeof value === 'string' && /^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$/.test(value);
const bumpOK = value => ['major', 'minor', 'patch'].includes(value);
function type(value) {
  if (typeof value !== 'string') fail('Reviewed category required');
  const key = value.trim().toLowerCase(), out = aliases.get(key) || key;
  if (!kinds.has(out)) fail('Unknown category');
  return out;
}
function change(summary, override) {
  if (typeof summary !== 'string') fail('Missing Changesets summary');
  const match = /^(?:\[([a-zA-Z-]+)\]\s*|([a-zA-Z-]+):\s+)([\s\S]+)$/.exec(summary.trim());
  let explicit;
  if (match) {
    const key = (match[1] || match[2]).toLowerCase();
    if (kinds.has(key) || aliases.has(key)) { explicit = type(key); summary = match[3]; }
  }
  const category = override === undefined ? explicit : type(override);
  if (!category || (explicit && explicit !== category)) fail('Missing or conflicting reviewed category');
  if (/^\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|`{3}|~{3})/m.test(summary)) fail('Complex Markdown; review first');
  if (/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\u200b\u200e\u200f\ufeff]/u.test(summary)) fail('Unsupported characters');
  const description = summary.trim().replace(/\s+/gu, ' ');
  if (!description || [...description].length > 1600 || /[\ud800-\udfff]/u.test(description) || /<\/?[A-Za-z!][^>]*>/u.test(description)) fail('Invalid description');
  return {type:category, description};
}
function fromChangesets(plan, metadata, {product, date, typeMap = {}} = {}) {
  if (typeof product !== 'string' || !/^(?:@?[a-z0-9][a-z0-9._-]{0,119}\/)?[a-z0-9][a-z0-9._-]{0,119}$/.test(product)) fail('Invalid product');
  if (typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date) || date.startsWith('0000') || !Number.isFinite(Date.parse(date)) || new Date(date).toISOString().slice(0,10) !== date) fail('Actual publication date required');
  if (!object(metadata) || ![true,'true'].includes(metadata.published)) fail('Publication not confirmed');
  let published = metadata.publishedPackages ?? metadata['published-packages'];
  if (typeof published === 'string') published = JSON.parse(published);
  if (!Array.isArray(published)) fail('Missing published packages');
  const selected = published.filter(row => object(row) && row.name === product);
  if (selected.length !== 1) fail('Exactly one published package required');
  const version = selected[0].version;
  if (typeof version !== 'string' || !/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:\+[0-9A-Za-z.-]+)?$/.test(version) || version.length > 99) fail('Stable SemVer required');
  if (!object(plan) || plan.preState != null || !Array.isArray(plan.releases) || !Array.isArray(plan.changesets)) fail('Stable release plan required');
  const rows = plan.releases.filter(row => object(row) && row.name === product);
  if (rows.length !== 1 || rows[0].newVersion !== version || !bumpOK(rows[0].type)) fail('Publication/plan mismatch');
  const ids = rows[0].changesets;
  if (!Array.isArray(ids) || !ids.length || ids.length > 250 || !ids.every(idOK) || new Set(ids).size !== ids.length) fail('Direct unique fragments required');
  if (!object(typeMap) || Object.keys(typeMap).some(key => !ids.includes(key))) fail('Unrelated category mapping');
  const entries = new Map();
  for (const row of plan.changesets) {
    if (!object(row) || !idOK(row.id) || entries.has(row.id)) fail('Malformed or duplicate fragment');
    entries.set(row.id, row);
  }
  const changes = ids.map(id => {
    const row = entries.get(id);
    if (!row || !Array.isArray(row.releases) || row.releases.filter(pkg => object(pkg) && pkg.name === product && bumpOK(pkg.type)).length !== 1) fail('Indirect or missing package fragment');
    return change(row.summary, Object.hasOwn(typeMap,id) ? typeMap[id] : undefined);
  });
  const doc = {spec_version:'1.0',product,ecosystem:'npm',releases:[{version,date,changes}]};
  if (Buffer.byteLength(JSON.stringify(doc,null,2)+'\n') > 512*1024) fail('Output too large');
  return doc;
}
module.exports = {fromChangesets};

import fs from 'node:fs';import assert from 'node:assert/strict';
const seed=JSON.parse(fs.readFileSync('data/seed.json')),g=seed.graph,coverage=JSON.parse(fs.readFileSync('public/data/coverage.json'));
const nodes=new Map(g.nodes.map(n=>[n.id,n]));const out=(id,type)=>g.edges.filter(e=>e.source===id&&e.type===type).map(e=>nodes.get(e.target));
assert.equal(coverage.books.length,12);assert.equal(coverage.totals.units,105);assert.equal(coverage.totals.leaf_sections,516);
for(const book of coverage.books){const units=out(book.book_id,'HAS_UNIT');assert.equal(units.length,book.units);assert.equal(book.constructed_leaf_sections,book.leaf_sections);assert(units.at(-1));}
const unit=out('b1a','HAS_UNIT').find(n=>n.name.includes('5以内'));const lesson=out(unit.id,'HAS_SECTION').find(n=>n.name==='1～5的认识');const first=out(lesson.id,'HAS_POINT').find(n=>n.name==='读写1～5');assert(first);assert(out(first.id,'HAS_SUBPOINT').some(n=>n.name==='1～5的意义'));
assert(out('b1a','HAS_UNIT').some(n=>n.name==='数学游戏'));assert(out('b6a','HAS_UNIT').some(n=>n.name==='水是生命之源'));
for(const item of coverage.sections){const points=out(item.section_id,'HAS_POINT');assert(points.length,JSON.stringify(item.path));for(const point of points){const goals=out(point.id,'HAS_OBJECTIVE');assert(goals.length);for(const goal of goals){assert(out(goal.id,'HAS_FOCUS').length);assert(out(goal.id,'REQUIRES_SKILL').length);assert(out(goal.id,'ALIGNS_STANDARD').length);assert(goal.evidence_ids.length);}}}
assert.equal(coverage.totals.tasks,473);assert.equal(coverage.totals.extracted_tasks,381);assert.equal(coverage.totals.unavailable_tasks,92);
const sourceIds=new Set(g.sources.map(s=>s.id));for(const item of JSON.parse(fs.readFileSync('public/data/resource-alignment.json')))assert(sourceIds.has(item.source_id));
console.log('PASS full directory: 12 books, 105 units/activities, 516 leaf lessons, complete objective/focus/skill/standard links, exact requested first path, task availability disclosed');

import test from 'node:test';
import assert from 'node:assert/strict';
import {parseCsv,encodeCsv} from '../csv.mjs';
import {analyze} from '../analysis.mjs';
test('CSV above 5 MB and 500 distinct communities retains all results',()=>{
 const headers=['comunidad','productores','hogares','valor_agricola','valor_productores','nota'];
 const rows=Array.from({length:1001},(_,i)=>['Community '+i,1,2,100,40,'x'.repeat(5100)]);
 const csv=encodeCsv([headers,...rows]);
 assert.ok(Buffer.byteLength(csv)>5000000);
 const result=analyze(parseCsv(csv,headers));
 assert.equal(result.rows.length,1001);
 assert.equal(result.rows.at(-1)[0],'Community 1000');
 assert.equal(result.rows.reduce((s,r)=>s+r[2],0),2002);
 assert.equal(parseCsv(encodeCsv([result.columns,...result.rows]),result.columns).length,1001);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {rational} from './audit-benchmark.mjs';
const number=x=>Number(x[0])/Number(x[1]);
test('Exact arithmetic preserves large integers and operator precedence',()=>{
 assert.deepEqual(rational('a - b',{a:'9007199254740993',b:'9007199254740992'}),[1n,1n]);
 assert.equal(number(rational('(a - b) / 2 + 3 * 4',{a:'10',b:'4'})),15);
 assert.equal(number(rational('-a / (b + 2)',{a:'8',b:'2'})),-2);
});
test('Reject unknown symbols, unbalanced syntax and division by zero',()=>{
 for(const x of ['a / 0','a + secret','(a + 1','a;process.exit()','a a'])assert.throws(()=>rational(x,{a:'1'}));
});

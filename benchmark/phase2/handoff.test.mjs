import assert from 'node:assert/strict';
import test from 'node:test';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {exportDev} from './export-dev.mjs';
import {agreement} from './tv5-sample.mjs';

test('Dev inputs exclude answer metadata and preserve the withheld synthetic input',()=>{
  const output=fs.mkdtempSync(path.join(os.tmpdir(),'phase2-public-dev-'));
  try{
    assert.equal(exportDev(fileURLToPath(new URL('../../',import.meta.url)),output),58);
    const read=n=>JSON.parse(fs.readFileSync(path.join(output,n),'utf8'));
    const questions=read('questions.json'), gold=read('scorer-gold.json');
    assert.deepEqual(questions.map(q=>q.id),gold.map(g=>g.question_id));
    for(const q of questions){
      const keys=q.id.startsWith('D2R')?['id','question','question_date']:['id','question','question_date','inputs'];
      assert.deepEqual(Object.keys(q),keys);
    }
    assert.equal(questions.find(q=>q.id==='D208').inputs.rows[1].base,null);
    const byId=id=>gold.find(g=>g.question_id===id);
    assert.deepEqual([byId('D203').value,byId('D203').unit],[0.25,'ratio']);
    assert.deepEqual([byId('D204').value,byId('D204').unit],[5,'pp']);
    assert.deepEqual([byId('D206').ticker,byId('D206').value],['SYN_D',0.5]);
    assert.deepEqual([byId('D2R01').metric,byId('D2R01').period],['roe_ttm','TTM@2024-12-31']);
  }finally{
    // Only the three files created by this test are removed.
    for(const n of ['questions.json','source-table.json','scorer-gold.json']) fs.rmSync(path.join(output,n),{force:true});
    fs.rmdirSync(output);
  }
});

test('Cohen kappa handles chance agreement, degenerate samples and incomplete labels',()=>{
  assert.equal(agreement(['answer','answer','warning','warning'],['answer','warning','answer','warning']).kappa,0);
  assert.equal(agreement(['answer','missing'],['answer','missing']).kappa,1);
  assert.equal(agreement(['answer'],['answer']).kappa,null);
  assert.throws(()=>agreement(['answer'],[null]));
  assert.throws(()=>agreement(['answer'],[]));
});

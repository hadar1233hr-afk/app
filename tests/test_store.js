const assert=require('node:assert/strict');const {TaskStore,filterTasks}=require('../assets/store.js');
const memory=new Map();const storage={getItem:k=>memory.has(k)?memory.get(k):null,setItem:(k,v)=>memory.set(k,v)};
let s=new TaskStore(storage);assert.equal(s.all().length,0);let a=s.save({title:'  משימה ראשונה  ',description:'תיאור',date:'2026-12-07',priority:'medium'});let b=s.save({title:'שנייה',description:'',date:'2026-12-06',priority:'high'});assert.equal(a.title,'משימה ראשונה');assert.equal(filterTasks(s.all(),'open')[0].id,b.id);s.toggle(a.id);assert.equal(filterTasks(s.all(),'done').length,1);s=new TaskStore(storage);assert.equal(s.all().find(t=>t.id===a.id).done,true);s.save({title:'מעודכנת',description:'עוד',date:'2027-01-01',priority:'low'},a.id);assert.equal(s.all().find(t=>t.id===a.id).done,true);s.toggle(a.id);assert.equal(filterTasks(s.all(),'open').length,2);s.remove(b.id);s=new TaskStore(storage);assert.equal(s.all().length,1);assert.equal(s.all()[0].title,'מעודכנת');assert.throws(()=>s.save({title:' ',description:'',date:'2026-12-06',priority:'low'}));assert.throws(()=>s.save({title:'x',description:'',date:'2026-12-06',priority:'wrong'}));let f=new TaskStore({getItem:()=>null,setItem:()=>{throw Error('disk full')}});assert.throws(()=>f.save({title:'x',description:'',date:'2026-12-06',priority:'low'}));assert.equal(f.all().length,0);console.log('PASS: storage, CRUD, persistence, filters, sorting, validation, failed write');

const sample=date=>({title:'בדיקה',description:'',date,priority:'medium'});
for(const date of ['2026-02-29','2027-04-31','2026-00-10','2026-13-01','2026-01-00','0000-01-01','1900-02-29']){
 const before=s.all();assert.throws(()=>s.save(sample(date)));assert.deepEqual(s.all(),before);
}
for(const date of ['2028-02-29','2000-02-29','2026-12-31'])assert.equal(s.save(sample(date)).date,date);
const original=s.all();const raw=JSON.stringify([original[0],original[0]]);
let writes=0;assert.throws(()=>new TaskStore({getItem:()=>raw,setItem:()=>writes++}));assert.equal(writes,0);
const malformed=JSON.stringify([{...original[0],date:'2026-02-30'}]);
assert.throws(()=>new TaskStore({getItem:()=>malformed,setItem:()=>writes++}));assert.equal(writes,0);
console.log('PASS: 12 calendar and persisted data integrity cases');

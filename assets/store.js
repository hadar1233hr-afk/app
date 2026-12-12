'use strict';
// The data layer is deliberately independent of the interface.
(function(root){
const KEY='mesimot.v1';
const priorities=['low','medium','high'];
function validDate(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return false;
 const [year,month,day]=value.split('-').map(Number);
 if(year<1||month<1||month>12||day<1)return false;
 const leap=year%4===0&&(year%100!==0||year%400===0);
 return day<=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31][month-1];
}
function valid(t){return t&&typeof t.id==='string'&&typeof t.title==='string'&&t.title.trim()&&typeof t.description==='string'&&validDate(t.date)&&priorities.includes(t.priority)&&typeof t.done==='boolean';}
class TaskStore {
 constructor(storage){this.storage=storage;const raw=storage.getItem(KEY);this.tasks=raw===null?[]:JSON.parse(raw);if(!Array.isArray(this.tasks)||!this.tasks.every(valid)||new Set(this.tasks.map(t=>t.id)).size!==this.tasks.length)throw new Error('Invalid saved data');}
 commit(next){this.storage.setItem(KEY,JSON.stringify(next));this.tasks=next;}
 all(){return this.tasks.map(t=>({...t}));}
 save(fields,id){const old=id?this.tasks.find(t=>t.id===id):null;if(id&&!old)throw new Error('Unknown task');const t={id:old?old.id:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),title:fields.title.trim(),description:fields.description.trim(),date:fields.date,priority:fields.priority,done:old?old.done:false};if(!valid(t))throw new Error('Invalid task');this.commit(old?this.tasks.map(x=>x.id===id?t:x):[...this.tasks,t]);return t;}
 toggle(id){if(!this.tasks.some(t=>t.id===id))throw new Error('Unknown task');this.commit(this.tasks.map(t=>t.id===id?{...t,done:!t.done}:t));}
 remove(id){this.commit(this.tasks.filter(t=>t.id!==id));}
}
function filterTasks(tasks,filter){return tasks.filter(t=>filter==='all'||(filter==='done'?t.done:!t.done)).sort((a,b)=>Number(a.done)-Number(b.done)||a.date.localeCompare(b.date)||priorities.indexOf(b.priority)-priorities.indexOf(a.priority));}
root.TaskStore=TaskStore;root.filterTasks=filterTasks;
if(typeof module!=='undefined')module.exports={TaskStore,filterTasks};
})(typeof window!=='undefined'?window:globalThis);

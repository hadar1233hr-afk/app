from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import tempfile
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p,tempfile.TemporaryDirectory() as prof:
 def launch():return p.chromium.launch_persistent_context(prof,executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'],viewport={'width':360,'height':720},locale='he-IL')
 saved={}
 def load(page):
  html=(root/'assets/index.html').read_text().replace('<script src="store.js"></script><script src="app.js"></script>','')
  page.set_content(html)
  page.evaluate("data => { const m=new Map(Object.entries(data)); Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>m.has(k)?m.get(k):null,setItem:(k,v)=>m.set(k,v)}}); window.testStorage=m; }",saved)
  page.add_script_tag(content=(root/'assets/store.js').read_text());page.add_script_tag(content=(root/'assets/app.js').read_text())
 def persist(page):saved.update(page.evaluate('Object.fromEntries(window.testStorage)'))
 ctx=launch();page=ctx.pages[0];errors=[];page.on('pageerror',lambda e:errors.append(str(e)));load(page);expect(page.locator('.empty')).to_be_visible()
 page.locator('#add').click();page.locator('#title').fill('לקנות ספר');page.locator('#description').fill('תיאור לבדיקה');page.locator('#date').fill('2026-12-12');page.locator('#priority').select_option('high');page.locator('button[type=submit]').click();expect(page.locator('.task h3')).to_have_text('לקנות ספר');expect(page.locator('.task')).to_contain_text('12/12/2026');expect(page.locator('.task')).to_contain_text('גבוהה')
 page.locator('#add').click();page.locator('#title').fill('לסדר ניירת');page.locator('#date').fill('2026-12-10');page.locator('button[type=submit]').click();expect(page.locator('.task')).to_have_count(2)
 page.locator('.task').filter(has_text='לקנות ספר').get_by_role('button',name='עריכה').click();page.locator('#title').fill('לקנות שני ספרים');page.locator('#priority').select_option('low');page.locator('#date').fill('2026-12-13');page.locator('button[type=submit]').click();expect(page.locator('.task').filter(has_text='לקנות שני ספרים')).to_contain_text('13/12/2026')
 page.locator('.task').filter(has_text='לקנות שני ספרים').get_by_role('button',name='סימון כהושלמה').click();page.locator('[data-filter=done]').click();expect(page.locator('.task')).to_have_count(1);expect(page.locator('.task h3')).to_have_text('לקנות שני ספרים');page.locator('[data-filter=open]').click();expect(page.locator('.task h3')).to_have_text('לסדר ניירת');page.locator('[data-filter=all]').click();expect(page.locator('.task')).to_have_count(2)
 page.locator('.task').filter(has_text='לסדר ניירת').get_by_role('button',name='מחיקה').click();page.locator('#deleteNo').click();expect(page.locator('.task')).to_have_count(2)
 page.locator('#add').click();page.locator('#cancel').click();expect(page.locator('#editor')).to_be_hidden();page.screenshot(path=str(root/'preview.png'));assert not errors,errors;persist(page);ctx.close()
 ctx=launch();page=ctx.pages[0];load(page);expect(page.locator('.task')).to_have_count(2);expect(page.locator('.task.done h3')).to_have_text('לקנות שני ספרים');page.locator('.task.done').get_by_role('button',name='פתיחת משימה מחדש').click();expect(page.locator('.task.done')).to_have_count(0);page.locator('.task').filter(has_text='לסדר ניירת').get_by_role('button',name='מחיקה').click();page.locator('#deleteYes').click();expect(page.locator('.task')).to_have_count(1);persist(page);ctx.close();ctx=launch();page=ctx.pages[0];load(page);expect(page.locator('.task h3')).to_have_text('לקנות שני ספרים');ctx.close()
 print('PASS: all buttons, add/edit/delete, cancel, filters, due date, completion, persistence using a simulated storage backend across browser restart; no JS errors observed.')

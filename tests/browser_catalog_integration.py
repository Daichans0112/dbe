from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json

from browser_release_walkthrough import goto_tab
from playwright.sync_api import expect, sync_playwright

from browser_bridge import Bridge
from notifications import queue

b=Bridge()
view=b.act(dict(op='new',seed=42,role='B'))
checkpoint=b.state
pid=checkpoint['focus']
b.act(dict(op='ack_notices', ids=[view['notifications'][0]['id']]))
new=json.loads(b.slots['auto'])
player=next(p for p in new['partial']['players'] if p['id']==pid)
new['events'].extend(dict(id=-1,year=2027) for _ in range(8))
before=json.loads(json.dumps(new))
new['events'].extend([
 dict(id=pid,year=2027,day=2,event='catcher_training',outcome='success',
      before={'apt':{'C':50}},after={'apt':{'C':52}}),
 dict(id=pid,year=2027,day=2,event='awakening',outcome='secret',secret=dict(kind='skill_breakthrough',gain=6)),
])
tech=dict(id='probe',name='無音捕球',skill=3,power=2.0,day=1,legendary=True)
player['ability']['technology_history']=[dict(event='learn',day=1,technology=dict(tech,teacher=45))]
queue(before,new,view['player'],player)
backup=json.dumps(dict(format='DBE-slots-1',slots={'auto':json.dumps(new)})).encode()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(Path(__file__).resolve().parents[1]))) as server:
 Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
  page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
  errors=[]
  page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(f'http://127.0.0.1:{server.server_port}')
  expect(page.get_by_role('button',name='キャリア開始')).to_be_visible(timeout=65000)
  page.once('dialog',lambda d:d.accept())
  page.locator('#restorefile').set_input_files(dict(name='catalog-probe.json',mimeType='application/json',buffer=backup))
  reveals=page.locator('#notificationDialog')
  expect(reveals.get_by_text('守備適性 C +2.00',exact=True)).to_be_visible(timeout=65000)
  assert reveals.locator('h3').all_text_contents()==['成功','✦ SECRET 限界突破','✦ LEGENDARY 無音捕球']
  reveals.get_by_role('button',name='確認して閉じる').click()
  expect(reveals).to_have_count(0,timeout=65000)
  page.reload()
  goto_tab(page,'MUSEUM')
  page.get_by_text('キャリアの記録（4件）',exact=True).click(timeout=65000)
  expect(page.locator('#content')).to_contain_text('初年度契約')
  assert page.locator('#content h4').all_text_contents()==['プロ入り','✦ SECRET 限界突破','✦ LEGENDARY 無音捕球']
  assert not errors,errors
  browser.close()
 server.shutdown()
print('PASS Chromium 390px imported same-day legacy delta/secret/legendary, acknowledged and reloaded archive')

import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8775','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':390,'height':820},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        plans=[{"id":"pa","name":"A · Peito","ex":[{"name":"Supino reto","group":"Peito","sets":3,"reps":10},{"name":"Crucifixo","group":"Peito","sets":3,"reps":12}]}]
        await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps({"workouts":[],"plans":plans,"goals":[],"body":[],"rest":90,"profile":{}})))
        # editor de fichas
        await pg.goto('http://localhost:8775/index.html#planos');await pg.wait_for_timeout(300)
        await pg.screenshot(path=OUT+'v_plan.png',full_page=True)
        await pg.click('[data-a=pcfg] >> nth=0');await pg.wait_for_timeout(200)
        await pg.select_option('#dlg [data-pe=prog]','carga');await pg.wait_for_timeout(200)
        await pg.screenshot(path=OUT+'v_planmenu.png')
        await pg.click('#dlg [data-a=pss]');await pg.wait_for_timeout(200)
        pl=json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"))['plans'][0]['ex'][0]
        print('ficha ex0:',pl.get('prog'),pl.get('ss'),'| resumo:',await pg.text_content('.pexs'))
        # treino
        await pg.goto('http://localhost:8775/index.html#treinar');await pg.click('[data-a=start][data-id=pa]');await pg.wait_for_timeout(300)
        await pg.screenshot(path=OUT+'v_sess.png',full_page=True)
        print('rpe col visível:',await pg.locator('input[data-f=rpe]').count())
        await pg.click('.ex[data-i="1"] [data-a=exmenu]');await pg.wait_for_timeout(200)
        await pg.screenshot(path=OUT+'v_exmenu.png')
        await pg.click('#dlg [data-a=xup]');await pg.wait_for_timeout(200)
        print('ordem:',await pg.evaluate("JSON.parse(localStorage.getItem('treinos.sessao')).ex.map(e=>e.name)"))
        await pg.fill('#nx','Leg press');await pg.click('#fx button');await pg.wait_for_timeout(200)
        await pg.click('.ex[data-i="2"] [data-a=exmenu]');await pg.click('#dlg [data-a=xrm]');await pg.click('#dlg [data-a=xrm]');await pg.wait_for_timeout(200)
        print('após remover:',await pg.evaluate("JSON.parse(localStorage.getItem('treinos.sessao')).ex.map(e=>e.name)"))
        await pg.click('[data-a=discard]');await pg.click('[data-a=discard]');await pg.wait_for_timeout(200)
        # cardio e hiit
        await pg.click('[data-a=tmode][data-m=cardio]');await pg.wait_for_timeout(200)
        await pg.fill('#c-km','5');await pg.fill('#c-min','28');await pg.screenshot(path=OUT+'v_cardio.png')
        await pg.click('#fc button[type=submit]');await pg.wait_for_timeout(200)
        await pg.click('[data-a=tmode][data-m=hiit]');await pg.fill('#h-min','20');await pg.fill('#h-rpe','8');await pg.click('#fh button[type=submit]');await pg.wait_for_timeout(200)
        print('treinos:',[ (w['type'],w.get('km'),w.get('min'),w['date']) for w in json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"))['workouts']])
        # RPE ligado
        await pg.goto('http://localhost:8775/index.html#config');await pg.check('#cfg-rpe');await pg.goto('http://localhost:8775/index.html#treinar');await pg.click('[data-a=tmode][data-m=musc]');await pg.click('[data-a=start][data-id=pa]');await pg.wait_for_timeout(200)
        print('rpe col com opção ligada:',await pg.locator('input[data-f=rpe]').count())
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

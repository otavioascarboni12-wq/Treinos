import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8774','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':390,'height':820},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        st={"workouts":[],"plans":[],"goals":[],"body":[{"date":"2026-11-01","peso":78},{"date":"2026-12-01","peso":76,"cint":84}],"rest":90,"profile":{"nome":"Otávio","sexo":"M","altura":"175","nasc":"2005-05-10"}}
        await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(st)))
        await pg.goto('http://localhost:8774/index.html#perfil');await pg.wait_for_timeout(500)
        await pg.screenshot(path=OUT+'u_perfil.png',full_page=True)
        await pg.click('[data-a=medidlg]');await pg.wait_for_timeout(200);await pg.screenshot(path=OUT+'u_med.png')
        await pg.fill('#b-peso','75,5');await pg.click('#fb button[type=submit]');await pg.wait_for_timeout(300)
        print('body',len(json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"))['body']),'dlg open',await pg.evaluate('document.querySelector("#dlg").open'))
        await pg.click('[data-a=metadlg]');await pg.fill('#g-target','4');await pg.click('#fg button[type=submit]');await pg.wait_for_timeout(200)
        await pg.click('[data-a=dadosdlg]');await pg.fill('[data-pr=nome]','Otávio André');await pg.click('[data-a=dlgdone]');await pg.wait_for_timeout(200)
        print('h1',await pg.text_content('h1'))
        await pg.click('#gear');await pg.wait_for_timeout(400)
        await pg.screenshot(path=OUT+'u_cfg.png',full_page=True)
        await pg.check('#cfg-rpe');await pg.select_option('#cfg-rest','120');await pg.wait_for_timeout(200)
        d=json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"));print('rpe',d['rpe'],'rest',d['rest'],'goals',len(d['goals']))
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

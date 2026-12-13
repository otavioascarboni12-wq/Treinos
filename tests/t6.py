import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8771','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':390,'height':820},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        plans=[{"id":"pa","name":"A","ex":[{"name":"Supino reto","group":"Peito","sets":3,"reps":10,"prog":"carga","inc":"2.5"},{"name":"Rosca direta","group":"Bíceps","sets":3,"reps":8,"prog":"reps","rmax":"10","inc":"1"},{"name":"Leg press","group":"Pernas","sets":3,"reps":12,"dkg":"20","dreps":"-2"}]}]
        await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps({"workouts":[],"plans":plans,"goals":[],"body":[],"rest":90,"profile":{}})))
        await pg.goto('http://localhost:8771/index.html#planos');await pg.wait_for_timeout(400)
        await pg.click('[data-a=pcfg] >> nth=2');await pg.wait_for_timeout(200)
        await pg.screenshot(path=OUT+'r_plan.png',full_page=True)
        async def treino(kgs,repsfn):
            await pg.goto('http://localhost:8771/index.html#treinar');await pg.wait_for_timeout(300)
            await pg.click('[data-a=start][data-id=pa]');await pg.wait_for_timeout(300)
            st=await pg.evaluate("JSON.parse(localStorage.getItem('treinos.sessao')).ex.map(e=>e.name+': '+e.sets.map(s=>s.kg+'x'+s.reps).join(', ')+(e.pnote?'  ['+e.pnote+']':''))")
            for i in range(3):
                for j in range(3):
                    if kgs and i<len(kgs) and kgs[i] is not None: await pg.fill(f'.ex[data-i="{i}"] .set[data-j="{j}"] input[data-f=kg]',str(kgs[i]+(20*j if i==2 else 0)))
                    r=repsfn(i,j)
                    if r is not None: await pg.fill(f'.ex[data-i="{i}"] .set[data-j="{j}"] input[data-f=reps]',str(r))
            await pg.screenshot(path=OUT+'r_sess.png',full_page=True)
            await pg.click('.big[data-a=finish]');await pg.wait_for_timeout(300)
            await pg.click('#dlg [data-a=dlgclose] >> nth=0')
            return st
        print('T1',await treino([60,12,100],lambda i,j:None))   # cumpre tudo (reps pré-preenchidas)
        print('T2',await treino(None,lambda i,j: 7 if (i==0 and j==2) else None))  # supino falha 1 série
        print('T3',await treino(None,lambda i,j:None))
        print('T4',await treino(None,lambda i,j:None))
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

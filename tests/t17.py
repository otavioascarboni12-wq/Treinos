import os as _os
_D=_os.path.dirname(_os.path.abspath(__file__))
ASSETS=_os.path.join(_D,'..','app','src','main','assets')
OUT=_os.path.join(_D,'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json, datetime as dt
from playwright.async_api import async_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8791','-d',ASSETS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
U='http://localhost:8791/index.html'
def d(n): return (dt.date.today()-dt.timedelta(days=n)).isoformat()
ST={"v":2,"workouts":[{"id":"w1","type":"musc","date":d(1),"name":"A","ex":[{"name":"Supino reto","xid":"supino-reto","group":"Peito","sets":[{"kg":60,"reps":8}]*4}]}],"plans":[{"id":"pA","name":"A · Peito","ex":[{"name":"Supino reto","xid":"supino-reto","group":"Peito","sets":3,"reps":10}]}],"goals":[],"body":[],"rest":90,"profile":{"nome":"Teste"}}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']);errs=[]
        for th in ['light','dark']:
            ctx=await b.new_context(viewport={'width':360,'height':800},color_scheme=th,has_touch=True);pg=await ctx.new_page()
            pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('response',lambda r:r.status>=400 and errs.append(r.url));pg.on('console',lambda m:m.type in('error','warning') and '3D' in m.text and errs.append(m.text))
            await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(ST)))
            ls=lambda: pg.evaluate("JSON.parse(localStorage.getItem('treinos.v1'))")
            await pg.goto(U+'#treinar');await pg.wait_for_timeout(300);await pg.click('.tools [data-v=corpo]');await pg.wait_for_timeout(300)
            await pg.click('.bmap [data-m=peito] path >> nth=0');await pg.wait_for_timeout(300)
            print(th,'2D peito:',await pg.locator('#cp-rec .xmain b').all_text_contents());print('  info:',(await pg.text_content('#cp-rec .hint')).strip())
            await pg.screenshot(path=OUT+f'corpo2d_{th}.png',full_page=True)
            empt=[]
            for m in await pg.evaluate("[...document.querySelectorAll('.cpch [data-m]')].map(x=>x.dataset.m)"):
                await pg.evaluate(f"document.querySelector('.cpch [data-m={m}]').click()");n=await pg.locator('#cp-rec .xmain').count();empt.append((m,n)) if n<2 else 0
            print('  músculos com menos de 2 sugestões:',empt)
            await pg.click('[data-a=b3][data-k="3d"]');await pg.wait_for_timeout(900)
            await pg.click('[data-a=b3t][data-y="0"]');await pg.wait_for_timeout(900)
            async def tap(x,y):
                r=await pg.locator('.b3c').bounding_box()
                if r['y']<70 or r['y']+r['height']>720: await pg.evaluate("document.querySelector('.b3c').scrollIntoView({block:'center'})");await pg.wait_for_timeout(600);r=await pg.locator('.b3c').bounding_box()
                await pg.mouse.click(r['x']+r['width']*x,r['y']+r['height']*y);await pg.wait_for_timeout(900);return await pg.text_content('#cp-rec h2')
            print('  3D toque no peito:',await tap(.44,.265),'| coxa:',await tap(.41,.6));await pg.click('[data-a=b3t][data-y="3.1416"]');await pg.wait_for_timeout(1300);print('  3D costas, glúteo:',await tap(.45,.5),'| dorsal:',await tap(.38,.34))
            await pg.evaluate("document.querySelector('.b3c').scrollIntoView({block:'center'})");await pg.wait_for_timeout(700);r=await pg.locator('.b3c').bounding_box();await pg.mouse.move(r['x']+80,r['y']+200);await pg.mouse.down();y0=await pg.evaluate("document.querySelector('.b3c').toDataURL()");await pg.mouse.move(r['x']+180,r['y']+200,steps=5);await pg.mouse.up();await pg.wait_for_timeout(300);print('  arrastar gira:',y0!=await pg.evaluate("document.querySelector('.b3c').toDataURL()"))
            await pg.screenshot(path=OUT+f'corpo3d_{th}.png',full_page=True)
            # adicionar à ficha
            await pg.evaluate("document.querySelector('.cpch [data-m=triceps]').click()");await pg.click('#cp-rec [data-a=madd] >> nth=0');await pg.click('#dlg [data-a=maddp][data-p=pA]');await pg.wait_for_timeout(200);print('  ficha:',[e['name'] for e in (await ls())['plans'][0]['ex']])
            # exercício: imagens, 3D guardado
            await pg.goto(U+'#exercicio:supino-reto');await pg.wait_for_timeout(900);print('  exercício: imagens',await pg.locator('.exfig .exps .exim').count(),'| 3D lembrado:',await pg.is_visible('.b3c'))
            await pg.click('[data-a=exmv]');print('  movimento visível:',await pg.is_visible('.exmv .exim'));await pg.click('[data-a=exmv]')
            await pg.screenshot(path=OUT+f'ex_{th}.png',full_page=True)
            await pg.goto(U+'#musculos');await pg.wait_for_timeout(900);await pg.screenshot(path=OUT+f'musc3d_{th}.png')
            await pg.goto(U+'#biblioteca');await pg.wait_for_timeout(500);print('  biblioteca miniaturas:',await pg.locator('#xlist .xth:not(.no)').count(),'| sem imagem:',[t for t in await pg.locator('#xlist .xrow:has(.xth.no) b').all_text_contents()]);await pg.screenshot(path=OUT+f'bib_{th}.png')
            # treino
            await pg.goto(U+'#treinar');await pg.click('[data-a=start][data-id=pA]');await pg.wait_for_timeout(300);await pg.click('.ex[data-i="0"] [data-a=exmenu]');await pg.click('#dlg [data-a=exhow]');await pg.wait_for_timeout(500);print('  ver execução no treino:',await pg.locator('#dlg .exim').count(),'imagens,',await pg.locator('#dlg .xsteps li').count(),'passos');await pg.screenshot(path=OUT+f'how_{th}.png');await pg.click('#dlg [data-a=dlgclose] >> nth=-1')
            await pg.goto(U+'#corpo');await pg.wait_for_timeout(700);await pg.evaluate("document.querySelector('.cpch [data-m=biceps]').click()");await pg.click('#cp-rec [data-a=madd] >> nth=0');n=await pg.evaluate("JSON.parse(localStorage.getItem('treinos.sessao')).ex.map(e=>e.name)");print('  no treino:',n)
            for w in (360,390,430,760,1024):
                await pg.set_viewport_size({'width':w,'height':800})
                for v in ('corpo','exercicio:supino-reto','biblioteca','musculos','treinar'):
                    await pg.goto(U+'#'+v);await pg.wait_for_timeout(250)
                    o=await pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
                    if o>0: errs.append(f'OVERFLOW {w} {v} {o}')
            await ctx.close()
        # sem WebGL: volta para o 2D
        ctx=await b.new_context(viewport={'width':360,'height':800});pg=await ctx.new_page();await pg.add_init_script("HTMLCanvasElement.prototype.getContext=(o=>function(t,...a){return t==='webgl'?null:o.call(this,t,...a)})(HTMLCanvasElement.prototype.getContext)")
        await pg.goto(U+'#corpo');await pg.click('[data-a=b3][data-k="3d"]');await pg.wait_for_timeout(700);print('sem WebGL ->',await pg.text_content('#toast-t'),'| 2D visível:',await pg.is_visible('.bmap'))
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

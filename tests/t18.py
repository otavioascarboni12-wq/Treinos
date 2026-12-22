import os as _os
_D=_os.path.dirname(_os.path.abspath(__file__))
ASSETS=_os.path.join(_D,'..','app','src','main','assets')
OUT=_os.path.join(_D,'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json, datetime as dt
from playwright.async_api import async_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8792','-d',ASSETS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
U='http://localhost:8792/index.html'
d=lambda n:(dt.date.today()-dt.timedelta(days=n)).isoformat()
ST={"v":2,"workouts":[{"id":"w1","type":"musc","date":d(3),"name":"A","ex":[{"name":"Rosca scott","xid":"rosca-scott","group":"Bíceps","sets":[{"kg":30,"reps":10}]*3}]}],"plans":[{"id":"pA","name":"A · Braço","ex":[{"name":"Rosca scott","xid":"rosca-scott","group":"Bíceps","sets":3,"reps":10}]}],"goals":[],"body":[],"rest":90,"profile":{"nome":"Teste"}}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH);errs=[]
        for th in('light','dark'):
            ctx=await b.new_context(viewport={'width':360,'height':800},color_scheme=th);pg=await ctx.new_page()
            pg.on('pageerror',lambda e:errs.append(str(e)))
            # o script do app fica num bloco: expõe os nomes internos só para o teste
            H=open(ASSETS+'/index.html',encoding='utf-8').read();i=H.rindex('start();\n}');H=H[:i]+'Object.assign(window,{MT,MDL,X,STL,GROUPS,exHist,planEx,planTxt,planImport,closeDlg});Object.defineProperty(window,"S",{get:()=>S});'+H[i:]
            await pg.route('**/index.html',lambda r:r.fulfill(body=H,content_type='text/html; charset=utf-8'))
            await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(ST)))
            ls=lambda:pg.evaluate("JSON.parse(localStorage.getItem('treinos.v1'))");se=lambda:pg.evaluate("JSON.parse(localStorage.getItem('treinos.sessao'))")
            sets=lambda e:[(s['kg'],s['reps'],s.get('t','')) for s in e['sets']]
            await pg.goto(U+'#treinar');await pg.wait_for_timeout(300)
            # consistência: ids existem, todas as séries com reps
            bad=await pg.evaluate("(()=>{const o=[];for(const k in MT){for(const i of MT[k].ids)if(!X(i))o.push(k+':'+i);const L=MT[k].mk(MT[k].ns,MT[k].r);if(!L.length||L.some(x=>!(x.p>0&&x.p<1&&x.r>0)||x.t&&!STL[x.t]))o.push(k)}for(const m of MDL){for(const e of m.ex)if(!X(e[0])||e[1]&&!MT[e[1]])o.push(m.id+e[0]);for(const g of m.g)if(!GROUPS.includes(g))o.push(m.id+g)}return o})()");print(th,'ids inválidos:',bad);errs+=bad
            print('  séries por método:',await pg.evaluate("Object.keys(MT).map(k=>k+' '+MT[k].mk(MT[k].ns,MT[k].r).map(x=>x.r+(x.t||'')).join('/')).join(' | ')"))
            await pg.click('.mtopen');await pg.wait_for_timeout(200);print('  prontos:',await pg.locator('#mtlist .xrow').count());await pg.screenshot(path=OUT+f'mt_{th}.png',full_page=True)
            await pg.click('[data-a=mtg][data-g="Bíceps"]');print('  bíceps:',await pg.locator('#mtlist b').all_text_contents())
            await pg.click('[data-a=mttab][data-t=metodos]');print('  métodos bíceps:',await pg.locator('#mtlist b').all_text_contents());await pg.screenshot(path=OUT+f'mtm_{th}.png',full_page=True)
            await pg.click('[data-a=mtd][data-id=s7]');await pg.wait_for_timeout(200);print('  7x7x7 passos:',await pg.locator('#dlg .xsteps li').count(),'| combina:',await pg.locator('#dlg .xmain b').all_text_contents());await pg.screenshot(path=OUT+f'mtd_{th}.png')
            await pg.click('#dlg [data-a=mtadd][data-id="rosca-scott"]');await pg.click('#dlg [data-a=mtaddp][data-p=pA]');await pg.wait_for_timeout(150);e=(await ls())['plans'][0]['ex'];print('  ficha A:',[(x['name'],x.get('mt'),x['sets'],x['reps']) for x in e])
            await pg.click('[data-a=mttab][data-t=prontos]');await pg.click('[data-a=mdl][data-id=bi21]');await pg.wait_for_timeout(200);await pg.screenshot(path=OUT+f'mdl_{th}.png');await pg.click('#dlg [data-a=mdlsave]');await pg.wait_for_timeout(200)
            print('  salva:',[(q['name'],len(q['ex'])) for q in (await ls())['plans']],'| linhas:',await pg.locator('.pexs').all_text_contents())
            await pg.goto(U+'#metodos');await pg.wait_for_timeout(150);await pg.click('[data-a=mdl][data-id=bi21]');await pg.click('#dlg [data-a=mdlgo]');await pg.wait_for_timeout(300);s=await se();print('  treino:',s['name'],[(x['name'],x.get('mt'),sets(x)) for x in s['ex']]);await pg.screenshot(path=OUT+f'mts_{th}.png',full_page=True)
            assert sets(s['ex'][1])==[(20,21,'s7')]*3,sets(s['ex'][1])
            print('  rótulos:',await pg.locator('.ex[data-i="1"] .stype').all_text_contents(),await pg.locator('.ex[data-i="2"] .stype').all_text_contents())
            await pg.click('.ex[data-i="1"] [data-a=mthow]');print('  como fazer:',await pg.locator('#dlg .xsteps li').count());await pg.click('#dlg [data-a=dlgclose] >> nth=-1')
            await pg.click('.ex[data-i="1"] .set[data-j="0"] [data-a=done]');await pg.wait_for_timeout(100);print('  descanso 7x7x7:',await pg.text_content('#rest-t'))
            for j in range(5):
                await pg.fill(f'.ex[data-i="2"] .set[data-j="{j}"] [data-f=kg]',str(14-2*max(0,j-2)))
            for j in range(3): await pg.click(f'.ex[data-i="2"] .set[data-j="{j}"] [data-a=done]')
            await pg.wait_for_timeout(100);print('  drop sem descanso:',await pg.is_hidden('#rest'),'|',await pg.text_content('#toast-t'))
            # trocar método no meio, desfazer
            await pg.click('.ex[data-i="0"] [data-a=exmenu]');await pg.click('#dlg [data-a=mtpick]');await pg.wait_for_timeout(150);await pg.screenshot(path=OUT+f'mtp_{th}.png');await pg.click('#dlg [data-a=mtset][data-m=pc]');await pg.wait_for_timeout(150);print('  pirâmide:',sets((await se())['ex'][0]));await pg.click('#toast-b');await pg.wait_for_timeout(150);print('  desfeito:',(await se())['ex'][0].get('mt'),len((await se())['ex'][0]['sets']))
            await pg.click('[data-a=finish]');await pg.wait_for_timeout(300);w=(await ls())['workouts'][-1];print('  salvo:',[(x['name'],x.get('mt'),len(x['sets'])) for x in w['ex']])
            print('  recorde não usa 7x7x7:',await pg.evaluate("exHist('Rosca scott').length"))
            # próxima vez: método repete carga; série normal usa a última normal
            print('  próxima 7x7x7:',await pg.evaluate("planEx({name:'Rosca scott',xid:'rosca-scott',mt:'s7',sets:3,reps:21}).sets.map(s=>s.kg)"),'| normal:',await pg.evaluate("planEx({name:'Rosca scott',xid:'rosca-scott',sets:3,reps:10}).sets.map(s=>s.kg)"))
            print('  volta do código:',await pg.evaluate("(()=>{const t=planTxt(S.plans[1]),n=S.plans.length;planImport(t);return S.plans[n].ex.map(e=>e.mt||'-').join()})()"))
            # menu da ficha
            await pg.goto(U+'#painel');await pg.goto(U+'#planos');await pg.wait_for_timeout(200)
            if await pg.locator('dialog[open]').count(): await pg.evaluate("closeDlg()")
            await pg.click('[data-pid=pA] [data-a=pcfg] >> nth=0');await pg.select_option('#dlg [data-pe=mt]','ng');await pg.wait_for_timeout(150);print('  ficha → descida lenta:',(await ls())['plans'][0]['ex'][0].get('mt'),(await ls())['plans'][0]['ex'][0]['reps']);await pg.select_option('#dlg [data-pe=mt]','');await pg.wait_for_timeout(100);print('  ficha → normal:',(await ls())['plans'][0]['ex'][0]);await pg.evaluate("closeDlg()")
            for w in(360,390,430,760,1024):
                await pg.set_viewport_size({'width':w,'height':800})
                for v in('metodos','treinar','planos','exercicio:rosca-direta'):
                    await pg.goto(U+'#'+v);await pg.wait_for_timeout(200);o=await pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
                    if o>0:errs.append(f'OVERFLOW {w} {v} {o}')
            await ctx.close()
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

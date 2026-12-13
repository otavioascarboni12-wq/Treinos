import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json, datetime as dt, os
from playwright.async_api import async_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8784','-d',ASSETS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
U='http://localhost:8784/index.html';T=dt.date.today()
def d(n): return (T-dt.timedelta(days=n)).isoformat()
mon=(T-dt.timedelta(days=T.weekday())).isoformat()
W=[]
for k,n in enumerate([60,53,46,39,32,25,18,11,4,1]):
    W.append({"id":"m%d"%k,"type":"musc","date":d(n),"name":"A","planId":"pA","dur":50,"t0":int(dt.datetime.combine(T-dt.timedelta(days=n),dt.time(18)).timestamp()*1000),
      "ex":[{"name":"Supino reto","xid":"supino-reto","group":"Peito","sets":[{"kg":60+k*2,"reps":8,"rir":1},{"kg":60+k*2,"reps":8,"rpe":9},{"kg":60+k*2,"reps":7}]},{"name":"Agachamento livre","xid":"agachamento-livre","group":"Pernas","sets":[{"kg":80+k*2,"reps":6},{"kg":80+k*2,"reps":6}]}]})
for k,n in enumerate([40,30,20,10,3]): W.append({"id":"c%d"%k,"type":"cardio","date":d(n),"name":"Corrida","mod":"Corrida","km":str(4+k*0.5),"min":str(28-k),"fc":str(150-k),"ex":[]})
W.sort(key=lambda w:w['date'])
ST={"v":2,"workouts":W,"plans":[{"id":"pA","name":"A · Peito","ex":[{"name":"Supino reto","xid":"supino-reto","group":"Peito","sets":4,"reps":8}]},{"id":"pB","name":"B · Pernas","ex":[{"name":"Agachamento livre","xid":"agachamento-livre","group":"Pernas","sets":3,"reps":6}]}],
 "goals":[{"id":"g1","kind":"freq","target":"1"}],"body":[{"date":d(25),"peso":80},{"date":d(2),"peso":78.5}],"rest":90,"profile":{"nome":"Otávio"}}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        ctx=await b.new_context(viewport={'width':390,'height':820},accept_downloads=True,permissions=['clipboard-read','clipboard-write']);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        sent=[]
        await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(ST)))
        ls=lambda: pg.evaluate("JSON.parse(localStorage.getItem('treinos.v1'))")
        # FASE 2
        await pg.goto(U+'#musculos');await pg.wait_for_timeout(500)
        rec=await pg.locator('.grid2 .list .li').all_text_contents();print('RECUPERAÇÃO:',[r.strip()[:60] for r in rec[:4]])
        print('mapa com cores de fadiga:',await pg.locator('.bm-m.mx').count())
        print('barras semana:',await pg.locator('.mbar').count(),(await pg.locator('.mbar').first.text_content()).strip())
        await pg.select_option('#m-secw','1');await pg.wait_for_timeout(200);print('indiretas=1 ->',(await pg.locator('.mbar').first.text_content()).strip(),'| salvo secw:',(await ls()).get('secw'))
        await pg.click('[data-a=mgoals]');await pg.fill('[data-mg=peito]','12');await pg.fill('[data-mg=quadriceps]','2');await pg.click('#dlg [data-a=dlgdone]');await pg.wait_for_timeout(200)
        print('METAS:',[t.strip()[:90] for t in await pg.locator('.goal').all_text_contents()])
        await pg.screenshot(path=OUT+'f2.png',full_page=True)
        # FASE 3 — evolução
        await pg.goto(U+'#progresso');await pg.wait_for_timeout(400)
        await pg.click('[data-a=cmpp][data-d="90"]');await pg.wait_for_timeout(200);print('COMPARAR 90d:',[t.strip()[:70] for t in (await pg.locator('section:has(h2:text("Comparar períodos")) .li').all_text_contents())[:3]])
        await pg.click('[data-a=exmet][data-m=vol]');await pg.wait_for_timeout(300);print('métrica volume, pontos no gráfico:',await pg.locator('.fig[data-c=ex] circle').count())
        await pg.click('summary:text("Estatísticas completas")');print('faixas de reps:',[t.strip()[:50] for t in (await pg.locator('details:has(summary:text("Estatísticas completas")) .list').first.locator('.li').all_text_contents())])
        print('cardio panel:',await pg.locator('.fig[data-c=cpace]').count(),'gráfico pace |',[t.strip()[:60] for t in (await pg.locator('section:has(h2:text("Cardio por modalidade")) .li').all_text_contents())[:2]])
        async with pg.expect_download() as dl: await pg.click('[data-a=figsvg][data-c=freq]')
        f=await (await dl.value).path();print('SVG exportado:',open(f).read()[:60].replace('\n',' '))
        # ciclos
        await pg.goto(U+'#ciclos');await pg.wait_for_timeout(200);await pg.click('[data-a=cycnew] >> nth=0');await pg.fill('#cy-name','Bloco 1');await pg.fill('#cy-macro','Temporada 2027');await pg.fill('#cy-start',mon);await pg.fill('#cy-weeks','4')
        wd=T.weekday();await pg.select_option(f'[data-cyd="{wd}"]','pA');await pg.select_option(f'[data-cyd="{(wd+1)%7}"]','rest');await pg.select_option('#cy-prog','volume');await pg.click('#cycform button[type=submit]');await pg.wait_for_timeout(300)
        print('CICLO:',(await pg.text_content('.cycact .out')).strip()[:90])
        sig=await pg.locator('.note').count();print('sugestão de deload aparece?',sig)
        await pg.click('.cycact [data-a=cycdl][data-w="0"]');await pg.wait_for_timeout(200);print('deload semana 1:',(await ls())['cycles'][0]['dl'])
        await pg.goto(U+'#painel');await pg.wait_for_timeout(300);print('INÍCIO hero:',(await pg.text_content('.hero .eyebrow')).strip(),'|',(await pg.text_content('.hero h2')).strip())
        await pg.click('.hero [data-a=start]');await pg.wait_for_timeout(300)
        print('SESSÃO com deload:',(await pg.text_content('.ex .exh b.up')).strip(),'| séries:',await pg.locator('.ex .set:not(.hd)').count(),'| kg 1ª:',await pg.input_value('.ex .set[data-j="0"] input[data-f=kg]'))
        await pg.click('[data-a=discard] >> nth=-1');await pg.click('[data-a=discard] >> nth=-1');await pg.wait_for_timeout(200)
        await pg.goto(U+'#ciclos');await pg.click('.cycact [data-a=cycdl][data-w="0"]');await pg.wait_for_timeout(200)
        # calendário
        await pg.goto(U+'#calendario');await pg.wait_for_timeout(300);print('CALENDÁRIO dias:',await pg.locator('.cday').count(),'| feitos:',await pg.locator('.cday.d-m').count(),'| planejados:',await pg.locator('.cday.plan').count(),'| descanso:',await pg.locator('.cday.rest').count())
        await pg.click(f'[data-a=calday][data-d="{T.isoformat()}"]');await pg.wait_for_timeout(200);print('dia hoje:',(await pg.text_content('#dlg .out')).strip()[:60])
        tom=(T+dt.timedelta(days=2)).isoformat();await pg.fill('#cal-to',tom);await pg.click('#dlg [data-a=calmove]');await pg.wait_for_timeout(200)
        sc=(await ls())['sched'];print('REAGENDADO:',{k:v for k,v in sc.items()})
        await pg.click('[data-a=calw][data-w="1"]');await pg.wait_for_timeout(200);print('visão semanal itens:',await pg.locator('.calw .cday').count())
        await pg.screenshot(path=OUT+'f3cal.png',full_page=True)
        # FASE 4 — relatórios
        await pg.goto(U+'#relatorios');await pg.wait_for_timeout(300);print('RELATÓRIO mensal:',[t.strip()[:70] for t in (await pg.locator('.li.rl').all_text_contents())[:5]])
        await pg.click('[data-a=repa][data-v="1"]');await pg.wait_for_timeout(200);print('anual:',[t.strip()[:80] for t in (await pg.locator('.li.rl').all_text_contents())])
        async with pg.expect_download() as dl: await pg.click('[data-a=reppdf]')
        f=await (await dl.value).path();bts=open(f,'rb').read();print('PDF:',bts[:8],len(bts),'bytes, termina com %%EOF:',bts.rstrip().endswith(b'%%EOF'))
        async with pg.expect_download() as dl: await pg.click('[data-a=repimg]')
        f=await (await dl.value).path();bts=open(f,'rb').read();print('PNG:',bts[:4]==b'\x89PNG',len(bts),'bytes')
        await pg.goto(U+'#config');await pg.wait_for_timeout(200)
        async with pg.expect_download() as dl: await pg.click('[data-a=csv]')
        f=await (await dl.value).path();lines=open(f,encoding='utf-8-sig').read().splitlines();print('CSV linhas:',len(lines),'|',lines[0][:60],'|',lines[1][:70])
        # fichas: compartilhar e importar
        await pg.goto(U+'#planos');await pg.wait_for_timeout(200);await pg.click('[data-pid=pA] [data-a=shplan]');await pg.wait_for_timeout(300)
        txt=await pg.evaluate("document.querySelector('#dlg textarea')?.value||''")
        if not txt:
            try: txt=await pg.evaluate("navigator.clipboard.readText()")
            except Exception as e: txt=''
        print('FICHA compartilhada tem código:','TREINOS-FICHA:' in txt);await pg.keyboard.press('Escape')
        await pg.click('[data-a=plimp]');await pg.fill('#plimp-t',txt);await pg.click('[data-a=plimpgo]');await pg.wait_for_timeout(300)
        print('importada:',[p['name'] for p in (await ls())['plans']],'| xid:',(await ls())['plans'][-1]['ex'][0].get('xid'))
        # timer
        await pg.goto(U+'#timer');await pg.wait_for_timeout(200);await pg.select_option('#t-mode','custom');await pg.wait_for_timeout(100)
        for k,v in [('t-work','2'),('t-rest','1'),('t-rounds','2'),('t-prep','1')]: await pg.fill('#'+k,v)
        await pg.click('[data-a=tstart]');await pg.wait_for_timeout(600);ph1=await pg.text_content('#tphase');await pg.wait_for_timeout(1500);ph2=await pg.text_content('#tphase');rd=await pg.text_content('#tround')
        print('TIMER fases:',ph1,'->',ph2,'|',rd)
        await pg.wait_for_timeout(5000);print('terminou:',await pg.locator('[data-a=tsave]').count())
        await pg.click('[data-a=tsave]');await pg.wait_for_timeout(300);print('form HIIT pré-preenchido:',await pg.input_value('#h-fmt'),await pg.input_value('#h-min'),await pg.input_value('#h-rounds') if await pg.locator('#h-rounds').count() else '')
        await pg.click('#fh button[type=submit]');await pg.wait_for_timeout(200);print('HIIT salvo:',[(w['fmt'],w.get('rounds')) for w in (await ls())['workouts'] if w['type']=='hiit'])
        # conquistas
        await pg.goto(U+'#conquistas');await pg.wait_for_timeout(300);print('CONQUISTAS:',(await pg.text_content('.sub')).strip()[:30],'| ganhas:',[t.strip()[:20] for t in await pg.locator('.ach.on strong').all_text_contents()])
        # Muse: contexto
        await pg.evaluate("""window.__sent=[];window.AndroidBridge={setWidget(){},setTheme(){},aiRequest(id,k,b){__sent.push(JSON.parse(b));setTimeout(()=>__aiDone(id,true,JSON.stringify({choices:[{message:{role:'assistant',content:'ok'}}]})),20)}};""")
        await pg.evaluate("localStorage.setItem('treinos.ia',JSON.stringify({key:'k',model:'muse-spark-1.3',saude:true}))");await pg.reload();await pg.wait_for_timeout(300)
        await pg.evaluate("""window.__sent=[];window.AndroidBridge={setWidget(){},setTheme(){},aiRequest(id,k,b){__sent.push(JSON.parse(b));setTimeout(()=>__aiDone(id,true,JSON.stringify({choices:[{message:{role:'assistant',content:'ok'}}]})),20)}};""")
        await pg.goto(U+'#coach');await pg.wait_for_timeout(300);chips=await pg.locator('[data-a=aiq]').all_text_contents();print('MUSE atalhos:',len(chips),chips[-7:])
        print('atalho 0 e 1 continuam:',chips[0],'|',chips[1])
        errs and print('errors',errs)
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

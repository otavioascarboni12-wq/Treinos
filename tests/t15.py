import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8782','-d',ASSETS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
U='http://localhost:8782/index.html'
V1={"workouts":[{"id":"w1","type":"musc","date":"2026-11-02","name":"A","ex":[{"name":"Supino","group":"Peito","sets":[{"kg":60,"reps":10},{"kg":60,"reps":8}]},{"name":"Remada cavalinho","group":"Costas","sets":[{"kg":40,"reps":12}]}]},
 {"id":"w2","type":"musc","date":"2026-11-09","name":"A","ex":[{"name":"Supino reto","group":"Peito","sets":[{"kg":65,"reps":8}]}]},{"id":"c1","type":"cardio","date":"2026-11-10","name":"Corrida","mod":"Corrida","km":"5","min":"30","ex":[]}],
 "plans":[{"id":"pA","name":"A","ex":[{"name":"Supino reto","group":"Peito","sets":3,"reps":10},{"name":"Remada cavalinho","group":"Costas","sets":3,"reps":12}]}],"goals":[],"body":[],"rest":90,"profile":{"nome":"Otávio"}}
def ls(pg): return pg.evaluate("JSON.parse(localStorage.getItem('treinos.v1'))")
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        ctx=await b.new_context(viewport={'width':360,'height':780});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(V1)))
        await pg.goto(U+'#biblioteca');await pg.wait_for_timeout(400)
        d=await ls(pg)
        print('MIGRAÇÃO v=',d.get('v'),'| xids treino1:',[e.get('xid') for e in d['workouts'][0]['ex']],'| ficha:',[e.get('xid') for e in d['plans'][0]['ex']],'| próprios:',[x['name'] for x in d['xlib']],'| treinos preservados:',len(d['workouts']))
        n=await pg.locator('#xlist .xrow').count();print('BIBLIOTECA itens:',n)
        await pg.fill('#xq','rosca');await pg.wait_for_timeout(150);print('busca "rosca":',await pg.locator('#xlist .xrow').count())
        await pg.fill('#xq','');await pg.click('[data-a=xg][data-g="Pernas"]');await pg.wait_for_timeout(150);print('filtro Pernas:',await pg.locator('#xlist .xrow').count())
        await pg.click('details.more summary');await pg.select_option('#xf-eq','maquina');await pg.wait_for_timeout(150);print('Pernas+Máquina:',await pg.locator('#xlist .xrow').count())
        await pg.select_option('#xf-eq','');await pg.click('[data-a=xg][data-g=""]');await pg.wait_for_timeout(100)
        await pg.click('details.more summary');await pg.wait_for_timeout(100);await pg.click('.bm-m[data-m="triceps"] path >> nth=0');await pg.wait_for_timeout(200);print('recomendados no toque:',await pg.locator('#dlg .xmain').count());await pg.click('#dlg [data-a=xm]');await pg.wait_for_timeout(200);print('mapa tríceps (princ.+sec.):',await pg.locator('#xlist .xrow').count())
        await pg.click('[data-a=xm][data-m=""]');await pg.wait_for_timeout(100)
        await pg.click('[data-a=xfav][data-id="supino-reto"]');await pg.wait_for_timeout(100);await pg.click('[data-a=xtab][data-t=fav]');await pg.wait_for_timeout(100);print('favoritos:',await pg.locator('#xlist .xmain b').all_text_contents())
        await pg.click('[data-a=xtab][data-t=rec]');await pg.wait_for_timeout(100);print('recentes:',await pg.locator('#xlist .xmain b').all_text_contents())
        # detalhe
        await pg.goto(U+'#exercicio:supino-reto');await pg.wait_for_timeout(600)
        print('DETALHE passos:',await pg.locator('.xsteps li').count(),'| erros/dicas h3:',await pg.locator('main .panel h3').all_text_contents(),'| sessões:',(await pg.text_content('#x-hist .ph')).strip(),'| semelhantes:',await pg.locator('#x-sim .xrow').count())
        await pg.fill('[data-xperm="supino-reto"]','Banco na posição 4');await pg.wait_for_timeout(100)
        await pg.screenshot(path=OUT+'p1_detail.png',full_page=True)
        # exercício próprio: criar, renomear, apagar
        await pg.goto(U+'#biblioteca');await pg.wait_for_timeout(200);await pg.click('[data-a=xnew]');await pg.fill('#xf-name','Remada T');await pg.select_option('#xf-mus','dorsais');await pg.select_option('#xf-mov','ph');await pg.click('[data-k=eq][data-v=barra]');await pg.fill('#xf-ins','Passo 1\nPasso 2');await pg.click('#xform button[type=submit]');await pg.wait_for_timeout(300)
        print('CRIADO:',await pg.text_content('h1'),'| hash',await pg.evaluate('location.hash'),'| passos:',await pg.locator('.xsteps li').count())
        await pg.click('[data-a=xedit]');await pg.fill('#xf-name','Supino');await pg.click('#xform button[type=submit]');await pg.wait_for_timeout(150);print('nome duplicado bloqueado:',await pg.text_content('#toast-t'))
        await pg.fill('#xf-name','Remada T barra');await pg.click('#xform button[type=submit]');await pg.wait_for_timeout(200);print('renomeado:',await pg.text_content('h1'))
        cid=(await ls(pg))['xlib'];print('próprios agora:',[(x['id'],x['name']) for x in cid])
        await pg.goto(U+'#exercicio:u-remada-cavalinho');await pg.wait_for_timeout(300);await pg.click('[data-a=xedit]');await pg.fill('#xf-name','Remada cavalinho na máquina');await pg.click('#xform button[type=submit]');await pg.wait_for_timeout(200)
        d=await ls(pg);print('renomear mantém histórico:',d['workouts'][0]['ex'][1]['name'],d['workouts'][0]['ex'][1]['xid'],'| ficha:',d['plans'][0]['ex'][1]['name'],'| sessões no detalhe:',(await pg.text_content('#x-hist .ph')).strip())
        # ficha: da biblioteca e substituir
        await pg.goto(U+'#planos');await pg.wait_for_timeout(200);await pg.click('[data-a=xpick][data-mode=plan]');await pg.fill('#xpq','face');await pg.wait_for_timeout(150);await pg.click('#xpl [data-a=xpicked]');await pg.wait_for_timeout(200)
        print('FICHA após biblioteca:',[e['name'] for e in (await ls(pg))['plans'][0]['ex']])
        await pg.click('.pex2[data-k="0"] [data-a=pcfg]');await pg.wait_for_timeout(150);await pg.fill('#dlg [data-pe=tempo]','3-1-1');await pg.fill('#dlg [data-pe=note]','Amplitude completa');await pg.click('#dlg [data-a=xpswap]');await pg.wait_for_timeout(200)
        alts=await pg.locator('#xpl .xmain b').all_text_contents();print('alternativas ao supino:',alts[:6])
        await pg.keyboard.press('Escape');await pg.wait_for_timeout(100)
        d=await ls(pg);print('ficha ex0 tempo/nota:',d['plans'][0]['ex'][0].get('tempo'),'|',d['plans'][0]['ex'][0].get('note'))
        # treino
        await pg.goto(U+'#config');await pg.wait_for_timeout(200);await pg.check('#cfg-rir');await pg.check('#cfg-rpe');await pg.wait_for_timeout(100)
        await pg.goto(U+'#treinar');await pg.wait_for_timeout(200);await pg.click('[data-a=start][data-id=pA]');await pg.wait_for_timeout(300)
        print('SESSÃO notas no card:',(await pg.text_content('.ex[data-i="0"] .exnote')).replace('\n',' | '),'| colunas:',await pg.locator('.ex[data-i="0"] .set.hd span').all_text_contents())
        await pg.fill('.ex[data-i="0"] .set[data-j="0"] input[data-f=kg]','70');await pg.fill('.ex[data-i="0"] .set[data-j="0"] input[data-f=rir]','2');await pg.fill('.ex[data-i="0"] .set[data-j="0"] input[data-f=rpe]','8')
        await pg.fill('.ex[data-i="0"] .set[data-j="1"] input[data-f=kg]','100');await pg.fill('.ex[data-i="0"] .set[data-j="1"] input[data-f=reps]','20')
        await pg.click('.ex[data-i="0"] .set[data-j="1"] [data-a=stype]');await pg.wait_for_timeout(150);print('tipos no diálogo:',await pg.locator('#dlg [data-a=stset]').count());await pg.click('#dlg [data-a=stset][data-t=rp]');await pg.wait_for_timeout(150)
        print('rótulo série 2:',await pg.text_content('.ex[data-i="0"] .set[data-j="1"] .stype'))
        await pg.click('.ex[data-i="0"] [data-a=exmenu]');await pg.click('#dlg [data-a=xhist]');await pg.wait_for_timeout(150);print('HISTÓRICO rápido:',(await pg.text_content('#dlg .out')).strip(),'| sessão continua:',await pg.evaluate("!!localStorage.getItem('treinos.sessao')"));await pg.click('#dlg [data-a=dlgclose]')
        await pg.click('.ex[data-i="0"] [data-a=exmenu]');await pg.click('#dlg [data-a=xnotes]');await pg.wait_for_timeout(100);await pg.fill('#dlg [data-xsess]','Última série pesada');await pg.click('#dlg [data-a=dlgdone]');await pg.wait_for_timeout(100)
        await pg.click('.ex[data-i="0"] [data-a=exmenu]');await pg.click('#dlg [data-a=xtempo]');await pg.wait_for_timeout(100);await pg.click('#dlg details summary');await pg.fill('#dlg [data-xtp="0"][data-j="1"]','2-0-x');await pg.click('#dlg [data-a=dlgdone]');await pg.wait_for_timeout(100)
        await pg.click('.ex[data-i="1"] [data-a=exmenu]');await pg.click('#dlg [data-a=xswap]');await pg.wait_for_timeout(150);sw=await pg.locator('#xpl .xmain b').all_text_contents();print('SUBSTITUIR remada cavalinho -> opções:',sw[:4]);await pg.click('#xpl [data-a=xpicked] >> nth=0');await pg.wait_for_timeout(200)
        print('após troca:',await pg.locator('.ex h3').all_text_contents(),'| séries mantidas:',await pg.locator('.ex[data-i="1"] .set:not(.hd)').count())
        await pg.fill('.ex[data-i="1"] .set[data-j="0"] input[data-f=reps]','10');await pg.fill('.ex[data-i="1"] .set[data-j="0"] input[data-f=kg]','50')
        await pg.screenshot(path=OUT+'p1_sess.png',full_page=True)
        await pg.click('.big[data-a=finish]');await pg.wait_for_timeout(300);await pg.keyboard.press('Escape')
        w=(await ls(pg))['workouts'][-1];e0=w['ex'][0]
        print('SALVO ex0:',e0.get('xid'),e0.get('note'),e0.get('tempo'),[ (s.get('kg'),s.get('reps'),s.get('t'),s.get('rir'),s.get('rpe'),s.get('tp')) for s in e0['sets']],'| ex1:',w['ex'][1]['name'],w['ex'][1]['xid'])
        await pg.goto(U+'#progresso');await pg.wait_for_timeout(400)
        rec=[t.strip() for t in await pg.locator('.li').all_text_contents() if 'Supino reto' in t];print('RECORDE supino (rest-pause 100x20 fora do 1RM):',rec[:1])
        await pg.goto(U+'#exercicio:u-remada-cavalinho');await pg.wait_for_timeout(300);print('histórico do substituído preservado:',(await pg.text_content('#x-hist .ph')).strip())
        await pg.goto(U+'#config');await pg.wait_for_timeout(200);await pg.click('[data-a=export]');await pg.wait_for_timeout(300)
        ex=json.loads(await pg.text_content('#jsonout'));print('BACKUP versao',ex['versao'],'| chaves novas:',[k for k in ['xlib','xnotes','xfav','eqp','rir'] if k in ex],'| nota perm:',ex['xnotes'])
        await pg.click('details.more:has(#imp-txt) summary');await pg.fill('#imp-txt',json.dumps({**V1,"app":"controle-de-treinos","versao":1}));await pg.click('[data-a=imptxt]');await pg.wait_for_timeout(400)
        d=await ls(pg);print('IMPORT v1 -> v',d['v'],'| treinos',len(d['workouts']),'| xid supino:',d['workouts'][0]['ex'][0].get('xid'),'| próprios:',[x['name'] for x in d['xlib']])
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
srv=subprocess.Popen([sys.executable,'-m','http.server','8779','-d',ASSETS],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
U='http://localhost:8779/index.html'
ST={"workouts":[],"plans":[{"id":"pA","name":"A · Peito","ex":[{"name":"Supino reto","group":"Peito","sets":2,"reps":10}]}],"goals":[],"body":[],"rest":90,"profile":{"nome":"Otávio"}}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        ctx=await b.new_context(viewport={'width':390,'height':800});pg=await ctx.new_page()
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        # estados vazios
        await pg.goto(U+'#progresso');await pg.wait_for_timeout(300)
        print('vazio evolução:',(await pg.text_content('.empty')).strip()[:40],'| botão:',await pg.locator('.empty [data-a=go]').count())
        await pg.goto(U+'#historico');await pg.wait_for_timeout(200);print('vazio histórico:',(await pg.text_content('.empty')).strip()[:40])
        await pg.goto(U+'#painel');await pg.wait_for_timeout(200);print('início sem treinos:',await pg.text_content('h1'))
        await pg.evaluate("localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(ST)));await pg.reload();await pg.wait_for_timeout(300)
        # treino completo
        await pg.goto(U+'#treinar');await pg.wait_for_timeout(200)
        await pg.click('[data-a=start][data-id=pA]');await pg.wait_for_timeout(300)
        await pg.fill('.ex[data-i="0"] .set[data-j="0"] input[data-f=kg]','60');await pg.fill('.ex[data-i="0"] .set[data-j="1"] input[data-f=kg]','60')
        await pg.click('.ex[data-i="0"] .set[data-j="0"] [data-a=done]');await pg.wait_for_timeout(100)
        print('progresso 1/2:',await pg.get_attribute('#sprog','style'),'| alld:',await pg.locator('.ex.alld').count())
        await pg.click('.ex[data-i="0"] .set[data-j="1"] [data-a=done]');await pg.wait_for_timeout(100)
        print('progresso 2/2:',await pg.get_attribute('#sprog','style'),'| alld:',await pg.locator('.ex.alld').count(),'| descanso visível:',await pg.is_visible('#rest'))
        await pg.click('[data-a=rest-stop]')
        await pg.fill('#nx','Crucifixo');await pg.click('#fx button');await pg.wait_for_timeout(200)
        print('exercícios:',await pg.locator('.ex').count(),'| números:',await pg.locator('.exn').all_text_contents())
        await pg.click('.ex[data-i="1"] [data-a=addset]');await pg.wait_for_timeout(100)
        n=await pg.locator('.ex[data-i="1"] .set:not(.hd)').count();await pg.click('.ex[data-i="1"] .set[data-j="0"] [data-a=rmset]');await pg.wait_for_timeout(100)
        print('séries crucifixo:',n,'->',await pg.locator('.ex[data-i="1"] .set:not(.hd)').count())
        # teclado: viewport encolhe com campo focado
        await pg.focus('.ex[data-i="1"] .set[data-j="0"] input[data-f=kg]');await pg.set_viewport_size({'width':390,'height':420});await pg.wait_for_timeout(500)
        print('teclado: kb=',await pg.evaluate("document.body.classList.contains('kb')"),'| barra visível:',await pg.is_visible('#nav'))
        await pg.evaluate('document.activeElement.blur()');await pg.set_viewport_size({'width':390,'height':800});await pg.wait_for_timeout(400)
        print('sem teclado: barra visível:',await pg.is_visible('#nav'))
        await pg.click('.big[data-a=finish]');await pg.wait_for_timeout(400)
        print('após finalizar dlg:',await pg.evaluate('document.querySelector("#dlg").open'))
        if await pg.evaluate('document.querySelector("#dlg").open'):
            await pg.screenshot(path=OUT+'r_finish.png');await pg.click('#dlg [data-a=dlgclose], #dlg [data-a=dlgdone]')
        d=json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"));w=d['workouts'][-1]
        print('salvo:',w['name'],[(e['name'],[(x.get('kg'),x.get('reps')) for x in e['sets']]) for e in w['ex']])
        # histórico
        await pg.goto(U+'#historico');await pg.wait_for_timeout(300)
        print('mês:',(await pg.text_content('.month')).strip())
        await pg.click('[data-a=filt][data-t=cardio]');await pg.wait_for_timeout(150)
        print('filtro cardio:',(await pg.text_content('#hlist .empty')).strip()[:30])
        await pg.click('#hlist [data-a=filt][data-clear]');await pg.wait_for_timeout(150);print('após limpar itens:',await pg.locator('#hlist .item').count())
        await pg.click('#hlist .item [data-a=del]');await pg.wait_for_timeout(100);print('1º toque excluir ->',await pg.text_content('#hlist .item [data-a=del]'))
        await pg.click('#hlist .item [data-a=del]');await pg.wait_for_timeout(150);print('itens após excluir:',await pg.locator('#hlist .item').count())
        await pg.click('#toast-b');await pg.wait_for_timeout(200);print('após desfazer:',await pg.locator('#hlist .item').count())
        # início e evolução com dados
        await pg.goto(U+'#painel');await pg.wait_for_timeout(300)
        print('início:',await pg.text_content('h1'),'|',await pg.locator('.week .d-m').count(),'dia(s) marcados | recente:',(await pg.text_content('.item.last h3')).strip()[:25])
        await pg.goto(U+'#progresso');await pg.wait_for_timeout(300);print('evolução seções:',await pg.locator('main h2').all_text_contents())
        # perfil -> config, tema
        await pg.goto(U+'#perfil');await pg.wait_for_timeout(200);await pg.click('.linkcard [data-a=go]');await pg.wait_for_timeout(200)
        await pg.click('[data-a=theme][data-m=noturno]');await pg.wait_for_timeout(200)
        print('tema:',await pg.evaluate("document.documentElement.dataset.theme"),'| fundo:',await pg.evaluate("getComputedStyle(document.body).backgroundColor"),'| erro:',await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--err')"))
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

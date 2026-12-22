import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json, datetime as dt
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8777','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
T=dt.date.today()
def d(n): return (T-dt.timedelta(days=n)).isoformat()
W=[]
for k,n in enumerate([40,37,33,30,26,23,19,16,12,9,5,2,1]):
    W.append({"id":"m%d"%k,"type":"musc","date":d(n),"name":"A · Peito" if k%2==0 else "B · Costas","planId":"pA" if k%2==0 else "pB","dur":55,
      "ex":[{"name":"Supino reto","group":"Peito","sets":[{"kg":60+k,"reps":10,"done":True},{"kg":60+k,"reps":9,"done":True}]},{"name":"Remada curvada","group":"Costas","sets":[{"kg":50+k,"reps":10,"done":True}]}]})
W.append({"id":"c1","type":"cardio","date":d(3),"name":"Corrida","mod":"Corrida","km":"5","min":"28","ex":[]})
W.append({"id":"h1","type":"hiit","date":d(0),"name":"Circuito","fmt":"AMRAP","min":"20","rpe":"8","ex":[]})
W.sort(key=lambda w:w['date'])
ST={"workouts":W,"plans":[{"id":"pA","name":"A · Peito","ex":[{"name":"Supino reto","group":"Peito","sets":3,"reps":10,"prog":"carga","inc":"2.5"},{"name":"Crucifixo","group":"Peito","sets":3,"reps":12}]},{"id":"pB","name":"B · Costas","ex":[{"name":"Remada curvada","group":"Costas","sets":4,"reps":8}]}],
 "goals":[{"id":"g1","kind":"freq","target":"4"}],"body":[{"date":d(60),"peso":78},{"date":d(5),"peso":76,"cint":84}],"rest":90,"profile":{"nome":"Otávio André","sexo":"M","altura":"175","nasc":"2005-05-10"}}
VIEWS=['painel','treinar','historico','progresso','perfil','config','coach','planos','biblioteca','exercicio:supino-reto','musculos','ciclos','calendario','relatorios','conquistas','timer','corpo','metodos']
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        errs=[]
        for theme in ['light','dark']:
          for w,h,tag in [(360,780,'s'),(390,820,'m'),(430,900,'x'),(760,1000,'t'),(1024,900,'l')]:
            ctx=await b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,color_scheme=theme)
            pg=await ctx.new_page();pg.on('response',lambda r: r.status>=400 and errs.append(str(r.status)+' '+r.url));pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append('console:'+m.text))
            await pg.add_init_script("if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(ST)))
            for v in VIEWS:
                await pg.goto('http://localhost:8777/index.html#'+v);await pg.wait_for_timeout(350)
                ov=await pg.evaluate('''()=>{const W=document.documentElement.clientWidth;return [...document.querySelectorAll('#main *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>W+1&&!e.closest('.secnav,.scroll,.fig,svg')}).slice(0,4).map(e=>e.tagName+'.'+e.className+' '+Math.round(e.getBoundingClientRect().right))}''')
                if ov: print(theme,tag,v,'OVERFLOW',ov)
                if tag in('s','t') and (theme=='light' or v in('painel','musculos','calendario','timer','exercicio:supino-reto')):
                    await pg.screenshot(path=OUT+f'r_{theme}_{tag}_{v}.png',full_page=True)
            # sessão
            await pg.goto('http://localhost:8777/index.html#treinar');await pg.wait_for_timeout(300)
            await pg.click('[data-a=start][data-id=pA]');await pg.wait_for_timeout(400)
            await pg.screenshot(path=OUT+f'r_{theme}_{tag}_sess.png',full_page=True)
            await pg.evaluate("localStorage.removeItem('treinos.sessao')")
            await ctx.close()
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

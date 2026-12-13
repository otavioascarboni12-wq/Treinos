import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8772','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
MOCK=r"""
window.__cloud={'w-c1':{id:'c1',type:'cardio',date:'2026-12-01',name:'Corrida',mod:'Corrida',km:5,min:30,ex:[]},'cfg':{plans:[{id:'pc',name:'Ficha da nuvem',ex:[]}],goals:[],body:[{date:'2026-11-01',peso:80}],profile:{nome:'Otávio'}}};
window.__writes=[];
Object.defineProperty(window,'FB',{configurable:true,get(){return window.__fbmock},set(v){}});
window.__fbmock={init(){let cb=null,user=null;return{
 onUser(f){cb=f;setTimeout(()=>f(user),10)},
 signIn(e,p){if(p!=='segredo1')return Promise.reject({code:'auth/invalid-credential'});user={uid:'u1',email:e};setTimeout(()=>cb(user),10);return Promise.resolve()},
 signUp(e,p){return Promise.reject({code:'auth/email-already-in-use'})},
 reset(){return Promise.resolve()},signOut(){user=null;cb(null);return Promise.resolve()},
 collection(uid){return{doc:id=>({set:v=>{__writes.push(id);__cloud[id]=v;return Promise.resolve()},delete:()=>Promise.resolve()}),get:async()=>({docs:Object.entries(__cloud).map(([id,v])=>({id,data:()=>v}))})}}}}};
"""
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':390,'height':820},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        local={"workouts":[{"id":"l1","type":"musc","date":"2026-12-02","name":"Local","dur":40,"ex":[{"name":"Supino reto","group":"Peito","sets":[{"kg":60,"reps":8}]}]}],"plans":[{"id":"pl","name":"Ficha local","ex":[]}],"goals":[],"body":[],"rest":90,"profile":{}}
        await pg.add_init_script(MOCK+"if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(local)))
        await pg.goto('http://localhost:8772/index.html#config');await pg.wait_for_timeout(500)
        el=await pg.query_selector('#c-conta');await el.screenshot(path=OUT+'k1.png')
        await pg.fill('#fa-email','otavio@exemplo.com');await pg.fill('#fa-pass','errada1');await pg.click('#fa button[data-m=in]');await pg.wait_for_timeout(300)
        print('toast errado:',await pg.text_content('#toast-t'))
        await pg.fill('#fa-pass','segredo1');await pg.click('#fa button[data-m=in]');await pg.wait_for_timeout(600)
        print('toast ok:',await pg.text_content('#toast-t'),'| sync:',await pg.text_content('#sync'))
        el=await pg.query_selector('#c-conta');await el.screenshot(path=OUT+'k2.png')
        S=await pg.evaluate("JSON.parse(localStorage.getItem('treinos.v1'))")
        print('workouts',[w['id'] for w in S['workouts']],'plans',[x['name'] for x in S['plans']],'body',len(S['body']),'nome',S['profile'].get('nome'))
        print('writes',await pg.evaluate('__writes'))
        await pg.click('[data-a=fbout]');await pg.click('[data-a=fbout]');await pg.wait_for_timeout(300)
        print('após sair:',await pg.text_content('#sync'),'| dados locais:',len(json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"))['workouts']))
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

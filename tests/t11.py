import os as _os
ASSETS=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'..','app','src','main','assets')
OUT=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'out')+_os.sep
_os.makedirs(OUT,exist_ok=True)
LAUNCH={'executable_path':'/opt/google/chrome/chrome'} if _os.path.exists('/opt/google/chrome/chrome') else {}
import asyncio, subprocess, sys, json
from playwright.async_api import async_playwright
root=ASSETS
srv=subprocess.Popen([sys.executable,'-m','http.server','8776','-d',root],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
HC={"passos":[{"dia":"2026-12-%02d"%d,"passos":6000+d*300} for d in range(1,14)],"sono":[{"inicio":"2026-12-%02dT23:30:00Z"%d,"fim":"2026-12-%02dT07:00:00Z"%(d+1),"horas":7.5-d*0.1} for d in range(1,13)],"fc":[{"dia":"2026-12-%02d"%d,"min":55,"media":72,"max":150} for d in range(6,14)],"peso":[{"quando":"2026-12-10T08:00:00Z","kg":76.2}],"exercicios":[{"inicio":"2026-12-11T18:00:00Z","min":35,"tipo":56,"titulo":"Corrida","app":"com.sec.android.app.shealth"}],"dias":14}
BR="""window.__sent=[];window.AndroidBridge={setWidget(){},setTheme(){},healthAvailable:()=>true,
healthRead(d){setTimeout(()=>__hcRead(true,%s),30)},
aiRequest2(id,prov,key,body){window.__prov=prov;window.__key=key;return this.aiRequest(id,key,body)},
aiRequest(id,key,body){__sent.push(JSON.parse(body));const b=JSON.parse(body);let r;
 const f=window.__fail&&__fail(b.model);if(f){setTimeout(()=>__aiDone(id,false,f),20);return}
 if(key==='ruim'){setTimeout(()=>__aiDone(id,false,'HTTP 401 {"error":"invalid key"}'),20);return}
 if(/ficha/i.test(b.messages[b.messages.length-1].content))r={choices:[{message:{role:'assistant',content:'Montei uma ficha **A** focada em peito:\\n- 4 exercícios\\n- progressão de carga',tool_calls:[{id:'t1',type:'function',function:{name:'criar_ficha',arguments:JSON.stringify({nome:'A · Peito e tríceps',exercicios:[{nome:'Supino reto',grupo:'Peito',series:4,reps:8,progressao:'carga',incremento_kg:2.5},{nome:'Tríceps corda',grupo:'Tríceps',series:3,reps:12}]})}}]}}]};
 else r={choices:[{message:{role:'assistant',content:'### Sua semana\\n- Você treinou **3 vezes**.\\n- Dormiu em média 6,9 h.\\nDurma mais.'}}]};
 setTimeout(()=>__aiDone(id,true,JSON.stringify(r)),40)}};""" % json.dumps(json.dumps(HC))
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**LAUNCH)
        pg=await b.new_page(viewport={'width':390,'height':820},device_scale_factor=2)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        st={"workouts":[{"id":"w1","type":"musc","date":"2026-12-10","name":"A","dur":50,"ex":[{"name":"Supino reto","group":"Peito","sets":[{"kg":60,"reps":8}]}]}],"plans":[],"goals":[],"body":[],"rest":90,"profile":{"nome":"Otávio","sexo":"M","altura":"175"}}
        await pg.add_init_script(BR+"if(!localStorage.getItem('treinos.v1'))localStorage.setItem('treinos.v1',%s)"%json.dumps(json.dumps(st)))
        await pg.goto('http://localhost:8776/index.html#coach');await pg.wait_for_timeout(300)
        await pg.screenshot(path=OUT+'m0.png')
        await pg.goto('http://localhost:8776/index.html#config');await pg.wait_for_timeout(300)
        await pg.click('[data-a=hcread]');await pg.wait_for_timeout(300)
        await pg.fill('#ai-key','chave-teste');await pg.press('#ai-key','Tab');await pg.wait_for_timeout(200)
        el=await pg.query_selector('#c-ia');await el.screenshot(path=OUT+'m1.png')
        await pg.goto('http://localhost:8776/index.html#painel');await pg.wait_for_timeout(400)
        await pg.screenshot(path=OUT+'m2.png',full_page=True)
        await pg.click('[data-a=aiq][data-i="0"] >> nth=0');await pg.wait_for_timeout(600)
        print('dbg:',await pg.evaluate('location.hash'),await pg.evaluate("localStorage.getItem('treinos.ia')"));await pg.screenshot(path=OUT+'m_dbg.png');await pg.click('[data-a=aiq][data-i="1"]');await pg.wait_for_timeout(300)
        print('prefill:',await pg.input_value('#ai-in'))
        await pg.fill('#ai-in','Monte uma ficha para peito e tríceps');await pg.click('#fai button');await pg.wait_for_timeout(600)
        await pg.screenshot(path=OUT+'m3.png',full_page=True)
        await pg.click('[data-a=aisave]');await pg.wait_for_timeout(300)
        d=json.loads(await pg.evaluate("localStorage.getItem('treinos.v1')"));print('fichas:',[(x['name'],[(e['name'],e['sets'],e['reps'],e.get('prog')) for e in x['ex']]) for x in d['plans']])
        sent=await pg.evaluate('__sent');ctx=sent[0]['messages'][0]['content']
        print('modelo:',sent[0]['model'],'| tools:',sent[0]['tools'][0]['function']['name'],'| contexto tem Samsung:', 'Samsung Health' in ctx, '| passos:', 'passos por dia' in ctx)
        print('chave no backup?', 'chave-teste' in await pg.evaluate("localStorage.getItem('treinos.v1')"))
        await pg.goto('http://localhost:8776/index.html#config');await pg.fill('#ai-key','ruim');await pg.press('#ai-key','Tab');await pg.click('[data-a=aitest]');await pg.wait_for_timeout(300)
        print('teste chave ruim:',await pg.text_content('#toast-t'))
        # provedores
        await pg.goto('http://localhost:8776/index.html#config');await pg.wait_for_timeout(200)
        print('PROVEDOR padrão:',await pg.evaluate("JSON.parse(localStorage.getItem('treinos.ia')).prov"),'| enviado para:',await pg.evaluate('window.__prov'),'| modelo:',(await pg.evaluate('__sent'))[0]['model'],'| papel:',(await pg.evaluate('__sent'))[0]['messages'][0]['role'])
        await pg.click('[data-a=aiprov][data-p=groq]');await pg.wait_for_timeout(150);print('Groq sem chave ainda:',repr(await pg.input_value('#ai-key')))
        await pg.fill('#ai-key','gk');await pg.press('#ai-key','Tab');await pg.click('[data-a=aitest]');await pg.wait_for_timeout(300)
        last=(await pg.evaluate('__sent'))[-1];print('GROQ enviado para:',await pg.evaluate('window.__prov'),await pg.evaluate('window.__key'),'| modelo:',last['model'])
        await pg.click('[data-a=aiprov][data-p=meta]');await pg.fill('#ai-key','mk');await pg.press('#ai-key','Tab');await pg.click('[data-a=aitest]');await pg.wait_for_timeout(300)
        last=(await pg.evaluate('__sent'))[-1];print('META:',await pg.evaluate('window.__prov'),last['model'],'| chaves separadas:',await pg.evaluate("JSON.parse(localStorage.getItem('treinos.ia')).keys"))
        await pg.evaluate("localStorage.setItem('treinos.ia',JSON.stringify({key:'antiga',model:'muse-spark-1.3',saude:true}))");await pg.reload();await pg.wait_for_timeout(300)
        print('MIGRAÇÃO chave antiga -> provedor:',await pg.evaluate("document.querySelector('#c-ia .seg .on')?.textContent"),'| chave:',await pg.input_value('#ai-key'))
        # servidor cheio, limite e chave inválida
        E503='HTTP 503 [{"error":{"code":503,"message":"This model is currently experiencing high demand."}}]'
        await pg.evaluate("localStorage.setItem('treinos.ia',JSON.stringify({prov:'gemini',keys:{gemini:'k'},models:{},saude:true}));localStorage.removeItem('treinos.chat')");await pg.goto('http://localhost:8776/index.html#coach');await pg.reload();await pg.wait_for_timeout(300)
        async def ask(js,ms):
            await pg.evaluate("window.__sent=[];window.__fail="+js+";0");await pg.fill('#ai-in','oi');await pg.click('#fai button');await pg.wait_for_timeout(ms)
            return [x['model'] for x in await pg.evaluate('__sent')],await pg.locator('.msg').last.inner_text()
        e=json.dumps(E503)
        r=await ask("(()=>{let n=0;return m=>n++?'':%s})()"%e.replace("n++","n++"),3500);print('503 uma vez:',r)
        r=await ask("m=>m==='gemini-3.8-flash'?%s:''"%e,3500);print('503 no principal:',r)
        r=await ask("m=>m==='gemini-3.8-flash'?'HTTP 429 quota':''",600);print('429 no principal:',r)
        r=await ask("m=>%s"%e,3500);print('503 em todos:',r)
        await pg.screenshot(path=OUT+'m503.png')
        n=await pg.locator('.msg.user').count();await pg.evaluate('window.__fail=null');await pg.click('[data-a=airetry]');await pg.wait_for_timeout(500);print('tentar de novo:',await pg.locator('.msg.erro').count(),'erros | perguntas',n,'->',await pg.locator('.msg.user').count())
        r=await ask("m=>'HTTP 400 [{\"error\":{\"message\":\"API key not valid.\"}}]'",600);print('chave inválida 400:',r)
        print('errors',errs);await b.close()
asyncio.run(main());srv.kill()

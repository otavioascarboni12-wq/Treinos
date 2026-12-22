# Treinos: contexto para agentes (OpenCode, Claude Code e afins)

App Android pessoal de registro e acompanhamento de treinos (musculação, cardio e HIIT). Dono: Otávio (conta GitHub `otavioascarboni12-wq`). Estado atual (13/12/2026), Fases 1 a 5 do plano de evolução concluídas, Treinador com Gemini/Groq/Muse e mapa muscular anatômico.

## Como trabalhar com o usuário

- Responda sempre em **português do Brasil**.
- O usuário está aprendendo programação: mude **pouco a pouco** e explique, em linguagem simples, o que mudou em cada passo e como conferir.
- Em relatórios e documentos: sem tabelas e sem listas de checkbox. Fontes só no final, uma por linha, no formato `1 - [link]` (número da seção onde foi usada; `1 e 3 - [link]` quando usada em mais de uma).
- Não diga que algo foi testado sem ter rodado o teste. Não declare como pronto o que está pela metade.
- Nunca digite senhas nem credenciais. A chave de assinatura (`app/treinos.jks`) não deve ser recriada (ver Segurança).

## Arquitetura

- **Android nativo em Java** (`app/src/main/java/com/otavio/treinos/`) com um **WebView** que mostra a interface. Pacote `com.otavio.treinos`, minSdk 26, targetSdk/compileSdk 35, AGP 8.7.3, Gradle 8.14.3, Java 17.
- **Toda a interface** está em um arquivo: `app/src/main/assets/index.html` (HTML + CSS + JavaScript sem framework, cerca de 250 KB). O script roda isolado: variáveis como `S` não ficam acessíveis em `window`.
- Assets servidos em `https://appassets.androidplatform.net/` via `shouldInterceptRequest` (MainActivity). Qualquer arquivo novo em `assets/` é servido automaticamente.
- Outros assets: `fb.js` (Firebase JS SDK 13.4.0 empacotado com esbuild, sem CDN), `exercicios.js` (instruções dos exercícios, carregado sob demanda), `fonts/` (Barlow e Barlow Condensed locais), `privacidade.html`.
- **Precisa funcionar offline.** Não adicione dependências de CDN nem bibliotecas grandes.
- `design-system.md` (raiz) é a referência visual obrigatória: cores só por variáveis CSS (`--or`, `--bg`, `--card`, `--ink`, `--mut`, `--line`, `--err`, `--onerr`...), espaçamento só em múltiplos de 4 (`--s1`..`--s16`), raios `--r-sm/md/lg/xl/pill`, botões e campos com 48 de altura, temas claro/escuro via `light-dark()`.

### Java (ponte `window.AndroidBridge`)

- `MainActivity.java`: WebView, seletor de arquivos/fotos, ponte JS. Métodos: `saveFile(nome, dados)` (texto ou `base64:...` para PDF/PNG; tipo pelo sufixo .json/.csv/.pdf/.png/.svg), `restStart(fimMs)`, `restStop()`, `timerPhase(fimMs, titulo, tituloFim, textoFim)`, `shareText(titulo, texto)`, `setWidget(json)`, `setTheme(escuro)`, `healthAvailable`, `healthSync`, `healthDelete`, `healthRead(dias)`, `googleSignIn(clientId)`, `aiRequest2(id, provedor, chave, corpo)` (POST só para a lista fixa: `gemini`, `groq`, `meta`; `aiRequest` antigo = Meta).
- Respostas do Java chegam por funções globais: `window.__saveDone`, `__googleDone`, `__hcRead`, `__aiDone`.
- `Health.java` (Health Connect, leitura e escrita), `GoogleLogin.java` (Credential Manager), `Rest.java` + `RestReceiver.java` (notificação/alarme do descanso e do timer HIIT), `TreinosWidget.java` (widget).
- No JS, sempre chame o nativo por `call('metodo', ...args)`, que ignora métodos ausentes (navegador comum).

## Dados (versão 2)

- `localStorage`: `treinos.v1` (objeto principal `S`), `treinos.sessao` (treino em andamento), `treinos.tema`, `treinos.ia` ({prov, keys:{gemini,groq,meta}, models, saude}: IA do Treinador, NUNCA sincronizar nem exportar), `treinos.chat`, `treinos.hc` (leitura do Health Connect). Fotos no IndexedDB `treinos-fotos`.
- `S` tem: `workouts`, `plans`, `goals`, `body`, `photos`, `rest`, `profile` (inclui `lim`, limitações), `bar`, `plates`, `hc`, `rpe`, `rir`, `xlib` (exercícios próprios), `xnotes` ({idExercicio: nota permanente}), `xfav`, `eqp` (equipamentos disponíveis), `cycles`, `sched` (calendário: {data: {p: idFicha|'rest'|''}}), `mgoals` (metas de séries por músculo), `secw` (peso das séries indiretas), `achOff`, `v: 2`, `sample`.
- Treino: `{id, type:'musc'|'cardio'|'hiit', date:'AAAA-MM-DD', name, notes, dur, t0, planId, ex:[{name, xid, group, ss, note, tempo, sets:[{kg, reps, t, rpe, rir, tp, tr}]}]}`. Tipos de série `t`: `w` aquecimento, `d` drop, `f` falha, `rp` rest-pause, `my` myo-reps, `cl` cluster, `pa` parciais, `s7` 7x7x7 (`rp/my/cl/pa/s7` contam volume, não 1RM/recordes: `NOPR`).
- Exercícios: catálogo `XC` (71, IDs fixos como `supino-reto`) + `S.xlib` (IDs `u-...`). Funções: `X(id)`, `xidOf(nome)` (aceita apelidos), `ensureX(nome, grupo)` (cria exercício próprio para nome novo), `xOfE(e)`.
- **Ao criar um campo novo em `S`**: inclua em `norm()`/`migrate()` (com padrão seguro), `cfgBody()` (nuvem), `exportData()` (backup) e `mergeCloud()` (união com a nuvem). `norm` descarta campos que não conhece.
- Migração: `migrate()` roda em `norm()` (carregar, importar, mesclar nuvem). Nunca apague registros; backups v1 continuam importando.
- Firebase (projeto `treinos-8c276`): Firestore `users/{uid}/data/cfg` (configurações e listas) e `users/{uid}/data/w-<id>` (um documento por treino). Regra: só o próprio `uid` lê e escreve. Fotos, chave da Meta, conversa e Health Connect não vão para a nuvem.

## Mapa do index.html (procure por estes nomes)

- Telas: objeto `V` (`V.painel`, `V.treinar` → `startView`/`sessView`, `V.historico`, `V.progresso` (Evolução), `V.musculos`, `V.relatorios`, `V.conquistas`, `V.perfil`, `V.config`, `V.coach`, `V.planos`, `V.biblioteca`, `V.exercicio`, `V.ciclos`, `V.calendario`, `V.timer`).
- Rotas pelo hash; parâmetro com dois-pontos: `#exercicio:supino-reto` (vai para `xcur`). `go(v)`, `route()`, `render()`.
- Cliques: um único `document.addEventListener('click', ...)` com `data-a="acao"`. **Armadilhas**: ações que começam com `x` e têm `data-i` caem no bloco da sessão; ações que começam com `p` dentro de `[data-pid]` caem no bloco das fichas. Coloque handlers novos antes desses blocos ou use outro prefixo.
- Diálogo único `#dlg` (`openDlg`, `closeDlg`, `dlgHead`). Avisos: `toast(msg, desfazer)`. Confirmação de ação destrutiva: `armed(botao, 'Confirmar')`.
- Gráficos SVG próprios: `CH.<nome>` + `<div class="fig" data-c="<nome>">`; helpers `barsChart`, `lineChart`, `weekly`.
- Treinador (IA): provedores em `PROV` (Google Gemini `gemini-3.8-flash`, Groq `openai/gpt-oss-120b`, Meta Muse `muse-spark-1.3`), helpers `aiKey()`, `aiModel()`, `aiName()`. `AI_QUICK` (a ordem importa: índices 0 e 1 são usados por botões fixos; acrescente no fim), `aiContext()`, `aiPost()`, `AI_SYS`, ferramenta `criar_ficha` (sempre exige o usuário tocar em "Salvar ficha").
- Cuidado: re-renderizar a tela inteira num evento `change` pode engolir o toque seguinte (já aconteceu no timer). Prefira atualizar só o trecho.

## Build, release e verificação

- GitHub Actions (`.github/workflows/build-apk.yml`) compila a cada push na `main` e publica release `v<n>` com `Treinos.apk`. Link fixo: https://github.com/otavioascarboni12-wq/Treinos/releases/latest/download/Treinos.apk
- `versionCode` = número da execução + 10. Assinatura: `app/treinos.jks`, alias `treinos`, SHA-1 `7B:4C:C4:74:1E:A6:3D:59:86:47:DC:35:F6:61:87:15:05:F8:56:A5` (cadastrado no Firebase para o login Google).
- Verificar uma versão: baixar o APK do link fixo, conferir o SHA-1 (`python3 tests/apkcert.py Treinos.apk`) e comparar `assets/index.html` de dentro do APK com o do repositório.
- Java: o SDK Android completo não é necessário para conferir sintaxe; `javac` com `android.jar` no classpath e um stub de `R` e `GoogleLogin` basta. O build real é no GitHub.
- Firebase empacotado: `fb.js` é gerado com `npx esbuild fb-entry.js --bundle --minify --format=iife --target=es2020` (o `fb-entry.js` não está no repositório; recrie se precisar mudar o SDK).

## Corpo 3D, recomendações e ilustrações

- `corpo3d.js` + `corpo3d.bin`: visualizador WebGL próprio, sem biblioteca, carregado só quando o usuário escolhe 3D (`treinos.corpo` no localStorage). A malha tem só o lado direito (espelhado no desenho) e um rótulo de músculo por vértice; a ordem de `NM` no JS e no gerador precisa ser igual.
- 2D (`bodyMap2`): imagens `corpo2d-f.webp` e `corpo2d-b.webp` com os contornos de `BM` por cima, pintados em `multiply`. Imagem, contornos e malha 3D saem do mesmo gerador; não editar um sem gerar os outros.
- Gerador: `tests/corpo3d_malha.py` (instruções no topo). O corpo vem da malha do MakeHuman, licença CC0.
- `mount3D()` roda a cada `render()`; sem WebGL, volta para o 2D. Toque em músculo (2D ou 3D): `musTap(m)` → lista na tela `#corpo` ou diálogo nas outras. Ranking em `musRec()`.
- `assets/ex/<id>.webp`: ilustrações da Everkinetic (CC BY-SA 4.0: manter o crédito em `exFig` e `ex/LICENCA.txt`), duas posições lado a lado, só o canal alfa importa. A lista de quem tem imagem é `EXI`; `EX1` = uma posição só. 8 exercícios não têm ilustração.
- Treinador: `aiAsk()` repete em erro 5xx e troca para os modelos reserva (`PROV[x].alt`) em 5xx ou 429.

## Métodos e treinos prontos

- `MT` (métodos: 7x7x7, drop set, pirâmides, 5x5...) e `MDL` (treinos prontos), na tela `#metodos`. `mk(n,R)` devolve as séries: `p` = fração do 1RM estimado, `r` = reps, `t` = tipo da série. `ids` = exercícios que combinam.
- O método fica no campo `mt` do exercício (ficha, sessão e treino salvo). Ao iniciar: `planEx` → `planMt` → `mtSets` (repete a carga da última vez no mesmo método; senão sugere pelo 1RM; senão deixa vazio). Exercício com `mt` ignora a progressão da ficha.
- `lastPlain()` = última vez sem método, para a carga leve de um método não virar a carga da série normal. `noRest()` = sem descanso antes de queda (`d`) e das parciais. Descanso do método: `MT[x].rest`.

## Testes (pasta `tests/`)

Scripts Playwright em Python que sobem `python -m http.server` na pasta de assets e simulam a ponte Android e o Firebase. Rodar de dentro de `tests/`: `pip install playwright && python -m playwright install chromium`, depois `python t15.py` etc. Imagens de tela vão para `tests/out/` (não versionar).

- `t6` progressão de carga/reps e pirâmide · `t7` conta e sincronização (Firebase simulado) · `t9` perfil e configurações · `t10` telas de cadastro e cardio/HIIT · `t11` Treinador (API simulada, três provedores e migração da chave antiga) · `t12` varredura visual em 360/390/430/760/1024, claro e escuro · `t13` fluxo completo de treino, histórico, temas, teclado · `t15` Fase 1 (biblioteca, migração, notas, RIR, cadência, substituição, backup) · `t18` métodos e treinos prontos · `t17` corpo 2D/3D, recomendações, ilustrações e volta para o 2D sem WebGL · `t16` Fases 2 a 5 (músculos, ciclos/deload, calendário, relatórios, arquivos, ficha compartilhada, timer, conquistas, atalhos do Muse).
- Todos passavam no build 17. Rode a suíte inteira depois de qualquer mudança. Cada linha `errors []` no fim indica que a página não teve erro de JavaScript.

## Pendências (próximos passos)

1. Testar no celular real o que só foi verificado em navegador: compartilhar, salvar PDF/PNG/CSV, avisos do timer HIIT com a tela bloqueada (o Android só garante o aviso da próxima troca de fase).
2. A sugestão de deload (`deloadSignal`) existe, mas nenhum teste a disparou ainda.

## Segurança

- `app/treinos.jks` e a senha estão no repositório público (e no histórico do Git). Isso mantém a mesma assinatura, mas permite que outra pessoa assine APKs como este. O caminho correto é mover a chave e a senha para os Secrets do GitHub e ler no workflow; isso precisa ser feito pelo próprio usuário. **Não gere uma chave nova**: o app instalado deixaria de aceitar atualizações sem desinstalar e perder os dados locais.
- A configuração do Firebase no código é pública por natureza; a proteção são as regras do Firestore.
- Chaves de IA nunca entram no APK, no repositório, no backup ou na nuvem.

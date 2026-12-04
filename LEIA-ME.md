# Treinos — app Android

Projeto Android que abre o `Controle de Treinos` (HTML) dentro de um WebView.
Não usa nenhuma biblioteca extra: só o WebView que já vem no Android 8 ou mais novo.

## Como gerar o APK

### Opção 1: GitHub (não precisa instalar nada)
1. Crie um repositório **público** no GitHub e envie **todo o conteúdo desta pasta**, inclusive a pasta oculta `.github`.
   No computador: `git init`, `git add .`, `git commit -m "app"`, `git branch -M main`, `git push`.
2. Espere uns 5 minutos. O GitHub gera o APK sozinho e publica em **Releases**.
3. No celular, abra este link (troque pelo seu usuário e repositório) e o APK baixa direto:
   `https://github.com/SEU-USUARIO/SEU-REPOSITORIO/releases/latest/download/Treinos.apk`
   Salve esse link nos favoritos: ele sempre baixa a versão mais nova.

Toda vez que você enviar uma mudança, sai um APK novo no mesmo link. Instale por cima do antigo:
os treinos continuam lá, porque todo APK é assinado com a mesma chave (`app/treinos.jks`).
Não apague nem troque esse arquivo, senão o celular não aceita a atualização.

### Opção 2: Android Studio
1. *File > Open* e escolha esta pasta. Espere o Gradle sincronizar.
2. *Build > Build App Bundle(s) / APK(s) > Build APK(s)*.
3. O arquivo sai em `app/build/outputs/apk/debug/app-debug.apk` (assinado com a mesma chave do GitHub).

## Instalar no celular
Copie o APK para o celular, abra e permita "instalar apps de fontes desconhecidas" quando o Android pedir.

## Onde fica cada coisa
- `app/src/main/assets/index.html`: o app em si (o seu HTML). Para mudar o app, edite aqui e gere o APK de novo.
- `app/src/main/assets/fonts/`: fontes Barlow, para o visual ficar igual sem internet.
- `app/src/main/java/.../MainActivity.java`: a tela Android. Abre o HTML e cuida do botão voltar, das barras do sistema, dos arquivos (backup e fotos) e da ponte `window.AndroidBridge`.
- `app/src/main/java/.../Rest.java` e `RestReceiver.java`: notificação do descanso com contagem regressiva e aviso no fim.
- `app/src/main/java/.../TreinosWidget.java` e `res/layout/widget_treinos.xml`: widget da tela inicial.
- `app/src/main/java/.../Health.java`: envio dos treinos ao Health Connect (Android 14+).
- `app/src/main/assets/privacidade.html`: página de privacidade que o Health Connect exige.
- `app/src/main/AndroidManifest.xml`: nome, ícone e permissões do app.
- `app/src/main/res/`: ícone, nome e tema claro/escuro.
- `app/build.gradle`: versão do app (`versionCode`/`versionName`) e versões do Android.

## O que mudou no HTML
Versão 1.0:
1. As fontes do Google viraram arquivos locais (`@font-face` no começo do `<style>`).
2. Quando roda no app, **Exportar backup** abre a tela de salvar arquivo do Android
   (função `cloud()`, usa `window.AndroidBridge`). No navegador continua igual.

Versão 1.1:
1. Tipo de série: toque no número da série para marcar A (aquecimento), D (drop set) ou F (falha).
   Aquecimento não conta em volume, recordes nem metas (funções `isW` e `wk`). Coluna de RPE por série.
2. Calculadora de anilhas e de aquecimento (botão **Anilhas** em cada exercício e em Perfil > Ajustes,
   onde ficam o peso da barra e as anilhas da sua academia).
3. Supersérie (botão **⛓**): no treino e nas fichas. O descanso só começa no último exercício do bloco.
4. Treino esquecido aberto: a duração vai até a última série concluída. Depois de 3 h aberto,
   o app avisa e deixa você conferir a duração antes de finalizar.
5. Resumo ao finalizar: duração, volume (com comparação com a última vez), séries, recordes e músculos.
6. Notificação do descanso: contagem na tela de bloqueio e vibração no fim (só no APK).
7. Widget da tela inicial: treinos da semana, próxima ficha, último recorde e botão Treinar (só no APK).
8. Fotos de progresso em Perfil, com comparação antes e depois. Ficam no aparelho e entram no backup
   (o **Copiar JSON** não leva as fotos, só o **Exportar backup**).
9. Health Connect em Perfil > Ajustes (só no APK, Android 14 ou mais novo).

## Permissões que o app pede
- **Notificações** (Android 13+): pedida uma vez, no primeiro descanso.
- **Alarmes exatos**: no Android 14+ vem desligada; sem ela o aviso do fim do descanso pode atrasar alguns segundos.
  Para ligar: Configurações > Apps > Treinos > Alarmes e lembretes.
- **Health Connect**: pedida só se você ligar o envio.

## Observação
Os dados do app ficam separados dos dados do navegador. Para levar seus treinos:
no navegador, **Perfil > Exportar backup**; no app, **Perfil > Importar arquivo**.

package com.otavio.treinos;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;

/**
 * Tela única do app: um WebView que mostra o index.html da pasta assets.
 *
 * Os arquivos são servidos num endereço https "falso" (appassets.androidplatform.net),
 * em vez de file://, para o navegador interno tratar a página como segura
 * (localStorage, área de transferência etc. funcionam melhor assim).
 *
 * A página conversa com o Android pelo objeto window.AndroidBridge (classe Bridge, abaixo).
 */
public class MainActivity extends Activity {

    static final String EXTRA_HASH = "hash";      // aba para abrir (ex.: "treinar"), vinda do widget ou da notificação
    static volatile boolean visible = false;      // app na tela? (Rest usa para não notificar à toa)

    private static final String HOST = "appassets.androidplatform.net";
    private static final String BASE = "https://" + HOST + "/";
    private static final int REQ_PICK = 1;    // escolher arquivo (Importar arquivo, fotos)
    private static final int REQ_SAVE = 2;    // salvar arquivo (Exportar backup)
    private static final int REQ_HEALTH = 3;  // permissão do Health Connect
    private static final int REQ_NOTIF = 4;   // permissão de notificação
    private static final int REQ_HEALTH_READ = 5; // ler dados do Samsung Health via Health Connect
    /** Único endereço que a página pode chamar pela ponte da IA (Meta Model API). */
    private static final String AI_URL = "https://api.meta.ai/v1/chat/completions";

    private static final int ORANGE = Color.parseColor("#B93C0A");    // cabeçalho no tema claro
    private static final int PLATE_DARK = Color.parseColor("#1A0B03"); // cabeçalho no noturno
    private static final int BG_DARK = Color.parseColor("#0A0A0A");

    private WebView web;
    private View topBar, bottomBar;
    private LinearLayout root;
    private ValueCallback<Uri[]> pickCallback;
    private String pendingSave, pendingHealth;
    private int pendingReadDays;

    @Override
    @SuppressWarnings("deprecation") // caminho para Android 8 a 10
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        boolean night = (getResources().getConfiguration().uiMode
                & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;

        // Layout: faixa da barra de status + página + faixa da barra de navegação
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        topBar = new View(this);
        root.addView(topBar, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0));
        web = new WebView(this);
        root.addView(web, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1f));
        bottomBar = new View(this);
        root.addView(bottomBar, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0));
        setContentView(root);
        setupSystemBars();
        applyColors(night);

        // Ajusta as faixas ao tamanho real das barras do sistema e do teclado
        root.setOnApplyWindowInsetsListener((v, ins) -> {
            int top, bottom, left, right;
            if (Build.VERSION.SDK_INT >= 30) {
                Insets i = ins.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                top = i.top; bottom = i.bottom; left = i.left; right = i.right;
            } else {
                top = ins.getSystemWindowInsetTop();
                bottom = ins.getSystemWindowInsetBottom();
                left = ins.getSystemWindowInsetLeft();
                right = ins.getSystemWindowInsetRight();
            }
            topBar.getLayoutParams().height = top;
            bottomBar.getLayoutParams().height = bottom;
            v.setPadding(left, 0, right, 0);
            topBar.requestLayout();
            bottomBar.requestLayout();
            return ins;
        });

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);          // localStorage e IndexedDB: onde os dados ficam
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false); // bipe do descanso

        // Em versão de teste (debug) dá para inspecionar a página pelo chrome://inspect
        if ((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0) {
            WebView.setWebContentsDebuggingEnabled(true);
        }

        web.addJavascriptInterface(new Bridge(), "AndroidBridge");
        web.setWebViewClient(new AssetClient());
        web.setWebChromeClient(new ChromeClient());

        Intent in = getIntent();
        if (Intent.ACTION_VIEW_PERMISSION_USAGE.equals(in.getAction())) {
            // Aberto pelo Health Connect: mostra a política de privacidade
            web.loadUrl(BASE + "privacidade.html");
            return;
        }
        if (savedInstanceState != null) web.restoreState(savedInstanceState);
        if (web.getUrl() == null) {
            String hash = in.getStringExtra(EXTRA_HASH);
            web.loadUrl(BASE + "index.html" + (hash != null ? "#" + hash : ""));
        }
    }

    /** Widget ou notificação tocados com o app já aberto: só troca a aba. */
    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        String hash = intent.getStringExtra(EXTRA_HASH);
        if (hash != null && hash.matches("[a-z]+")) {
            web.evaluateJavascript("location.hash='#" + hash + "'", null);
        }
    }

    @Override protected void onResume() { super.onResume(); visible = true; }
    @Override protected void onPause() { visible = false; super.onPause(); }

    /** Desenha atrás das barras do sistema; as faixas coloridas do layout ocupam esse espaço. */
    @SuppressWarnings("deprecation")
    private void setupSystemBars() {
        Window w = getWindow();
        w.setStatusBarColor(Color.TRANSPARENT);
        w.setNavigationBarColor(Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= 29) w.setNavigationBarContrastEnforced(false);
        if (Build.VERSION.SDK_INT >= 30) {
            w.setDecorFitsSystemWindows(false);
        }
    }

    /** Cores das faixas e dos ícones do sistema, conforme o tema (claro/noturno) da página. */
    @SuppressWarnings("deprecation")
    private void applyColors(boolean dark) {
        int bg = dark ? BG_DARK : Color.WHITE;
        root.setBackgroundColor(bg);
        web.setBackgroundColor(bg);
        bottomBar.setBackgroundColor(bg);
        topBar.setBackgroundColor(dark ? PLATE_DARK : ORANGE);
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = w.getInsetsController();
            if (c != null) {
                // Ícones da barra de status sempre brancos; os da barra de navegação escuros no claro.
                c.setSystemBarsAppearance(dark ? 0 : WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                        WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS
                                | WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
            }
        } else {
            int flags = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
            if (!dark) flags |= View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            w.getDecorView().setSystemUiVisibility(flags);
        }
    }

    /** Entrega os arquivos da pasta assets quando a página pede https://appassets.androidplatform.net/... */
    private class AssetClient extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
            Uri u = req.getUrl();
            if (!HOST.equals(u.getHost())) return null;
            String path = u.getPath() == null || u.getPath().equals("/") ? "index.html" : u.getPath().substring(1);
            String mime = mimeOf(path);
            try {
                InputStream in = getAssets().open(path);
                return new WebResourceResponse(mime, mime.startsWith("text/") ? "utf-8" : null, in);
            } catch (IOException e) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", new HashMap<>(), null);
            }
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            Uri u = req.getUrl();
            if (HOST.equals(u.getHost())) return false;
            // Links externos abrem no navegador do celular, não dentro do app
            try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (ActivityNotFoundException ignored) { }
            return true;
        }
    }

    private static String mimeOf(String p) {
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js")) return "text/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".webp")) return "image/webp";
        return "application/octet-stream";
    }

    /** Faz os campos de arquivo da página abrirem o seletor do Android (backup ou foto). */
    private class ChromeClient extends WebChromeClient {
        @Override
        public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
            if (pickCallback != null) pickCallback.onReceiveValue(null);
            pickCallback = cb;
            boolean image = false;
            for (String t : params.getAcceptTypes()) if (t != null && t.startsWith("image")) image = true;
            Intent i = new Intent(Intent.ACTION_GET_CONTENT);
            i.addCategory(Intent.CATEGORY_OPENABLE);
            i.setType(image ? "image/*" : "*/*"); // backups baixados nem sempre aparecem como application/json
            try {
                startActivityForResult(i, REQ_PICK);
            } catch (ActivityNotFoundException e) {
                pickCallback = null;
                cb.onReceiveValue(null);
                return false;
            }
            return true;
        }
    }

    /** Funções que o JavaScript da página pode chamar (window.AndroidBridge.xxx). */
    private class Bridge {
        /** Exportar backup: abre a tela "Salvar como" do Android. */
        @JavascriptInterface
        public void saveFile(String filename, String data) {
            runOnUiThread(() -> {
                pendingSave = data;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                String fl = filename.toLowerCase();
                i.setType(fl.endsWith(".csv") ? "text/csv" : fl.endsWith(".pdf") ? "application/pdf" : fl.endsWith(".png") ? "image/png" : fl.endsWith(".svg") ? "image/svg+xml" : "application/json");
                i.putExtra(Intent.EXTRA_TITLE, filename);
                try {
                    startActivityForResult(i, REQ_SAVE);
                } catch (ActivityNotFoundException e) {
                    pendingSave = null;
                    saveDone(false);
                    Toast.makeText(MainActivity.this, "Não há app para salvar arquivos", Toast.LENGTH_LONG).show();
                }
            });
        }

        /** Descanso começou (ou ganhou +15 s): notificação com contagem e alarme no fim. */
        @JavascriptInterface
        public void restStart(String endMs) {
            long end;
            try { end = Long.parseLong(endMs); } catch (NumberFormatException e) { return; }
            runOnUiThread(() -> askNotifications());
            Rest.start(getApplicationContext(), end);
        }

        /** Temporizador de HIIT: aviso de troca de fase com textos próprios. */
        @JavascriptInterface
        public void timerPhase(String endMs, String title, String endTitle, String endText) {
            long end;
            try { end = Long.parseLong(endMs); } catch (NumberFormatException e) { return; }
            runOnUiThread(() -> askNotifications());
            Rest.start(getApplicationContext(), end, title, endTitle, endText, "timer");
        }

        /** Compartilhar texto (fichas, resumos) pelo menu do Android. */
        @JavascriptInterface
        public void shareText(String title, String text) {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType("text/plain");
                i.putExtra(Intent.EXTRA_SUBJECT, title);
                i.putExtra(Intent.EXTRA_TEXT, text);
                try { startActivity(Intent.createChooser(i, title)); }
                catch (ActivityNotFoundException e) { Toast.makeText(MainActivity.this, "Nenhum app para compartilhar", Toast.LENGTH_LONG).show(); }
            });
        }

        @JavascriptInterface
        public void restStop() {
            Rest.stop(getApplicationContext());
        }

        /** Resumo para o widget da tela inicial. */
        @JavascriptInterface
        public void setWidget(String json) {
            TreinosWidget.save(getApplicationContext(), json);
        }

        /** Tema escolhido em Perfil > Ajustes, para as faixas do sistema acompanharem. */
        @JavascriptInterface
        public void setTheme(boolean dark) {
            runOnUiThread(() -> applyColors(dark));
        }

        /** "Entrar com Google": abre o seletor de contas e devolve o ID token para a página. */
        @JavascriptInterface
        public void googleSignIn(String webClientId) {
            runOnUiThread(() -> GoogleLogin.start(MainActivity.this, webClientId, (ok, value) ->
                    web.evaluateJavascript("window.__googleDone&&window.__googleDone(" + ok + ","
                            + JSONObject.quote(value) + ")", null)));
        }

        @JavascriptInterface
        public boolean healthAvailable() {
            return Health.available(getApplicationContext());
        }

        /** Envia treinos ao Health Connect; pede a permissão na primeira vez. */
        @JavascriptInterface
        public void healthSync(String json) {
            runOnUiThread(() -> {
                if (!Health.available(MainActivity.this)) {
                    healthDone(false, "O Health Connect precisa do Android 14 ou mais novo");
                } else if (Health.granted(MainActivity.this)) {
                    Health.write(MainActivity.this, json, MainActivity.this::healthDone);
                } else {
                    pendingHealth = json;
                    requestPermissions(new String[]{Health.PERM}, REQ_HEALTH);
                }
            });
        }

        /** Lê do Health Connect o que o Samsung Health (e outros apps) gravaram. Pede permissão na 1ª vez. */
        @JavascriptInterface
        public void healthRead(String days) {
            int d;
            try { d = Math.max(1, Math.min(60, Integer.parseInt(days))); } catch (NumberFormatException e) { d = 14; }
            final int n = d;
            runOnUiThread(() -> {
                if (!Health.available(MainActivity.this)) {
                    readDone(false, "O Health Connect precisa do Android 14 ou mais novo");
                } else if (Health.readGranted(MainActivity.this)) {
                    Health.read(getApplicationContext(), n, MainActivity.this::readDone);
                } else {
                    pendingReadDays = n;
                    requestPermissions(Health.READ_PERMS, REQ_HEALTH_READ);
                }
            });
        }

        /**
         * Envia uma conversa para o Muse (Meta Model API) e devolve a resposta à página.
         * O endereço é fixo aqui no Android; a chave vem da página (guardada só no aparelho).
         */
        @JavascriptInterface
        public void aiRequest(String id, String key, String body) {
            aiRequest2(id, "meta", key, body);
        }

        /** Chat com a IA escolhida. Só aceita provedores desta lista fixa (nunca uma URL vinda da página). */
        @JavascriptInterface
        public void aiRequest2(String id, String prov, String key, String body) {
            final String url = "gemini".equals(prov) ? "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
                    : "groq".equals(prov) ? "https://api.groq.com/openai/v1/chat/completions"
                    : "meta".equals(prov) ? AI_URL : null;
            if (url == null) {
                runOnUiThread(() -> web.evaluateJavascript("window.__aiDone&&window.__aiDone(" + JSONObject.quote(id) + ",false,\"Provedor desconhecido\")", null));
                return;
            }
            new Thread(() -> {
                boolean ok = false;
                String out;
                try {
                    HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
                    c.setRequestMethod("POST");
                    c.setConnectTimeout(20000);
                    c.setReadTimeout(180000);
                    c.setDoOutput(true);
                    c.setRequestProperty("Authorization", "Bearer " + key);
                    c.setRequestProperty("Content-Type", "application/json");
                    try (OutputStream o = c.getOutputStream()) { o.write(body.getBytes(StandardCharsets.UTF_8)); }
                    int code = c.getResponseCode();
                    InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
                    ByteArrayOutputStream buf = new ByteArrayOutputStream();
                    if (in != null) {
                        byte[] b = new byte[8192];
                        for (int r; (r = in.read(b)) > 0; ) buf.write(b, 0, r);
                        in.close();
                    }
                    out = buf.toString("UTF-8");
                    ok = code < 400;
                    if (!ok) out = "HTTP " + code + " " + out;
                } catch (Exception e) {
                    out = e.getClass().getSimpleName() + ": " + e.getMessage();
                }
                final boolean k = ok;
                final String r = out;
                runOnUiThread(() -> web.evaluateJavascript("window.__aiDone&&window.__aiDone(" + JSONObject.quote(id)
                        + "," + k + "," + JSONObject.quote(r) + ")", null));
            }).start();
        }

        @JavascriptInterface
        public void healthDelete(String id) {
            runOnUiThread(() -> {
                if (Health.available(MainActivity.this) && Health.granted(MainActivity.this)) {
                    Health.delete(MainActivity.this, id);
                }
            });
        }
    }

    /** Android 13+: pede permissão de notificação uma única vez (na primeira vez que o descanso começa). */
    private void askNotifications() {
        if (Build.VERSION.SDK_INT < 33) return;
        if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") == PackageManager.PERMISSION_GRANTED) return;
        SharedPreferences p = getSharedPreferences("app", MODE_PRIVATE);
        if (p.getBoolean("askedNotif", false)) return;
        p.edit().putBoolean("askedNotif", true).apply();
        requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REQ_NOTIF);
    }

    private void saveDone(boolean ok) {
        web.evaluateJavascript("window.__saveDone&&window.__saveDone(" + ok + ")", null);
    }

    private void readDone(boolean ok, String data) {
        runOnUiThread(() -> web.evaluateJavascript("window.__hcRead&&window.__hcRead(" + ok + "," + JSONObject.quote(data) + ")", null));
    }

    private void healthDone(boolean ok, String msg) {
        web.evaluateJavascript("window.__hcDone&&window.__hcDone(" + ok + "," + JSONObject.quote(msg) + ")", null);
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(requestCode, permissions, results);
        if (requestCode == REQ_HEALTH) {
            String json = pendingHealth;
            pendingHealth = null;
            if (json != null && Health.granted(this)) Health.write(this, json, this::healthDone);
            else healthDone(false, "Sem permissão do Health Connect");
        } else if (requestCode == REQ_HEALTH_READ) {
            // Lê o que tiver permissão; o que foi negado volta como erro só naquela parte
            Health.read(getApplicationContext(), pendingReadDays > 0 ? pendingReadDays : 14, this::readDone);
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQ_PICK) {
            if (pickCallback != null) {
                pickCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
                pickCallback = null;
            }
        } else if (requestCode == REQ_SAVE) {
            String text = pendingSave;
            pendingSave = null;
            if (resultCode != RESULT_OK || data == null || data.getData() == null || text == null) {
                saveDone(false);
                return;
            }
            try (OutputStream out = getContentResolver().openOutputStream(data.getData())) {
                if (out == null) throw new IOException("sem saída");
                if (text.startsWith("base64:")) out.write(android.util.Base64.decode(text.substring(7), android.util.Base64.DEFAULT));
                else out.write(text.getBytes(StandardCharsets.UTF_8));
                saveDone(true);
            } catch (IOException e) {
                saveDone(false);
                Toast.makeText(this, "Não consegui salvar o backup", Toast.LENGTH_LONG).show();
            }
        }
    }

    /** Botão voltar do celular volta entre as telas do app antes de fechar. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }
}

package com.otavio.treinos;

import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.widget.RemoteViews;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;
import java.util.Locale;

/**
 * Widget da tela inicial: treinos da semana, próxima ficha e último recorde.
 *
 * A página manda um resumo (AndroidBridge.setWidget) sempre que os dados mudam.
 * Aqui só contamos os treinos da semana atual, para o número virar sozinho na segunda.
 */
public class TreinosWidget extends AppWidgetProvider {

    static final String PREFS = "widget";

    @Override
    public void onUpdate(Context c, AppWidgetManager m, int[] ids) {
        for (int id : ids) m.updateAppWidget(id, views(c));
    }

    /** Guarda o resumo vindo da página e redesenha todos os widgets. */
    static void save(Context c, String json) {
        c.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString("data", json).apply();
        updateAll(c);
    }

    static void updateAll(Context c) {
        AppWidgetManager m = AppWidgetManager.getInstance(c);
        int[] ids = m.getAppWidgetIds(new ComponentName(c, TreinosWidget.class));
        if (ids.length > 0) m.updateAppWidget(ids, views(c));
    }

    private static RemoteViews views(Context c) {
        RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_treinos);
        SharedPreferences sp = c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        String count = "–", label = "Abra o app para começar", next = "", pr = "";
        try {
            JSONObject o = new JSONObject(sp.getString("data", "{}"));
            JSONArray dates = o.optJSONArray("dates");
            String monday = monday(), today = today();
            int n = 0;
            if (dates != null) for (int i = 0; i < dates.length(); i++) {
                String d = dates.optString(i);
                if (d.compareTo(monday) >= 0 && d.compareTo(today) <= 0) n++;
            }
            int goal = o.optInt("goal", 0);
            if (o.has("dates")) {
                count = String.valueOf(n);
                label = (goal > 0 ? "de " + goal + " " : "") + (n == 1 && goal == 0 ? "treino" : "treinos") + " nesta semana";
            }
            String np = o.optString("next", "");
            if (!np.isEmpty()) next = "Próxima: " + np;
            String p = o.optString("pr", "");
            if (!p.isEmpty()) pr = "Recorde: " + p;
        } catch (Exception ignored) { }

        v.setTextViewText(R.id.w_count, count);
        v.setTextViewText(R.id.w_label, label);
        v.setTextViewText(R.id.w_next, next);
        v.setTextViewText(R.id.w_pr, pr);
        v.setOnClickPendingIntent(R.id.w_root, Rest.openApp(c, "painel", 20));
        v.setOnClickPendingIntent(R.id.w_go, Rest.openApp(c, "treinar", 21));
        return v;
    }

    private static String fmt(Calendar k) {
        return String.format(Locale.US, "%04d-%02d-%02d",
                k.get(Calendar.YEAR), k.get(Calendar.MONTH) + 1, k.get(Calendar.DAY_OF_MONTH));
    }

    private static String today() {
        return fmt(Calendar.getInstance());
    }

    /** Segunda-feira da semana atual (o app conta a semana de segunda a domingo). */
    private static String monday() {
        Calendar k = Calendar.getInstance();
        int back = (k.get(Calendar.DAY_OF_WEEK) + 5) % 7; // seg=0 ... dom=6
        k.add(Calendar.DAY_OF_MONTH, -back);
        return fmt(k);
    }
}

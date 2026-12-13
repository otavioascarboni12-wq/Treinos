package com.otavio.treinos;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.VibrationEffect;
import android.os.Vibrator;

/**
 * Notificação do descanso entre séries.
 *
 * Quando o descanso começa, mostra uma notificação com contagem regressiva
 * (aparece também na tela de bloqueio) e agenda um alarme para o fim.
 * No fim, o RestReceiver chama fire(): se o app estiver aberto, só vibra
 * (a página já toca o bipe); se não, mostra "Descanso acabou" com vibração.
 */
public final class Rest {
    private Rest() { }

    static final String CH_RUN = "descanso";
    static final String CH_END = "descanso_fim";
    private static final int ID_RUN = 10;
    private static final int ID_END = 11;
    private static final long[] PATTERN = {0, 300, 150, 300};

    static void channels(Context c) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        NotificationChannel run = new NotificationChannel(CH_RUN, "Descanso em andamento",
                NotificationManager.IMPORTANCE_LOW);
        run.setDescription("Contagem regressiva entre as séries");
        run.setShowBadge(false);
        NotificationChannel end = new NotificationChannel(CH_END, "Fim do descanso",
                NotificationManager.IMPORTANCE_HIGH);
        end.setDescription("Aviso de que o descanso acabou");
        end.enableVibration(true);
        end.setVibrationPattern(PATTERN);
        nm.createNotificationChannel(run);
        nm.createNotificationChannel(end);
    }

    static PendingIntent openApp(Context c, String hash, int code) {
        Intent i = new Intent(c, MainActivity.class);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        if (hash != null) i.putExtra(MainActivity.EXTRA_HASH, hash);
        return PendingIntent.getActivity(c, code, i,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static PendingIntent alarmIntent(Context c) {
        return PendingIntent.getBroadcast(c, 1, new Intent(c, RestReceiver.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    /** Começa (ou recomeça, no +15 s) o descanso que termina em endMs. */
    static void start(Context c, long endMs) {
        start(c, endMs, "Descanso", "Descanso acabou", "Bora para a próxima série!", "treinar");
    }

    static void start(Context c, long endMs, String title, String endTitle, String endText, String hash) {
        c.getSharedPreferences("rest", Context.MODE_PRIVATE).edit().putString("t", endTitle).putString("x", endText).putString("h", hash).apply();
        channels(c);
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.cancel(ID_END);
        long left = Math.max(1000, endMs - System.currentTimeMillis());
        Notification n = new Notification.Builder(c, CH_RUN)
                .setSmallIcon(R.drawable.ic_stat_treinos)
                .setContentTitle(title)
                .setContentText("Toque para voltar ao app")
                .setUsesChronometer(true)
                .setChronometerCountDown(true)
                .setWhen(endMs)
                .setShowWhen(true)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setCategory(Notification.CATEGORY_STOPWATCH)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setContentIntent(openApp(c, hash, 2))
                .setTimeoutAfter(left + 1000)
                .build();
        nm.notify(ID_RUN, n);

        AlarmManager am = c.getSystemService(AlarmManager.class);
        PendingIntent pi = alarmIntent(c);
        try {
            if (Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms()) {
                am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endMs, pi);
            } else {
                // Sem permissão de alarme exato: o aviso pode atrasar alguns segundos
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endMs, pi);
            }
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, endMs, pi);
        }
    }

    /** Pular ou finalizar: cancela alarme e notificações. */
    static void stop(Context c) {
        c.getSystemService(AlarmManager.class).cancel(alarmIntent(c));
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.cancel(ID_RUN);
        nm.cancel(ID_END);
    }

    /** Chamado pelo alarme quando o tempo acaba. */
    static void fire(Context c) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        nm.cancel(ID_RUN);
        if (MainActivity.visible) {
            vibrate(c);
            return;
        }
        channels(c);
        android.content.SharedPreferences sp = c.getSharedPreferences("rest", Context.MODE_PRIVATE);
        Notification n = new Notification.Builder(c, CH_END)
                .setSmallIcon(R.drawable.ic_stat_treinos)
                .setContentTitle(sp.getString("t", "Descanso acabou"))
                .setContentText(sp.getString("x", "Bora para a próxima série!"))
                .setCategory(Notification.CATEGORY_ALARM)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setAutoCancel(true)
                .setContentIntent(openApp(c, sp.getString("h", "treinar"), 3))
                .setTimeoutAfter(2 * 60 * 1000)
                .build();
        nm.notify(ID_END, n);
    }

    static void vibrate(Context c) {
        Vibrator v = c.getSystemService(Vibrator.class);
        if (v != null && v.hasVibrator()) v.vibrate(VibrationEffect.createWaveform(PATTERN, -1));
    }
}

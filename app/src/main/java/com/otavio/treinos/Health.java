package com.otavio.treinos;

import android.annotation.TargetApi;
import android.content.Context;
import android.content.pm.PackageManager;
import android.health.connect.HealthConnectException;
import android.health.connect.HealthConnectManager;
import android.health.connect.HealthPermissions;
import android.health.connect.InsertRecordsResponse;
import android.health.connect.RecordIdFilter;
import android.health.connect.datatypes.ExerciseSessionRecord;
import android.health.connect.datatypes.ExerciseSessionType;
import android.health.connect.datatypes.Metadata;
import android.health.connect.datatypes.Record;
import android.os.Build;
import android.os.OutcomeReceiver;

import org.json.JSONArray;
import org.json.JSONObject;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Envio dos treinos para o Health Connect, que já vem dentro do Android 14 ou mais novo.
 *
 * Cada treino vira uma "sessão de exercício" com o id do treino como identificador,
 * então mandar de novo o mesmo treino atualiza em vez de duplicar.
 * Os métodos daqui só devem ser chamados quando available() for true.
 */
@TargetApi(34) // só é usado no Android 14+ (checado em available())
final class Health {
    private Health() { }

    static final String PERM = "android.permission.health.WRITE_EXERCISE";

    interface Done { void done(boolean ok, String msg); }

    static boolean available(Context c) {
        return Build.VERSION.SDK_INT >= 34 && c.getSystemService(HealthConnectManager.class) != null;
    }

    static boolean granted(Context c) {
        return c.checkSelfPermission(HealthPermissions.WRITE_EXERCISE) == PackageManager.PERMISSION_GRANTED;
    }

    private static int typeOf(JSONObject o) {
        switch (o.optString("type")) {
            case "musc": return ExerciseSessionType.EXERCISE_SESSION_TYPE_STRENGTH_TRAINING;
            case "hiit": return ExerciseSessionType.EXERCISE_SESSION_TYPE_HIGH_INTENSITY_INTERVAL_TRAINING;
            default: break;
        }
        switch (o.optString("mod")) {
            case "Corrida": return ExerciseSessionType.EXERCISE_SESSION_TYPE_RUNNING;
            case "Bicicleta": return ExerciseSessionType.EXERCISE_SESSION_TYPE_BIKING;
            case "Natação": return ExerciseSessionType.EXERCISE_SESSION_TYPE_SWIMMING_POOL;
            case "Remo": return ExerciseSessionType.EXERCISE_SESSION_TYPE_ROWING_MACHINE;
            case "Caminhada": return ExerciseSessionType.EXERCISE_SESSION_TYPE_WALKING;
            case "Elíptico": return ExerciseSessionType.EXERCISE_SESSION_TYPE_ELLIPTICAL;
            default: return ExerciseSessionType.EXERCISE_SESSION_TYPE_OTHER_WORKOUT;
        }
    }

    static void write(Context c, String json, Done cb) {
        List<Record> list = new ArrayList<>();
        long version = System.currentTimeMillis();
        try {
            JSONArray arr = new JSONArray(json);
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.getJSONObject(i);
                long start = o.getLong("start"), end = o.getLong("end");
                if (end <= start) continue;
                Metadata md = new Metadata.Builder()
                        .setClientRecordId(o.getString("id"))
                        .setClientRecordVersion(version)
                        .build();
                ExerciseSessionRecord.Builder b = new ExerciseSessionRecord.Builder(md,
                        Instant.ofEpochMilli(start), Instant.ofEpochMilli(end), typeOf(o));
                String title = o.optString("title", "");
                if (!title.isEmpty()) b.setTitle(title);
                String notes = o.optString("notes", "");
                if (!notes.isEmpty()) b.setNotes(notes);
                list.add(b.build());
            }
        } catch (Exception e) {
            cb.done(false, "Dados do treino inválidos");
            return;
        }
        if (list.isEmpty()) { cb.done(true, "Nada para enviar"); return; }
        final int n = list.size();
        c.getSystemService(HealthConnectManager.class).insertRecords(list, c.getMainExecutor(),
                new OutcomeReceiver<InsertRecordsResponse, HealthConnectException>() {
                    @Override public void onResult(InsertRecordsResponse r) {
                        cb.done(true, n == 1 ? "Treino enviado ao Health Connect" : n + " treinos enviados ao Health Connect");
                    }
                    @Override public void onError(HealthConnectException e) {
                        cb.done(false, "Health Connect recusou: " + e.getMessage());
                    }
                });
    }

    static void delete(Context c, String id) {
        c.getSystemService(HealthConnectManager.class).deleteRecords(
                Collections.singletonList(RecordIdFilter.fromClientRecordId(ExerciseSessionRecord.class, id)),
                c.getMainExecutor(),
                new OutcomeReceiver<Void, HealthConnectException>() {
                    @Override public void onResult(Void r) { }
                    @Override public void onError(HealthConnectException e) { }
                });
    }
}

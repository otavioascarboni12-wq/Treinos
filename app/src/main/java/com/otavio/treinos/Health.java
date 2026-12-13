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
import android.health.connect.AggregateRecordsGroupedByPeriodResponse;
import android.health.connect.AggregateRecordsRequest;
import android.health.connect.LocalTimeRangeFilter;
import android.health.connect.ReadRecordsRequestUsingFilters;
import android.health.connect.ReadRecordsResponse;
import android.health.connect.TimeInstantRangeFilter;
import android.health.connect.datatypes.HeartRateRecord;
import android.health.connect.datatypes.SleepSessionRecord;
import android.health.connect.datatypes.StepsRecord;
import android.health.connect.datatypes.WeightRecord;
import android.os.Build;
import android.os.OutcomeReceiver;

import org.json.JSONArray;
import org.json.JSONObject;

import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.Period;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;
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
    /** Leitura dos dados que o Samsung Health (e outros apps) gravam no Health Connect */
    static final String[] READ_PERMS = {
            HealthPermissions.READ_STEPS, HealthPermissions.READ_SLEEP, HealthPermissions.READ_WEIGHT,
            HealthPermissions.READ_HEART_RATE, HealthPermissions.READ_EXERCISE};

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

    static boolean readGranted(Context c) {
        for (String p : READ_PERMS) if (c.checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) return false;
        return true;
    }

    /** Espera uma chamada assíncrona do Health Connect (roda numa thread de fundo). */
    private static <T> T await(Consumer<OutcomeReceiver<T, HealthConnectException>> call) throws Exception {
        CompletableFuture<T> f = new CompletableFuture<>();
        call.accept(new OutcomeReceiver<T, HealthConnectException>() {
            @Override public void onResult(T r) { f.complete(r); }
            @Override public void onError(HealthConnectException e) { f.completeExceptionally(e); }
        });
        return f.get(30, TimeUnit.SECONDS);
    }

    /**
     * Lê os últimos "days" dias: passos e frequência cardíaca por dia, noites de sono,
     * pesagens e exercícios gravados por outros apps (Samsung Health, relógio...).
     * Cada parte é lida separada: se uma permissão foi negada, as outras continuam.
     */
    static void read(Context c, int days, Done cb) {
        new Thread(() -> {
            HealthConnectManager m = c.getSystemService(HealthConnectManager.class);
            JSONObject out = new JSONObject();
            LocalDateTime from = LocalDate.now().minusDays(days - 1).atStartOfDay(), to = LocalDateTime.now();
            Instant i0 = Instant.now().minus(Duration.ofDays(days)), i1 = Instant.now();
            LocalTimeRangeFilter local = new LocalTimeRangeFilter.Builder().setStartTime(from).setEndTime(to).build();
            TimeInstantRangeFilter inst = new TimeInstantRangeFilter.Builder().setStartTime(i0).setEndTime(i1).build();
            try {
                try {
                    AggregateRecordsRequest<Long> rq = new AggregateRecordsRequest.Builder<Long>(local)
                            .addAggregationType(StepsRecord.STEPS_COUNT_TOTAL).build();
                    java.util.List<AggregateRecordsGroupedByPeriodResponse<Long>> g =
                            await(r -> m.aggregateGroupByPeriod(rq, Period.ofDays(1), Runnable::run, r));
                    JSONArray a = new JSONArray();
                    for (AggregateRecordsGroupedByPeriodResponse<Long> d : g) {
                        Long v = d.get(StepsRecord.STEPS_COUNT_TOTAL);
                        if (v != null) a.put(new JSONObject().put("dia", d.getStartTime().toLocalDate().toString()).put("passos", v));
                    }
                    out.put("passos", a);
                } catch (Exception e) { out.put("passos_erro", e.getClass().getSimpleName()); }
                try {
                    AggregateRecordsRequest<Long> rq = new AggregateRecordsRequest.Builder<Long>(local)
                            .addAggregationType(HeartRateRecord.BPM_MIN).addAggregationType(HeartRateRecord.BPM_AVG)
                            .addAggregationType(HeartRateRecord.BPM_MAX).build();
                    java.util.List<AggregateRecordsGroupedByPeriodResponse<Long>> g =
                            await(r -> m.aggregateGroupByPeriod(rq, Period.ofDays(1), Runnable::run, r));
                    JSONArray a = new JSONArray();
                    for (AggregateRecordsGroupedByPeriodResponse<Long> d : g) {
                        Long avg = d.get(HeartRateRecord.BPM_AVG);
                        if (avg != null) a.put(new JSONObject().put("dia", d.getStartTime().toLocalDate().toString())
                                .put("min", d.get(HeartRateRecord.BPM_MIN)).put("media", avg).put("max", d.get(HeartRateRecord.BPM_MAX)));
                    }
                    out.put("fc", a);
                } catch (Exception e) { out.put("fc_erro", e.getClass().getSimpleName()); }
                try {
                    ReadRecordsRequestUsingFilters<SleepSessionRecord> rq = new ReadRecordsRequestUsingFilters.Builder<>(SleepSessionRecord.class)
                            .setTimeRangeFilter(inst).build();
                    ReadRecordsResponse<SleepSessionRecord> res = await(r -> m.readRecords(rq, Runnable::run, r));
                    JSONArray a = new JSONArray();
                    for (SleepSessionRecord x : res.getRecords())
                        a.put(new JSONObject().put("inicio", x.getStartTime().toString()).put("fim", x.getEndTime().toString())
                                .put("horas", Math.round(Duration.between(x.getStartTime(), x.getEndTime()).toMinutes() / 6.0) / 10.0));
                    out.put("sono", a);
                } catch (Exception e) { out.put("sono_erro", e.getClass().getSimpleName()); }
                try {
                    TimeInstantRangeFilter longer = new TimeInstantRangeFilter.Builder()
                            .setStartTime(Instant.now().minus(Duration.ofDays(90))).setEndTime(i1).build();
                    ReadRecordsRequestUsingFilters<WeightRecord> rq = new ReadRecordsRequestUsingFilters.Builder<>(WeightRecord.class)
                            .setTimeRangeFilter(longer).build();
                    ReadRecordsResponse<WeightRecord> res = await(r -> m.readRecords(rq, Runnable::run, r));
                    JSONArray a = new JSONArray();
                    for (WeightRecord x : res.getRecords())
                        a.put(new JSONObject().put("quando", x.getTime().toString()).put("kg", Math.round(x.getWeight().getInGrams() / 100.0) / 10.0));
                    out.put("peso", a);
                } catch (Exception e) { out.put("peso_erro", e.getClass().getSimpleName()); }
                try {
                    ReadRecordsRequestUsingFilters<ExerciseSessionRecord> rq = new ReadRecordsRequestUsingFilters.Builder<>(ExerciseSessionRecord.class)
                            .setTimeRangeFilter(inst).build();
                    ReadRecordsResponse<ExerciseSessionRecord> res = await(r -> m.readRecords(rq, Runnable::run, r));
                    JSONArray a = new JSONArray();
                    for (ExerciseSessionRecord x : res.getRecords()) {
                        String app = x.getMetadata().getDataOrigin().getPackageName();
                        if (c.getPackageName().equals(app)) continue; // os do próprio Treinos o app já conhece
                        a.put(new JSONObject().put("inicio", x.getStartTime().toString())
                                .put("min", Duration.between(x.getStartTime(), x.getEndTime()).toMinutes())
                                .put("tipo", x.getExerciseType()).put("titulo", x.getTitle() == null ? "" : x.getTitle().toString())
                                .put("app", app));
                    }
                    out.put("exercicios", a);
                } catch (Exception e) { out.put("exercicios_erro", e.getClass().getSimpleName()); }
                out.put("lido_em", Instant.now().toString()).put("dias", days);
                cb.done(true, out.toString());
            } catch (Exception e) {
                cb.done(false, "Não consegui ler o Health Connect: " + e.getMessage());
            }
        }).start();
    }
}

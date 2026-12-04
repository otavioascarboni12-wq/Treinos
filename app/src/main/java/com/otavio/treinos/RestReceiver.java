package com.otavio.treinos;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Recebe o alarme do fim do descanso (agendado em Rest.start). */
public class RestReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        Rest.fire(context);
    }
}

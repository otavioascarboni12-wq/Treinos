package com.otavio.treinos;

import android.app.Activity;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;

import androidx.credentials.Credential;
import androidx.credentials.CredentialManager;
import androidx.credentials.CredentialManagerCallback;
import androidx.credentials.CustomCredential;
import androidx.credentials.GetCredentialRequest;
import androidx.credentials.GetCredentialResponse;
import androidx.credentials.exceptions.GetCredentialCancellationException;
import androidx.credentials.exceptions.GetCredentialException;
import androidx.credentials.exceptions.NoCredentialException;

import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption;
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential;

/**
 * "Entrar com Google" pelo seletor de contas do próprio Android.
 *
 * O Google não deixa fazer login dentro de um WebView, então o app pede ao Android
 * uma "prova de identidade" (ID token) da conta escolhida e entrega para a página,
 * que faz o login no Firebase com ela.
 */
final class GoogleLogin {
    private GoogleLogin() { }

    interface Done { void done(boolean ok, String tokenOrError); }

    static void start(Activity a, String webClientId, Done cb) {
        GetSignInWithGoogleOption option = new GetSignInWithGoogleOption.Builder(webClientId).build();
        GetCredentialRequest request = new GetCredentialRequest.Builder().addCredentialOption(option).build();
        Handler main = new Handler(Looper.getMainLooper());
        CredentialManager.create(a).getCredentialAsync(a, request, new CancellationSignal(), main::post,
                new CredentialManagerCallback<GetCredentialResponse, GetCredentialException>() {
                    @Override
                    public void onResult(GetCredentialResponse response) {
                        Credential c = response.getCredential();
                        if (c instanceof CustomCredential
                                && GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL.equals(c.getType())) {
                            try {
                                cb.done(true, GoogleIdTokenCredential.createFrom(c.getData()).getIdToken());
                            } catch (Exception e) {
                                cb.done(false, "Resposta inválida do Google");
                            }
                        } else {
                            cb.done(false, "Tipo de login inesperado");
                        }
                    }

                    @Override
                    public void onError(GetCredentialException e) {
                        if (e instanceof GetCredentialCancellationException) cb.done(false, "cancel");
                        else if (e instanceof NoCredentialException) cb.done(false, "Nenhuma conta Google disponível neste celular");
                        else cb.done(false, e.getType() + ": " + e.getMessage());
                    }
                });
    }
}

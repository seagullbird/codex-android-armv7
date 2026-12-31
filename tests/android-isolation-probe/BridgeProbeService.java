package com.seagullbird.armv7isoprobe;

import android.app.Service;
import android.content.Intent;
import android.os.Binder;
import android.os.IBinder;
import android.os.Parcel;

/** Diagnostic Binder endpoint: no command execution and no user data. */
public final class BridgeProbeService extends Service {
    private final Binder endpoint = new Binder() {
        @Override protected boolean onTransact(int code, Parcel data, Parcel reply, int flags) {
            if (code != 1) return false;
            if (Binder.getCallingUid() != 2000) throw new SecurityException("shell caller required");
            data.enforceInterface("com.seagullbird.armv7isoprobe.bridge");
            reply.writeNoException();
            reply.writeString("shell-binder-probe-ok");
            return true;
        }
    };
    @Override public IBinder onBind(Intent intent) { return endpoint; }
}

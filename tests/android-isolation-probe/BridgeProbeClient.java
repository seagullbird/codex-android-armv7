package com.seagullbird.armv7isoprobe;

import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Parcel;
import java.lang.reflect.Method;

/** Standalone app_process client; communicates only a fixed diagnostic marker. */
public final class BridgeProbeClient {
    private static Context context;
    private static final ServiceConnection connection = new ServiceConnection() {
        @Override public void onServiceConnected(ComponentName name, IBinder endpoint) {
            Parcel request = Parcel.obtain(), response = Parcel.obtain();
            try {
                request.writeInterfaceToken("com.seagullbird.armv7isoprobe.bridge");
                if (!endpoint.transact(1, request, response, 0)) throw new IllegalStateException();
                response.readException();
                if (!"shell-binder-probe-ok".equals(response.readString())) throw new IllegalStateException();
                System.out.println("BINDER_PASS");
                context.unbindService(this);
                System.exit(0);
            } catch (Exception error) {
                System.out.println("BINDER_CALL_FAILED " + error.getClass().getSimpleName());
                System.exit(1);
            } finally { request.recycle(); response.recycle(); }
        }
        @Override public void onServiceDisconnected(ComponentName name) {
            System.out.println("BINDER_DISCONNECTED");
            System.exit(1);
        }
    };
    public static void main(String[] args) {
        if (android.os.Process.myUid() != 2000) { System.out.println("NOT_SHELL"); System.exit(1); }
        String stage = "looper";
        try {
            if (Looper.myLooper() == null) Looper.prepareMainLooper();
            stage = "thread_class";
            Class<?> threadClass = Class.forName("android.app.ActivityThread");
            stage = "system_main";
            Method systemMain = threadClass.getDeclaredMethod("systemMain");
            systemMain.setAccessible(true);
            Object thread = systemMain.invoke(null);
            stage = "system_context";
            Method getSystemContext = threadClass.getDeclaredMethod("getSystemContext");
            getSystemContext.setAccessible(true);
            context = (Context)getSystemContext.invoke(thread);
            stage = "bind";
            Intent intent = new Intent().setClassName("com.seagullbird.armv7isoprobe", "com.seagullbird.armv7isoprobe.BridgeProbeService");
            if (!context.bindService(intent, connection, Context.BIND_AUTO_CREATE)) {
                System.out.println("BINDER_BIND_FAILED"); System.exit(1);
            }
            stage = "loop";
            new Handler(Looper.myLooper()).postDelayed(() -> { System.out.println("BINDER_TIMEOUT"); System.exit(1); }, 10000);
            Looper.loop();
        } catch (Throwable error) {
            System.out.println("BINDER_SETUP_FAILED " + stage + " " + error.getClass().getSimpleName());
            System.exit(1);
        }
    }
}

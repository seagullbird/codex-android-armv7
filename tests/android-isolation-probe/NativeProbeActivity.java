package com.seagullbird.armv7isoprobe;

import android.app.Activity;
import android.app.Service;
import android.content.ComponentName;
import android.content.Intent;
import android.content.ServiceConnection;
import android.os.Bundle;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.Message;
import android.os.Messenger;
import android.os.ParcelFileDescriptor;
import android.util.Log;
import org.json.JSONObject;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;

public final class NativeProbeActivity extends Activity {
    private static native boolean runNative(int fd, String path);
    private boolean done, bound;
    private String nonce;
    private File secret, output;
    private final Handler handler = new Handler(Looper.getMainLooper(), message -> {
        if (done) return true;
        try {
            Bundle data = message.getData();
            byte[] bytes = new byte[64];
            int length;
            try (FileInputStream in = new FileInputStream(output)) { length = in.read(bytes); }
            String contents = length > 0 ? new String(bytes, 0, length, StandardCharsets.UTF_8) : "";
            JSONObject report = new JSONObject();
            report.put("isolated_uid", data.getBoolean("isolated_uid"));
            report.put("private_file_denied", data.getBoolean("private_file_denied"));
            report.put("native_fd_exec", data.getBoolean("native_fd_exec") && contents.equals("native-fd-probe"));
            finishProbe(report.toString());
        } catch (Exception e) { finishProbe("{\"error\":\"result_read_failed\"}"); }
        return true;
    });
    private final Messenger reply = new Messenger(handler);
    private final ServiceConnection connection = new ServiceConnection() {
        @Override public void onServiceConnected(ComponentName name, IBinder binder) {
            try {
                Bundle data = new Bundle();
                data.putInt("parent_uid", android.os.Process.myUid());
                data.putString("private_path", secret.getAbsolutePath());
                ParcelFileDescriptor fd = ParcelFileDescriptor.open(output,
                    ParcelFileDescriptor.MODE_WRITE_ONLY | ParcelFileDescriptor.MODE_TRUNCATE);
                data.putParcelable("fd", fd);
                Message message = Message.obtain(null, 1);
                message.setData(data);
                message.replyTo = reply;
                new Messenger(binder).send(message);
                fd.close();
            } catch (Exception e) { finishProbe("{\"error\":\"request_failed\"}"); }
        }
        @Override public void onServiceDisconnected(ComponentName name) {
            finishProbe("{\"error\":\"service_disconnected\"}");
        }
    };
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        nonce = getIntent().getStringExtra("nonce");
        if (nonce == null || !nonce.matches("[0-9a-f]{32}")) { finish(); return; }
        try {
            secret = new File(getFilesDir(), "private-native-probe");
            output = new File(getFilesDir(), "native-fd-output");
            try (FileOutputStream f = openFileOutput(secret.getName(), MODE_PRIVATE)) { f.write(1); }
            try (FileOutputStream f = openFileOutput(output.getName(), MODE_PRIVATE)) { f.write(0); }
            bound = bindService(new Intent(this, IsolatedNative.class), connection, BIND_AUTO_CREATE);
            if (!bound) finishProbe("{\"error\":\"bind_failed\"}");
            handler.postDelayed(() -> finishProbe("{\"error\":\"timeout\"}"), 15000);
        } catch (Exception e) { finishProbe("{\"error\":\"setup_failed\"}"); }
    }
    private void finishProbe(String report) {
        if (done) return;
        done = true;
        Log.i("Armv7IsoProbe", "RESULT " + nonce + " " + report);
        if (bound) { unbindService(connection); bound = false; }
        if (secret != null) secret.delete();
        if (output != null) output.delete();
        finish();
    }
    public static final class IsolatedNative extends Service {
        private final Messenger incoming = new Messenger(new Handler(Looper.getMainLooper(), msg -> {
            Bundle result = new Bundle();
            try {
                Bundle data = msg.getData();
                data.setClassLoader(ParcelFileDescriptor.class.getClassLoader());
                result.putBoolean("isolated_uid", android.os.Process.myUid() != data.getInt("parent_uid"));
                boolean denied = false;
                try (FileInputStream ignored = new FileInputStream(data.getString("private_path"))) {
                    ignored.read();
                } catch (Exception e) { denied = true; }
                result.putBoolean("private_file_denied", denied);
                ParcelFileDescriptor fd = data.getParcelable("fd");
                boolean success = false;
                try {
                    System.loadLibrary("armv7_jni");
                    String path = getApplicationInfo().nativeLibraryDir + "/libarmv7_child.so";
                    success = runNative(fd.getFd(), path);
                } catch (Throwable ignored) { success = false; }
                finally { if (fd != null) fd.close(); }
                result.putBoolean("native_fd_exec", success);
            } catch (Exception ignored) { }
            try {
                Message response = Message.obtain(null, 2);
                response.setData(result);
                msg.replyTo.send(response);
            } catch (Exception ignored) { }
            return true;
        }));
        @Override public IBinder onBind(Intent intent) { return incoming.getBinder(); }
    }
}

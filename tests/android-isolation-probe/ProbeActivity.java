package com.seagullbird.armv7isoprobe;

import android.app.Activity;
import android.app.Service;
import android.content.ComponentName;
import android.content.Intent;
import android.content.ServiceConnection;
import android.net.Uri;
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
import java.util.concurrent.TimeUnit;

/** Temporary capability probe. Never receives account data or user workspace contents. */
public final class ProbeActivity extends Activity {
    private static final String TAG = "Armv7IsoProbe";
    private static final byte[] MARKER = "isolated-fd-probe".getBytes(StandardCharsets.UTF_8);
    private boolean done;
    private boolean bound;
    private String nonce;
    private File privateFile;
    private File sharedFdFile;
    private final Handler handler = new Handler(Looper.getMainLooper(), msg -> {
        if (done) return true;
        try {
            Bundle result = msg.getData();
            byte[] bytes = new byte[MARKER.length];
            int read;
            try (FileInputStream in = new FileInputStream(sharedFdFile)) { read = in.read(bytes); }
            JSONObject report = new JSONObject();
            report.put("isolated_uid", result.getBoolean("isolated_uid"));
            report.put("private_file_denied", result.getBoolean("private_file_denied"));
            report.put("fd_write", read == MARKER.length && java.util.Arrays.equals(bytes, MARKER));
            report.put("spawn_id", result.getBoolean("spawn_id"));
            report.put("provider_denied", result.getBoolean("provider_denied"));
            finishProbe(report.toString());
        } catch (Exception e) { finishProbe("{\"error\":\"result_read_failed\"}"); }
        return true;
    });
    private final Messenger reply = new Messenger(handler);
    private final ServiceConnection connection = new ServiceConnection() {
        @Override public void onServiceConnected(ComponentName name, IBinder binder) {
            try {
                Message request = Message.obtain(null, 1);
                Bundle data = new Bundle();
                data.putInt("parent_uid", android.os.Process.myUid());
                data.putString("private_path", privateFile.getAbsolutePath());
                ParcelFileDescriptor fd = ParcelFileDescriptor.open(sharedFdFile,
                    ParcelFileDescriptor.MODE_WRITE_ONLY | ParcelFileDescriptor.MODE_TRUNCATE);
                data.putParcelable("fd", fd);
                request.setData(data);
                request.replyTo = reply;
                new Messenger(binder).send(request);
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
            privateFile = new File(getFilesDir(), "private-probe");
            sharedFdFile = new File(getFilesDir(), "fd-probe");
            try (FileOutputStream out = openFileOutput(privateFile.getName(), MODE_PRIVATE)) {
                out.write("private-probe".getBytes(StandardCharsets.UTF_8));
            }
            try (FileOutputStream out = openFileOutput(sharedFdFile.getName(), MODE_PRIVATE)) { out.write(0); }
            bound = bindService(new Intent(this, IsolatedProbe.class), connection, BIND_AUTO_CREATE);
            if (!bound) finishProbe("{\"error\":\"bind_failed\"}");
            handler.postDelayed(() -> finishProbe("{\"error\":\"timeout\"}"), 15000);
        } catch (Exception e) { finishProbe("{\"error\":\"setup_failed\"}"); }
    }
    private void finishProbe(String result) {
        if (done) return;
        done = true;
        Log.i(TAG, "RESULT " + nonce + " " + result);
        if (bound) { unbindService(connection); bound = false; }
        if (privateFile != null) privateFile.delete();
        if (sharedFdFile != null) sharedFdFile.delete();
        finish();
    }
    public static final class IsolatedProbe extends Service {
        private final Messenger incoming = new Messenger(new Handler(Looper.getMainLooper(), msg -> {
            Bundle result = new Bundle();
            try {
                Bundle data = msg.getData();
                data.setClassLoader(ParcelFileDescriptor.class.getClassLoader());
                int uid = android.os.Process.myUid();
                result.putBoolean("isolated_uid", uid != data.getInt("parent_uid"));
                boolean denied = false;
                try (FileInputStream ignored = new FileInputStream(data.getString("private_path"))) {
                    ignored.read();
                } catch (Exception e) { denied = true; }
                result.putBoolean("private_file_denied", denied);
                boolean providerDenied = false;
                try {
                    getContentResolver().call(Uri.parse("content://com.seagullbird.armv7isoprobe.probe"), "ping", null, null);
                } catch (SecurityException e) { providerDenied = true; }
                result.putBoolean("provider_denied", providerDenied);
                ParcelFileDescriptor fd = data.getParcelable("fd");
                try (ParcelFileDescriptor.AutoCloseOutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(fd)) {
                    out.write(MARKER); out.flush();
                }
                boolean spawn = false;
                Process child = null;
                try {
                    child = new ProcessBuilder("/system/bin/id", "-u").redirectErrorStream(true).start();
                    if (child.waitFor(5, TimeUnit.SECONDS) && child.exitValue() == 0) {
                        byte[] bytes = new byte[64];
                        int n = child.getInputStream().read(bytes);
                        spawn = n > 0 && Integer.toString(uid).equals(new String(bytes, 0, n, StandardCharsets.UTF_8).trim());
                    }
                } catch (Exception ignored) { spawn = false; }
                finally { if (child != null) child.destroy(); }
                result.putBoolean("spawn_id", spawn);
                Message response = Message.obtain(null, 2);
                response.setData(result);
                msg.replyTo.send(response);
            } catch (Exception ignored) {
                try { Message response = Message.obtain(null, 2); response.setData(result); msg.replyTo.send(response); }
                catch (Exception alsoIgnored) { }
            }
            return true;
        }));
        @Override public IBinder onBind(Intent intent) { return incoming.getBinder(); }
    }
}

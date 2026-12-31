package com.seagullbird.armv7isoprobe;

import android.content.Context;
import android.os.Bundle;
import android.util.Base64;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.concurrent.TimeUnit;

/** Experimental shell-only transport probe. Not a sandbox or production worker. */
public final class ExperimentalExec {
    private static final int CAP = 32768;
    private static final class Capture implements Runnable {
        final InputStream input;
        final ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        volatile boolean truncated;
        Capture(InputStream in) { input = in; }
        @Override public void run() {
            try (InputStream in = input) {
                byte[] buf = new byte[4096];
                int n;
                while ((n = in.read(buf)) != -1) {
                    int keep = Math.min(n, CAP - bytes.size());
                    if (keep > 0) bytes.write(buf, 0, keep);
                    if (keep < n) truncated = true;
                }
            } catch (Exception ignored) { }
        }
    }
    public static Bundle run(Context context, String encoded) throws Exception {
        if (encoded == null || encoded.length() > 16384) throw new IllegalArgumentException("invalid request");
        byte[] raw = Base64.decode(encoded, Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING);
        JSONObject request = new JSONObject(new String(raw, StandardCharsets.UTF_8));
        if (request.length() != 1 || !request.has("argv")) throw new IllegalArgumentException("unsupported fields");
        JSONArray array = request.getJSONArray("argv");
        if (array.length() < 1 || array.length() > 32) throw new IllegalArgumentException("invalid argv");
        ArrayList<String> argv = new ArrayList<>();
        for (int i = 0; i < array.length(); i++) {
            Object value = array.get(i);
            if (!(value instanceof String)) throw new IllegalArgumentException("invalid argv item");
            String item = (String)value;
            if (item.length() > 4096 || item.indexOf('\0') >= 0 || (i == 0 && item.isEmpty()))
                throw new IllegalArgumentException("invalid argv item");
            argv.add(item);
        }
        File workspace = new File(context.getFilesDir(), "session-work-probe");
        if (!workspace.isDirectory() && !workspace.mkdir()) throw new IllegalStateException("workspace unavailable");
        ProcessBuilder builder = new ProcessBuilder(argv).directory(workspace);
        builder.environment().clear();
        builder.environment().put("PATH", "/system/bin");
        builder.environment().put("HOME", workspace.getAbsolutePath());
        builder.environment().put("TMPDIR", workspace.getAbsolutePath());
        Process child = builder.start();
        Capture stdout = new Capture(child.getInputStream()), stderr = new Capture(child.getErrorStream());
        Thread out = new Thread(stdout, "probe-stdout"), err = new Thread(stderr, "probe-stderr");
        out.start(); err.start();
        boolean timedOut = false;
        try {
            child.getOutputStream().close();
            if (!child.waitFor(5, TimeUnit.SECONDS)) {
                timedOut = true;
                child.destroyForcibly();
                child.waitFor(2, TimeUnit.SECONDS);
            }
            out.join(1000); err.join(1000);
            if (out.isAlive() || err.isAlive()) throw new IllegalStateException("probe streams not closed");
            JSONObject value = new JSONObject();
            value.put("exitCode", child.isAlive() ? -1 : child.exitValue());
            value.put("stdout", Base64.encodeToString(stdout.bytes.toByteArray(), Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING));
            value.put("stderr", Base64.encodeToString(stderr.bytes.toByteArray(), Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING));
            value.put("timedOut", timedOut);
            value.put("truncated", stdout.truncated || stderr.truncated);
            Bundle result = new Bundle();
            result.putString("result", Base64.encodeToString(value.toString().getBytes(StandardCharsets.UTF_8), Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING));
            return result;
        } finally {
            child.destroyForcibly();
            try { child.getInputStream().close(); } catch (Exception ignored) { }
            try { child.getErrorStream().close(); } catch (Exception ignored) { }
        }
    }
}

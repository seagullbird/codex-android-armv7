package com.seagullbird.armv7isoprobe;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.Binder;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.InputStream;
import java.util.List;
import java.util.concurrent.TimeUnit;

/** Diagnostic provider; experimental command transport is not a production sandbox. */
public final class ProviderProbe extends ContentProvider {
    private void requireShell() {
        if (Binder.getCallingUid() != 2000) throw new SecurityException("shell caller required");
    }
    @Override public boolean onCreate() { return true; }
    @Override public Bundle call(String method, String arg, Bundle extras) {
        requireShell();
        if ("ping".equals(method)) {
            Bundle result = new Bundle();
            result.putString("result", "shell-provider-probe-ok");
            return result;
        }
        if ("duplex-start".equals(method)) {
            try { return DuplexProbe.start(); }
            catch (Exception e) { throw new IllegalStateException("duplex probe failed"); }
        }
        if ("exec-server-start".equals(method)) {
            try { return DuplexProbe.startServer(getContext()); }
            catch (Exception e) { throw new IllegalStateException("exec-server probe failed"); }
        }
        if ("probe-exec".equals(method)) {
            try { return ExecProbe.run(getContext(), extras == null ? null : extras.getString("operation")); }
            catch (Exception e) { throw new IllegalStateException("probe failed"); }
        }
        if ("experimental-exec".equals(method)) {
            try { return ExperimentalExec.run(getContext(), extras == null ? null : extras.getString("request")); }
            catch (Exception e) { throw new IllegalStateException("experimental probe failed"); }
        }
        throw new IllegalArgumentException("unknown method");
    }
    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        requireShell();
        List<String> segments = uri.getPathSegments();
        if (segments.size() == 3 && "duplex".equals(segments.get(0))) {
            try { return DuplexProbe.open(segments.get(1), segments.get(2), mode); }
            catch (Exception e) { throw new FileNotFoundException("duplex unavailable"); }
        }
        if (!"r".equals(mode)) throw new FileNotFoundException();
        final File workspace;
        final ProcessBuilder builder;
        if ("/id".equals(uri.getPath())) {
            workspace = null;
            builder = new ProcessBuilder("/system/bin/id", "-u");
        } else if ("/work".equals(uri.getPath())) {
            workspace = new File(getContext().getFilesDir(), "provider-work-probe");
            if (!workspace.mkdir()) throw new FileNotFoundException("workspace unavailable");
            builder = new ProcessBuilder("/system/bin/sh", "-c", "printf provider-work-ok > marker; cat marker").directory(workspace);
        } else { throw new FileNotFoundException(); }
        try {
            final Process child = builder.redirectErrorStream(true).start();
            final ParcelFileDescriptor[] pipe = ParcelFileDescriptor.createPipe();
            new Thread(() -> {
                try (InputStream in = child.getInputStream();
                     ParcelFileDescriptor.AutoCloseOutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1])) {
                    byte[] bytes = new byte[256];
                    int n;
                    while ((n = in.read(bytes)) != -1) out.write(bytes, 0, n);
                    child.waitFor(5, TimeUnit.SECONDS);
                } catch (Exception ignored) { }
                finally {
                    child.destroy();
                    if (workspace != null) { new File(workspace, "marker").delete(); workspace.delete(); }
                }
            }, "probe-pipe").start();
            return pipe[0];
        } catch (Exception e) {
            if (workspace != null) workspace.delete();
            throw new FileNotFoundException("probe unavailable");
        }
    }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri u, String s, String[] a) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { throw new UnsupportedOperationException(); }
}

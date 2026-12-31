package com.seagullbird.armv7isoprobe;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.Binder;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import java.io.FileNotFoundException;
import java.io.InputStream;
import java.util.concurrent.TimeUnit;

/** Fixed diagnostic operations only; never accepts commands or user data. */
public final class ProviderProbe extends ContentProvider {
    private void requireShell() {
        if (Binder.getCallingUid() != 2000) throw new SecurityException("shell caller required");
    }
    @Override public boolean onCreate() { return true; }
    @Override public Bundle call(String method, String arg, Bundle extras) {
        requireShell();
        if (!"ping".equals(method)) throw new IllegalArgumentException("unknown method");
        Bundle result = new Bundle();
        result.putString("result", "shell-provider-probe-ok");
        return result;
    }
    @Override public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        requireShell();
        if (!"r".equals(mode) || !"/id".equals(uri.getPath())) throw new FileNotFoundException();
        try {
            final Process child = new ProcessBuilder("/system/bin/id", "-u").redirectErrorStream(true).start();
            final ParcelFileDescriptor[] pipe = ParcelFileDescriptor.createPipe();
            new Thread(() -> {
                try (InputStream in = child.getInputStream();
                     ParcelFileDescriptor.AutoCloseOutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1])) {
                    byte[] bytes = new byte[256];
                    int n;
                    while ((n = in.read(bytes)) != -1) out.write(bytes, 0, n);
                    child.waitFor(5, TimeUnit.SECONDS);
                } catch (Exception ignored) { }
                finally { child.destroy(); }
            }, "probe-pipe").start();
            return pipe[0];
        } catch (Exception e) { throw new FileNotFoundException("probe unavailable"); }
    }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { throw new UnsupportedOperationException(); }
    @Override public int delete(Uri u, String s, String[] a) { throw new UnsupportedOperationException(); }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { throw new UnsupportedOperationException(); }
}

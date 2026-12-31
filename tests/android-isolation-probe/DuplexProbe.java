package com.seagullbird.armv7isoprobe;

import android.content.Context;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Temporary test transport, not a production session manager. */
public final class DuplexProbe {
    private static final ConcurrentHashMap<String, State> sessions = new ConcurrentHashMap<>();
    private static final class State {
        final Process child;
        boolean inputOpened, outputOpened;
        State(Process child) { this.child = child; }
    }
    public static Bundle start() throws Exception {
        return launch(new ProcessBuilder("/system/bin/cat"));
    }
    public static Bundle startServer(Context context) throws Exception {
        File exe = new File(context.getApplicationInfo().nativeLibraryDir, "libcodex_worker.so");
        if (!exe.isFile()) throw new FileNotFoundException("diagnostic executable unavailable");
        File root = new File(context.getFilesDir(), "exec-server-probe");
        File home = new File(root, "home"), codexHome = new File(home, ".codex"), tmp = new File(root, "tmp"), workspace = new File(root, "workspace");
        if ((!codexHome.isDirectory() && !codexHome.mkdirs()) || (!tmp.isDirectory() && !tmp.mkdirs()) || (!workspace.isDirectory() && !workspace.mkdirs()))
            throw new IllegalStateException("probe directories unavailable");
        ProcessBuilder builder = new ProcessBuilder(exe.getAbsolutePath(), "exec-server", "--listen", "stdio").directory(workspace);
        builder.environment().put("HOME", home.getAbsolutePath());
        builder.environment().put("CODEX_HOME", codexHome.getAbsolutePath());
        builder.environment().put("TMPDIR", tmp.getAbsolutePath());
        return launch(builder);
    }
    private static Bundle launch(ProcessBuilder builder) throws Exception {
        if (sessions.size() >= 4) throw new IllegalStateException("too many probes");
        String id = UUID.randomUUID().toString();
        Process child = builder.start();
        new Thread(() -> {
            try (InputStream err = child.getErrorStream()) {
                byte[] bytes = new byte[1024];
                while (err.read(bytes) != -1) { }
            } catch (Exception ignored) { }
        }, "probe-duplex-stderr").start();
        sessions.put(id, new State(child));
        Bundle result = new Bundle();
        result.putString("session", id);
        return result;
    }
    public static ParcelFileDescriptor open(String id, String direction, String mode) throws Exception {
        if (id == null || !id.matches("[0-9a-f-]{36}")) throw new FileNotFoundException();
        State state = sessions.get(id);
        if (state == null) throw new FileNotFoundException();
        synchronized (state) {
            if ("input".equals(direction) && "w".equals(mode) && !state.inputOpened) {
                state.inputOpened = true;
                ParcelFileDescriptor[] pipe = ParcelFileDescriptor.createPipe();
                new Thread(() -> {
                    try (InputStream in = new ParcelFileDescriptor.AutoCloseInputStream(pipe[0]);
                         OutputStream out = state.child.getOutputStream()) {
                        byte[] bytes = new byte[1024];
                        int n;
                        while ((n = in.read(bytes)) != -1) { out.write(bytes, 0, n); out.flush(); }
                    } catch (Exception ignored) { state.child.destroyForcibly(); }
                }, "probe-duplex-in").start();
                return pipe[1];
            }
            if ("output".equals(direction) && "r".equals(mode) && !state.outputOpened) {
                state.outputOpened = true;
                ParcelFileDescriptor[] pipe = ParcelFileDescriptor.createPipe();
                new Thread(() -> {
                    try (InputStream in = state.child.getInputStream();
                         OutputStream out = new ParcelFileDescriptor.AutoCloseOutputStream(pipe[1])) {
                        byte[] bytes = new byte[1024];
                        int n;
                        while ((n = in.read(bytes)) != -1) { out.write(bytes, 0, n); out.flush(); }
                    } catch (Exception ignored) { }
                    finally { state.child.destroyForcibly(); sessions.remove(id, state); }
                }, "probe-duplex-out").start();
                return pipe[0];
            }
        }
        throw new FileNotFoundException();
    }
}

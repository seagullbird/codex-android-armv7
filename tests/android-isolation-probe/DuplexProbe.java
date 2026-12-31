package com.seagullbird.armv7isoprobe;

import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import java.io.FileNotFoundException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Fixed cat subprocess only. This is not a production session manager. */
public final class DuplexProbe {
    private static final ConcurrentHashMap<String, State> sessions = new ConcurrentHashMap<>();
    private static final class State {
        final Process child;
        boolean inputOpened, outputOpened;
        State(Process child) { this.child = child; }
    }
    public static Bundle start() throws Exception {
        if (sessions.size() >= 4) throw new IllegalStateException("too many probes");
        String id = UUID.randomUUID().toString();
        Process child = new ProcessBuilder("/system/bin/cat").redirectErrorStream(true).start();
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

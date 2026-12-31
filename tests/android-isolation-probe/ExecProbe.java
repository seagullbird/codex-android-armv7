package com.seagullbird.armv7isoprobe;

import android.content.Context;
import android.os.Bundle;
import android.util.Base64;
import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;

/** Fixed, harmless diagnostic commands only; not an execution service. */
public final class ExecProbe {
    private static String read(InputStream input) throws Exception {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] b = new byte[512];
        int n;
        while ((n = input.read(b)) != -1) {
            if (output.size() + n > 4096) throw new IllegalStateException("probe output exceeded cap");
            output.write(b, 0, n);
        }
        return output.toString("UTF-8");
    }
    public static Bundle run(Context context, String operation) throws Exception {
        String command;
        switch (operation) {
            case "separate": command = "printf alpha; printf beta >&2; exit 7"; break;
            case "write": command = "printf session-marker > session-file"; break;
            case "read": command = "cat session-file"; break;
            default: throw new IllegalArgumentException("unknown probe operation");
        }
        File workspace = new File(context.getFilesDir(), "session-work-probe");
        if (!workspace.isDirectory() && !workspace.mkdir()) throw new IllegalStateException("workspace unavailable");
        Process child = new ProcessBuilder("/system/bin/sh", "-c", command).directory(workspace).start();
        try {
            if (!child.waitFor(5, TimeUnit.SECONDS)) throw new IllegalStateException("probe timeout");
            JSONObject value = new JSONObject();
            value.put("exitCode", child.exitValue());
            value.put("stdout", read(child.getInputStream()));
            value.put("stderr", read(child.getErrorStream()));
            Bundle result = new Bundle();
            result.putString("result", Base64.encodeToString(value.toString().getBytes(StandardCharsets.UTF_8),
                Base64.URL_SAFE | Base64.NO_WRAP | Base64.NO_PADDING));
            return result;
        } finally { child.destroy(); }
    }
}

package com.seagullbird.armv7isoprobe;

import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.os.ParcelFileDescriptor;
import android.util.Log;
import org.json.JSONObject;

/** Exercises only fixed provider probes from a non-shell application UID. */
public final class ProviderDenialActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        String nonce = getIntent().getStringExtra("nonce");
        if (nonce == null || !nonce.matches("[0-9a-f]{32}")) { finish(); return; }
        boolean callDenied = false, readDenied = false;
        Uri base = Uri.parse("content://com.seagullbird.armv7isoprobe.probe");
        try { getContentResolver().call(base, "ping", null, null); }
        catch (SecurityException e) { callDenied = true; }
        try (ParcelFileDescriptor ignored = getContentResolver().openFileDescriptor(Uri.withAppendedPath(base, "id"), "r")) { }
        catch (SecurityException e) { readDenied = true; }
        catch (Exception ignored) { }
        try {
            JSONObject report = new JSONObject();
            report.put("app_call_denied", callDenied);
            report.put("app_read_denied", readDenied);
            Log.i("Armv7IsoProbe", "RESULT " + nonce + " " + report.toString());
        } catch (Exception ignored) { }
        finish();
    }
}

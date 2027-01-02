package com.irishtechconnect.miscreant;

import android.app.Activity;
import android.content.*;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.*;
import android.speech.tts.TextToSpeech;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.net.*;

public class MainActivity extends Activity {
    static final String HOME = "http://127.0.0.1:8080", RUN = "com.termux.permission.RUN_COMMAND";
    static final String BASH = "/data/data/com.termux/files/usr/bin/bash";
    static final String SERVE = "cd \"$HOME/miscreant\" || exit 1; curl -s -o /dev/null " + HOME
            + " && exit 0; termux-wake-lock; exec python local.py \"$HOME/storage/shared/Documents/A.I. - Models\"";
    static final int PICK = 1, SAVE = 2;

    private WebView web;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private ValueCallback<Uri[]> picking;
    private byte[] saving;
    private TextToSpeech tts;
    private boolean ttsReady, busy, asked, fresh;
    private String shim;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        shim = asset("shim.js");
        web = new WebView(this);
        web.setBackgroundColor(0xff030906);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Bridge(), "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, String url) {
                if (url.equals(HOME) || url.startsWith(HOME + "/")) return false;
                if (url.startsWith("http")) open(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                return true;
            }
            @Override public void onPageFinished(WebView v, String url) {
                if (!url.startsWith(HOME)) return;
                if (fresh) { fresh = false; v.clearHistory(); } // Back must never return to the start screen
                v.evaluateJavascript(shim, null);
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (picking != null) picking.onReceiveValue(null);
                picking = cb;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                startActivityForResult(i, PICK);
                return true;
            }
        });
        tts = new TextToSpeech(this, new TextToSpeech.OnInitListener() {
            @Override public void onInit(int status) { ttsReady = status == TextToSpeech.SUCCESS; }
        });
        setContentView(web);
        connect();
    }

    /* Load Miscreant, asking Termux to start it if nothing is listening yet. */
    private void connect() {
        if (busy) return;
        busy = true;
        web.loadDataWithBaseURL(null, asset("start.html"), "text/html", "utf-8", null);
        if (checkSelfPermission(RUN) != PackageManager.PERMISSION_GRANTED && !asked) {
            asked = true;
            requestPermissions(new String[]{RUN}, 3);
        }
        new Thread(new Runnable() {
            @Override public void run() {
                String problem = null;
                if (!up()) {
                    problem = startServer();
                    for (int i = 0; problem == null && i < 60 && !up(); i++) SystemClock.sleep(500);
                    if (problem == null && !up()) problem = "Miscreant did not start. Check the setup below.";
                }
                final String p = problem;
                ui.post(new Runnable() {
                    @Override public void run() {
                        busy = false;
                        if (p == null) { fresh = true; web.loadUrl(HOME); }
                        else ui.postDelayed(new Runnable() { @Override public void run() { web.evaluateJavascript("help('" + p + "')", null); } }, 600);
                    }
                });
            }
        }).start();
    }

    private static boolean up() {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(HOME).openConnection();
            c.setConnectTimeout(700);
            c.setReadTimeout(2000);
            c.getResponseCode();
            c.disconnect();
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    private String startServer() {
        if (checkSelfPermission(RUN) != PackageManager.PERMISSION_GRANTED)
            return "Miscreant is not allowed to start Termux yet.";
        Intent i = new Intent("com.termux.RUN_COMMAND");
        i.setClassName("com.termux", "com.termux.app.RunCommandService");
        i.putExtra("com.termux.RUN_COMMAND_PATH", BASH);
        i.putExtra("com.termux.RUN_COMMAND_ARGUMENTS", new String[]{"-c", SERVE});
        i.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);
        try {
            Object done = Build.VERSION.SDK_INT >= 26
                    ? Context.class.getMethod("startForegroundService", Intent.class).invoke(this, i)
                    : startService(i);
            return done == null ? "Termux was not found. Install it first." : null;
        } catch (Exception e) {
            return "Termux refused to start. Check the setup below.";
        }
    }

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        if (code == 3 && results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) retryWhenFree();
    }

    private void retryWhenFree() {
        ui.postDelayed(new Runnable() {
            @Override public void run() { if (busy) retryWhenFree(); else connect(); }
        }, 300);
    }

    private void open(Intent i) {
        try { startActivity(i); } catch (Exception e) { toast("No app can open that"); }
    }

    private void toast(String t) { Toast.makeText(this, t, Toast.LENGTH_SHORT).show(); }

    private String asset(String name) {
        try {
            InputStream in = getAssets().open(name);
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            for (int n; (n = in.read(b)) > 0; ) out.write(b, 0, n);
            in.close();
            return out.toString("UTF-8");
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (code == PICK && picking != null) {
            picking.onReceiveValue(uri == null ? null : new Uri[]{uri});
            picking = null;
        } else if (code == SAVE && saving != null) {
            if (uri != null) try {
                OutputStream out = getContentResolver().openOutputStream(uri);
                out.write(saving);
                out.close();
                toast("Saved");
            } catch (Exception e) {
                toast("Could not save that file");
            }
            saving = null;
        }
    }

    @Override public void onBackPressed() {
        if (web.canGoBack() && web.getUrl() != null && web.getUrl().startsWith(HOME)) web.goBack();
        else moveTaskToBack(true);
    }

    /* If Termux was closed while we were away, start Miscreant again. */
    @Override protected void onResume() {
        super.onResume();
        if (busy || web.getUrl() == null || !web.getUrl().startsWith(HOME)) return;
        new Thread(new Runnable() {
            @Override public void run() {
                if (up() || up()) return;
                ui.post(new Runnable() { @Override public void run() { connect(); } });
            }
        }).start();
    }

    @Override protected void onPause() { super.onPause(); android.webkit.CookieManager.getInstance().flush(); }

    @Override protected void onDestroy() { if (tts != null) tts.shutdown(); super.onDestroy(); }

    static String typeOf(String name) {
        String t = MimeTypeMap.getSingleton().getMimeTypeFromExtension(name.substring(name.lastIndexOf('.') + 1));
        return t != null ? t : "application/octet-stream";
    }

    private void say(final String t) {
        ui.post(new Runnable() { @Override public void run() { toast(t); } });
    }

    /* Android 10 and later: write straight into Downloads, then read it back to prove it is there. */
    private void toDownloads(String name, byte[] data) {
        Uri uri = null;
        try {
            ContentValues v = new ContentValues();
            v.put("_display_name", name);
            v.put("mime_type", typeOf(name));
            v.put("relative_path", "Download/");
            uri = getContentResolver().insert(Uri.parse("content://media/external/downloads"), v);
            OutputStream out = getContentResolver().openOutputStream(uri);
            out.write(data);
            out.close();
            InputStream in = getContentResolver().openInputStream(uri);
            byte[] b = new byte[8192];
            int size = 0;
            for (int n; (n = in.read(b)) > 0; ) size += n;
            in.close();
            say(size == data.length ? "Saved to Downloads (" + size + " bytes)"
                    : "Save failed: only " + size + " of " + data.length + " bytes written");
        } catch (Exception e) {
            say("Save failed: " + e.getMessage());
        }
    }

    class Bridge {
        @JavascriptInterface public void save(final String name, final String base64) {
            final byte[] data = android.util.Base64.decode(base64, android.util.Base64.DEFAULT);
            if (data.length == 0) { say("Nothing to save: the file came through empty"); return; }
            if (Build.VERSION.SDK_INT >= 29) { toDownloads(name, data); return; }
            ui.post(new Runnable() {
                @Override public void run() {
                    saving = data;
                    Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                    i.addCategory(Intent.CATEGORY_OPENABLE);
                    i.setType(typeOf(name));
                    i.putExtra(Intent.EXTRA_TITLE, name);
                    startActivityForResult(i, SAVE);
                }
            });
        }
        @JavascriptInterface public void speak(String text, float rate, float pitch) {
            if (!ttsReady) {
                ui.post(new Runnable() { @Override public void run() { toast("No speech engine is ready on this phone"); } });
                return;
            }
            tts.setLanguage(new java.util.Locale("en", "IE"));
            tts.setSpeechRate(rate);
            tts.setPitch(pitch);
            tts.speak(text, TextToSpeech.QUEUE_ADD, null, "mc");
        }
        @JavascriptInterface public void hush() { if (ttsReady) tts.stop(); }
        @JavascriptInterface public void copy(final String text) {
            ui.post(new Runnable() {
                @Override public void run() {
                    ((ClipboardManager) getSystemService(CLIPBOARD_SERVICE))
                            .setPrimaryClip(ClipData.newPlainText("Miscreant", text));
                    toast("Copied");
                }
            });
        }
        @JavascriptInterface public void retry() {
            ui.post(new Runnable() { @Override public void run() { connect(); } });
        }
        @JavascriptInterface public void termux() {
            ui.post(new Runnable() {
                @Override public void run() {
                    Intent i = getPackageManager().getLaunchIntentForPackage("com.termux");
                    if (i != null) open(i); else toast("Termux is not installed");
                }
            });
        }
    }
}

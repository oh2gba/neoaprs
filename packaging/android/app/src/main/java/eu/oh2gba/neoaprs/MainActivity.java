package eu.oh2gba.neoaprs;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.util.Base64;
import android.view.WindowInsets;
import android.window.OnBackInvokedDispatcher;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.IOException;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;

/** The daemon's page in a WebView: the same page as on every system. */
public class MainActivity extends Activity {
    private static final long LOOK_EVERY_MS = 300;
    private static final int ASKED = 1;
    private static final int SAVED = 2;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable look = this::look;
    private WebView web;
    private NeoService.Page shown = null;
    private boolean forgetHistory = false;
    private byte[] toSave = null;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(Color.parseColor("#0a2a3d"));
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        web.addJavascriptInterface(new Saver(), "NeoApp");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri url = request.getUrl();
                NeoService.Page page = shown;
                if (page != null && sameOrigin(url, Uri.parse(page.url))) {
                    return false; // the token's cookie goes to no other port of the loopback
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, url)); // the manual, GitHub: the phone's browser
                } catch (ActivityNotFoundException e) {
                    android.util.Log.i(NeoService.TAG, "no app opens " + url);
                }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (forgetHistory) {
                    forgetHistory = false;
                    view.clearHistory(); // Back never leads to the page of an earlier run
                }
            }
        });
        // Android 15 draws the app under the system bars: the page keeps clear of them
        web.setOnApplyWindowInsetsListener((view, insets) -> {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                Insets bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
            }
            return insets;
        });
        setContentView(web); // no saved state: after a new process the page is loaded once the new daemon answers
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                    OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        }
        askForPermissions();
    }

    @Override
    protected void onResume() {
        super.onResume();
        startService(); // again: a daemon that has ended starts anew when the app is opened
        look();
    }

    @Override
    protected void onPause() {
        handler.removeCallbacks(look);
        super.onPause();
    }

    private static boolean sameOrigin(Uri url, Uri page) {
        return "http".equals(url.getScheme()) && page.getHost() != null && page.getHost().equals(url.getHost())
                && page.getPort() == url.getPort();
    }

    private void startService() {
        startForegroundService(new Intent(this, NeoService.class));
    }

    private void askForPermissions() {
        List<String> wanted = new ArrayList<>();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            wanted.add(Manifest.permission.BLUETOOTH_CONNECT);
            wanted.add(Manifest.permission.BLUETOOTH_SCAN);
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            wanted.add(Manifest.permission.POST_NOTIFICATIONS);
        }
        List<String> missing = new ArrayList<>();
        for (String permission : wanted) {
            if (checkSelfPermission(permission) != PackageManager.PERMISSION_GRANTED) {
                missing.add(permission);
            }
        }
        if (!missing.isEmpty()) {
            requestPermissions(missing.toArray(new String[0]), ASKED);
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        startService(); // the service takes the connected-device type once Nearby devices is allowed
    }

    /** Loads the page of each new daemon, with its token as a cookie, once it answers. */
    private void look() {
        handler.removeCallbacks(look);
        NeoService.Page page = NeoService.page;
        if (page != null && page != shown) {
            shown = page;
            CookieManager cookies = CookieManager.getInstance();
            cookies.setAcceptCookie(true);
            String cookie = NeoService.APP_COOKIE + "=" + page.token + "; Path=/; HttpOnly; SameSite=Strict";
            cookies.setCookie(page.url, cookie, done -> {
                if (shown == page && !isDestroyed()) {
                    forgetHistory = true;
                    web.loadUrl(page.url);
                }
            });
        }
        handler.postDelayed(look, LOOK_EVERY_MS);
    }

    /** The page's way to save a file it made (the support file, the Packets list): the system's Save dialog. */
    public final class Saver {
        @JavascriptInterface
        public void save(String name, String mime, String base64) {
            byte[] bytes;
            try {
                bytes = Base64.decode(base64, Base64.DEFAULT);
            } catch (IllegalArgumentException e) {
                return;
            }
            handler.post(() -> {
                toSave = bytes;
                Intent ask = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType(mime == null || mime.isEmpty() ? "application/octet-stream" : mime)
                        .putExtra(Intent.EXTRA_TITLE, name == null ? "" : name.replaceAll("[/\\\\]", "_"));
                try {
                    startActivityForResult(ask, SAVED);
                } catch (ActivityNotFoundException e) {
                    toSave = null;
                    android.util.Log.i(NeoService.TAG, "no app saves a file");
                }
            });
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        byte[] bytes = toSave;
        toSave = null;
        if (code != SAVED || result != RESULT_OK || data == null || data.getData() == null || bytes == null) {
            return;
        }
        Uri where = data.getData();
        new Thread(() -> {
            try (OutputStream out = getContentResolver().openOutputStream(where)) {
                if (out != null) {
                    out.write(bytes);
                }
            } catch (IOException | SecurityException e) {
                android.util.Log.w(NeoService.TAG, "the file could not be saved", e);
            }
        }, "neoaprs-save").start();
    }

    @Override
    public void onBackPressed() {
        back();
    }

    private void back() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            moveTaskToBack(true); // the station keeps running; the notification brings the page back
        }
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        web.destroy();
        super.onDestroy();
    }
}

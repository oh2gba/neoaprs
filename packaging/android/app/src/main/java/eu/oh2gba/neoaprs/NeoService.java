package eu.oh2gba.neoaprs;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.SecureRandom;
import java.util.Locale;
import java.util.regex.Pattern;

/** Keeps the daemon (the same Python program as on every system) and the Bluetooth bridge running. */
public class NeoService extends Service {
    static final String TAG = "NeoAPRS";
    static final int WEB_PORT = 7303;
    /** Makes a request the operator's (neoaprs/web/access.py APP_COOKIE); every other app shares the loopback. */
    static final String APP_COOKIE = "neoaprs_app";
    /** Where the daemon writes its page's address once it listens (neoaprs/cli/logfile.py PAGE_FILE). */
    private static final String PAGE_FILE = "neoaprs-web.url";
    private static final Pattern OWN_PAGE = Pattern.compile("http://127\\.0\\.0\\.1:\\d{1,5}/");
    /** A debug build keeps the token here for the emulator check (adb run-as); a release build never. */
    private static final String DEBUG_TOKEN_FILE = "debug-page-token";
    private static final String CHANNEL = "neoaprs";
    private static final int NOTIFICATION = 1;
    private static final long LOOK_EVERY_MS = 500;
    private static final long STOP_AGAIN_MS = 1000;

    /** The daemon's page and the token its WebView carries. */
    static final class Page {
        final String url;
        final String token;

        Page(String url, String token) {
            this.url = url;
            this.token = token;
        }
    }

    /** The page once it answers to its token; the activity shows it from then on. */
    static volatile Page page = null;

    /** The daemon of this process: a new one starts once the one before has ended. */
    private static Thread daemon;

    private BluetoothBridge bridge;
    private PowerManager.WakeLock awake;
    private volatile boolean ending = false;

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationManager manager = getSystemService(NotificationManager.class);
        manager.createNotificationChannel(
                new NotificationChannel(CHANNEL, getString(R.string.channel_name), NotificationManager.IMPORTANCE_LOW));
        goForeground();
        // beacons, retries and timers go on with the screen off
        awake = getSystemService(PowerManager.class).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "NeoAPRS:station");
        awake.setReferenceCounted(false);
        awake.acquire();
        try {
            bridge = new BluetoothBridge(this);
            bridge.start();
        } catch (IOException e) {
            Log.e(TAG, "the Bluetooth bridge could not listen", e);
        }
        startDaemon();
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        goForeground(); // again: the type follows a permission granted since
        return START_STICKY;
    }

    private void goForeground() {
        Intent open = new Intent(this, MainActivity.class).setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent tap = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE);
        Notification notification = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_notification)
                .setContentTitle(getString(R.string.app_name))
                .setContentText(getString(R.string.running))
                .setContentIntent(tap)
                .setOngoing(true)
                .build();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(NOTIFICATION, notification, foregroundType());
        } else {
            startForeground(NOTIFICATION, notification);
        }
    }

    /** connectedDevice needs Nearby devices granted from Android 14 on; until then the station runs as specialUse. */
    private int foregroundType() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            return ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE;
        }
        boolean granted = checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED;
        return granted
                ? ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE | ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE
                : ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE;
    }

    private String dataDir() {
        File folder = new File(getFilesDir(), "neoaprs");
        folder.mkdirs();
        return folder.getAbsolutePath();
    }

    private static String randomToken() {
        byte[] random = new byte[24];
        new SecureRandom().nextBytes(random);
        StringBuilder hex = new StringBuilder();
        for (byte b : random) {
            hex.append(String.format(Locale.ROOT, "%02x", b));
        }
        return hex.toString();
    }

    private void startDaemon() {
        final int bridgePort = bridge != null ? bridge.port() : 0;
        final String bridgeToken = bridge != null ? bridge.token() : "none";
        final String token = randomToken();
        final String folder = dataDir();
        final Thread before = daemon;
        daemon = new Thread(() -> {
            try {
                if (before != null) {
                    before.join(); // the data folder and the port are free once it has ended
                }
                if (ending) {
                    return;
                }
                new File(folder, PAGE_FILE).delete(); // the address of an earlier run is not this one's
                if (BuildConfig.PRETEND_DOOR) {
                    Files.write(new File(getFilesDir(), DEBUG_TOKEN_FILE).toPath(),
                            token.getBytes(StandardCharsets.US_ASCII));
                }
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(this));
                }
                startLookingForThePage(Thread.currentThread(), new File(folder, PAGE_FILE), token);
                PyObject app = Python.getInstance().getModule("neoaprs.androidapp");
                int code = app.callAttr("run", folder, WEB_PORT, bridgePort, bridgeToken, token).toInt();
                Log.i(TAG, "the daemon ended with " + code);
            } catch (Throwable e) {
                Log.e(TAG, "the daemon ended with an error", e);
            }
            page = null;
            if (!ending) {
                stopSelf();
            }
        }, "neoaprs-daemon");
        daemon.start();
    }

    /** The page is the one whose address the daemon wrote into its own folder, once it takes the token. */
    private void startLookingForThePage(Thread runner, File address, String token) {
        new Thread(() -> {
            while (!ending && runner.isAlive()) {
                String url = ownPage(address);
                if (url != null && answers(url, token)) {
                    page = new Page(url, token);
                    return;
                }
                try {
                    Thread.sleep(LOOK_EVERY_MS);
                } catch (InterruptedException e) {
                    return;
                }
            }
        }, "neoaprs-page").start();
    }

    private static String ownPage(File address) {
        try {
            String text = new String(Files.readAllBytes(address.toPath()), StandardCharsets.US_ASCII).trim();
            return OWN_PAGE.matcher(text).matches() ? text : null;
        } catch (IOException e) {
            return null;
        }
    }

    /** Whether the daemon there lets the token in: GET /access answers 204 to the operator. */
    private static boolean answers(String url, String token) {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(url + "access").openConnection();
            connection.setConnectTimeout(1000);
            connection.setReadTimeout(2000);
            connection.setUseCaches(false);
            connection.setRequestProperty("Cookie", APP_COOKIE + "=" + token);
            return connection.getResponseCode() == 204;
        } catch (IOException e) {
            return false;
        } finally {
            if (connection != null) {
                connection.disconnect();
            }
        }
    }

    @Override
    public void onDestroy() {
        ending = true;
        page = null;
        if (bridge != null) {
            bridge.close();
        }
        final Thread running = daemon;
        if (running != null && running.isAlive()) {
            final String folder = dataDir();
            // again until it ends: a daemon that is still starting clears a stop request it finds
            new Thread(() -> {
                try {
                    while (running.isAlive()) {
                        if (Python.isStarted()) {
                            Python.getInstance().getModule("neoaprs.androidapp").callAttr("stop", folder);
                        }
                        running.join(STOP_AGAIN_MS);
                    }
                } catch (InterruptedException e) {
                    Log.i(TAG, "the stop of the daemon was interrupted");
                }
            }, "neoaprs-stop").start();
        }
        if (awake != null) {
            awake.release();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

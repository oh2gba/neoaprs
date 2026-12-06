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
import android.util.Log;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

import java.io.File;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;

/** Keeps the daemon (the same Python program as on every system) and the Bluetooth bridge running. */
public class NeoService extends Service {
    static final String TAG = "NeoAPRS";
    static final int WEB_PORT = 7303;
    static final String PAGE = "http://127.0.0.1:" + WEB_PORT + "/";
    private static final String CHANNEL = "neoaprs";
    private static final int NOTIFICATION = 1;
    private static final long LOOK_EVERY_MS = 500;

    /** Whether the page answers; the activity shows it from then on. */
    static volatile boolean pageUp = false;

    private BluetoothBridge bridge;
    private Thread daemon;
    private volatile boolean ending = false;

    @Override
    public void onCreate() {
        super.onCreate();
        NotificationManager manager = getSystemService(NotificationManager.class);
        manager.createNotificationChannel(
                new NotificationChannel(CHANNEL, getString(R.string.channel_name), NotificationManager.IMPORTANCE_LOW));
        goForeground();
        try {
            bridge = new BluetoothBridge(this);
            bridge.start();
        } catch (IOException e) {
            Log.e(TAG, "the Bluetooth bridge could not listen", e);
        }
        startDaemon();
        startLookingForThePage();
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

    private void startDaemon() {
        final int bridgePort = bridge != null ? bridge.port() : 0;
        final String token = bridge != null ? bridge.token() : "none";
        daemon = new Thread(() -> {
            try {
                if (!Python.isStarted()) {
                    Python.start(new AndroidPlatform(this));
                }
                PyObject app = Python.getInstance().getModule("neoaprs.androidapp");
                int code = app.callAttr("run", dataDir(), WEB_PORT, bridgePort, token).toInt();
                Log.i(TAG, "the daemon ended with " + code);
            } catch (Throwable e) {
                Log.e(TAG, "the daemon ended with an error", e);
            }
            pageUp = false;
            if (!ending) {
                stopSelf();
            }
        }, "neoaprs-daemon");
        daemon.start();
    }

    private void startLookingForThePage() {
        new Thread(() -> {
            while (!ending && !pageUp) {
                pageUp = answers();
                if (!pageUp) {
                    try {
                        Thread.sleep(LOOK_EVERY_MS);
                    } catch (InterruptedException e) {
                        return;
                    }
                }
            }
        }, "neoaprs-page").start();
    }

    private static boolean answers() {
        HttpURLConnection connection = null;
        try {
            connection = (HttpURLConnection) new URL(PAGE).openConnection();
            connection.setConnectTimeout(1000);
            connection.setReadTimeout(2000);
            return connection.getResponseCode() == 200;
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
        pageUp = false;
        if (bridge != null) {
            bridge.close();
        }
        if (Python.isStarted() && daemon != null && daemon.isAlive()) {
            final String folder = dataDir();
            new Thread(() -> Python.getInstance().getModule("neoaprs.androidapp").callAttr("stop", folder)).start();
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

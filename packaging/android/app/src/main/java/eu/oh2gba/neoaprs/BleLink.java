package eu.oh2gba.neoaprs;

import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothGatt;
import android.bluetooth.BluetoothGattCallback;
import android.bluetooth.BluetoothGattCharacteristic;
import android.bluetooth.BluetoothGattDescriptor;
import android.bluetooth.BluetoothGattService;
import android.bluetooth.BluetoothProfile;
import android.bluetooth.BluetoothStatusCodes;
import android.content.Context;
import android.os.Build;
import android.util.Log;

import java.io.Closeable;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Socket;
import java.util.Arrays;
import java.util.Locale;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;

/**
 * A Bluetooth LE KISS TNC: the KISS service of the Mobilinkd TNC3 and TNC4 or the Nordic UART service
 * (as neoaprs/btle.py names them), or a service UUID given after the address. Notifications go to the
 * daemon's socket; what the daemon writes goes out in pieces that fit the link.
 */
@SuppressWarnings({"MissingPermission", "deprecation"})
final class BleLink implements Closeable {
    private static final UUID[][] PROFILES = {
        {uuid("00000001-ba2a-46c9-ae49-01b0961f68bb"), uuid("00000002-ba2a-46c9-ae49-01b0961f68bb"),
            uuid("00000003-ba2a-46c9-ae49-01b0961f68bb")},
        {uuid("6e400001-b5a3-f393-e0a9-e50e24dcca9e"), uuid("6e400002-b5a3-f393-e0a9-e50e24dcca9e"),
            uuid("6e400003-b5a3-f393-e0a9-e50e24dcca9e")},
    };
    private static final String[] NAMES = {"mobilinkd", "nus"};
    private static final UUID NOTIFY_SWITCH = uuid("00002902-0000-1000-8000-00805f9b34fb");
    private static final long CONNECT_SEC = 25;
    private static final long WRITE_SEC = 5;
    private static final int WANTED_MTU = 247;
    private static final int ATT_HEADER = 3;

    private final Context context;
    private final BluetoothAdapter adapter;
    private final String address;
    private final String profile;
    private final Socket client;
    private final CountDownLatch ready = new CountDownLatch(1);
    private final Semaphore written = new Semaphore(0);
    private volatile BluetoothGatt gatt;
    private volatile BluetoothGattCharacteristic write;
    private volatile String refusal = "no_answer";
    private volatile int chunk = 20;
    private volatile boolean lost = false;

    BleLink(Context context, BluetoothAdapter adapter, String address, String profile, Socket client) {
        this.context = context;
        this.adapter = adapter;
        this.address = address;
        this.profile = profile;
        this.client = client;
    }

    private static UUID uuid(String text) {
        return UUID.fromString(text);
    }

    /** Connects and finds the service; returns null, or the bridge's code of why not. */
    String connect() {
        BluetoothDevice device;
        try {
            device = adapter.getRemoteDevice(address);
        } catch (IllegalArgumentException e) {
            return "bad_address";
        }
        try {
            gatt = device.connectGatt(context, false, callback, BluetoothDevice.TRANSPORT_LE);
        } catch (SecurityException e) {
            return "no_permission";
        }
        try {
            if (!ready.await(CONNECT_SEC, TimeUnit.SECONDS)) {
                return "no_answer";
            }
        } catch (InterruptedException e) {
            return "no_answer";
        }
        return write == null || lost ? refusal : null;
    }

    private UUID[] wanted(BluetoothGatt found) {
        if (profile != null) {
            for (int i = 0; i < NAMES.length; i++) {
                if (NAMES[i].equalsIgnoreCase(profile)) {
                    return PROFILES[i];
                }
            }
            String text = profile.length() == 4 ? "0000" + profile + "-0000-1000-8000-00805f9b34fb" : profile;
            try {
                return new UUID[] {UUID.fromString(text.toLowerCase(Locale.ROOT)), null, null};
            } catch (IllegalArgumentException e) {
                return null;
            }
        }
        for (UUID[] known : PROFILES) {
            if (found.getService(known[0]) != null) {
                return known;
            }
        }
        return null;
    }

    private final BluetoothGattCallback callback = new BluetoothGattCallback() {
        @Override
        public void onConnectionStateChange(BluetoothGatt g, int status, int state) {
            if (state == BluetoothProfile.STATE_CONNECTED) {
                if (!g.requestMtu(WANTED_MTU)) {
                    g.discoverServices();
                }
            } else if (state == BluetoothProfile.STATE_DISCONNECTED) {
                boolean connecting = ready.getCount() > 0;
                lost = true;
                ready.countDown();
                written.release();
                if (!connecting) {
                    BluetoothBridge.closeQuietly(client); // while connecting, the bridge answers the refusal first
                }
            }
        }

        @Override
        public void onMtuChanged(BluetoothGatt g, int mtu, int status) {
            if (status == BluetoothGatt.GATT_SUCCESS) {
                chunk = Math.max(20, mtu - ATT_HEADER);
            }
            g.discoverServices();
        }

        @Override
        public void onServicesDiscovered(BluetoothGatt g, int status) {
            UUID[] uuids = wanted(g);
            BluetoothGattService service = uuids == null ? null : g.getService(uuids[0]);
            if (service == null) {
                refusal = "no_service";
                ready.countDown();
                return;
            }
            BluetoothGattCharacteristic out = null;
            BluetoothGattCharacteristic in = null;
            for (BluetoothGattCharacteristic c : service.getCharacteristics()) {
                int p = c.getProperties();
                boolean writes = (p & (BluetoothGattCharacteristic.PROPERTY_WRITE
                        | BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE)) != 0;
                boolean tells = (p & (BluetoothGattCharacteristic.PROPERTY_NOTIFY
                        | BluetoothGattCharacteristic.PROPERTY_INDICATE)) != 0;
                if (out == null && writes && (uuids[1] == null || uuids[1].equals(c.getUuid()))) {
                    out = c;
                }
                if (in == null && tells && (uuids[2] == null || uuids[2].equals(c.getUuid()))) {
                    in = c;
                }
            }
            if (out == null || in == null) {
                refusal = "no_service";
                ready.countDown();
                return;
            }
            g.setCharacteristicNotification(in, true);
            BluetoothGattDescriptor descriptor = in.getDescriptor(NOTIFY_SWITCH);
            write = out;
            if (descriptor == null) {
                ready.countDown();
                return;
            }
            byte[] on = (in.getProperties() & BluetoothGattCharacteristic.PROPERTY_NOTIFY) != 0
                    ? BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                    : BluetoothGattDescriptor.ENABLE_INDICATION_VALUE;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                g.writeDescriptor(descriptor, on);
            } else {
                descriptor.setValue(on);
                g.writeDescriptor(descriptor);
            }
        }

        @Override
        public void onDescriptorWrite(BluetoothGatt g, BluetoothGattDescriptor descriptor, int status) {
            ready.countDown();
        }

        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c, byte[] value) {
            received(value);
        }

        @Override
        public void onCharacteristicChanged(BluetoothGatt g, BluetoothGattCharacteristic c) {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) {
                received(c.getValue());
            }
        }

        @Override
        public void onCharacteristicWrite(BluetoothGatt g, BluetoothGattCharacteristic c, int status) {
            written.release();
        }
    };

    private void received(byte[] value) {
        try {
            OutputStream out = client.getOutputStream();
            out.write(value);
            out.flush();
        } catch (IOException e) {
            close();
        }
    }

    /** Sends what the daemon writes until either side ends. */
    void carry() {
        byte[] buffer = new byte[4096];
        try {
            InputStream in = client.getInputStream();
            int n;
            while (!lost && (n = in.read(buffer)) >= 0) {
                for (int at = 0; at < n && !lost; at += chunk) {
                    if (!send(Arrays.copyOfRange(buffer, at, Math.min(n, at + chunk)))) {
                        Log.i(NeoService.TAG, address + ": a write was not answered");
                        close();
                        return;
                    }
                }
            }
        } catch (IOException e) {
            // the daemon closed its end
        }
        close();
    }

    private boolean send(byte[] piece) {
        BluetoothGatt g = gatt;
        BluetoothGattCharacteristic c = write;
        if (g == null || c == null) {
            return false;
        }
        boolean answered = (c.getProperties() & BluetoothGattCharacteristic.PROPERTY_WRITE) != 0;
        int type = answered ? BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT : BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE;
        written.drainPermits();
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (g.writeCharacteristic(c, piece, type) != BluetoothStatusCodes.SUCCESS) {
                return false;
            }
        } else {
            c.setWriteType(type);
            c.setValue(piece);
            if (!g.writeCharacteristic(c)) {
                return false;
            }
        }
        try {
            return written.tryAcquire(WRITE_SEC, TimeUnit.SECONDS) && !lost;
        } catch (InterruptedException e) {
            return false;
        }
    }

    @Override
    public void close() {
        lost = true;
        BluetoothGatt g = gatt;
        gatt = null;
        if (g != null) {
            g.disconnect();
            g.close();
        }
        BluetoothBridge.closeQuietly(client);
    }
}

package eu.oh2gba.neoaprs;

import android.Manifest;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothSocket;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.util.Log;

import java.io.Closeable;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Hands the daemon a radio's KISS byte stream over a loopback socket (neoaprs/androidbt.py speaks the
 * other end). The first line is {@code NEOAPRS1 <token> OPEN <bt://|ble:// address>}, answered OK or
 * {@code ERR <code>}, or {@code NEOAPRS1 <token> LIST}; after OK the bytes go both ways untouched.
 */
@SuppressWarnings("MissingPermission") // each use checks BLUETOOTH_CONNECT first and catches SecurityException
final class BluetoothBridge implements Closeable {
    static final UUID SERIAL_PORT = UUID.fromString("00001101-0000-1000-8000-00805F9B34FB");
    /** In a debug build this address is the pretend TNC on the machine running the emulator. */
    static final String PRETEND_ADDRESS = "00:00:00:00:00:00";
    static final String PRETEND_HOST = "10.0.2.2";
    private static final Pattern CLASSIC = Pattern.compile("(?i)^bt://([0-9A-F]{2}(?:[:-][0-9A-F]{2}){5})(?:/(\\d{1,2}))?/?$");
    private static final Pattern LOW_ENERGY = Pattern.compile("(?i)^ble://([0-9A-F]{2}(?:[:-][0-9A-F]{2}){5})(?:/([^/\\s]+))?/?$");
    private static final int MAX_LINE = 1024;
    private static final int CHUNK = 4096;
    private static final int FIRST_LINE_MS = 5000;

    private final Context context;
    private final ServerSocket server;
    private final String token;
    private volatile boolean closed = false;

    BluetoothBridge(Context context) throws IOException {
        this.context = context.getApplicationContext();
        server = new ServerSocket();
        server.bind(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0));
        byte[] random = new byte[18];
        new SecureRandom().nextBytes(random);
        StringBuilder hex = new StringBuilder();
        for (byte b : random) {
            hex.append(String.format(Locale.ROOT, "%02x", b));
        }
        token = hex.toString();
    }

    int port() {
        return server.getLocalPort();
    }

    String token() {
        return token;
    }

    void start() {
        new Thread(this::serve, "neoaprs-bridge").start();
    }

    private void serve() {
        while (!closed) {
            try {
                Socket client = server.accept();
                new Thread(() -> handle(client), "neoaprs-bridge-client").start();
            } catch (IOException e) {
                if (!closed) {
                    Log.w(NeoService.TAG, "the Bluetooth bridge stopped listening", e);
                }
                return;
            }
        }
    }

    private void handle(Socket client) {
        try {
            client.setSoTimeout(FIRST_LINE_MS); // a client that says nothing does not keep its thread
            String line = readLine(client.getInputStream());
            client.setSoTimeout(0);
            String[] words = line.split(" ", 4);
            if (words.length < 3 || !"NEOAPRS1".equals(words[0]) || !sameToken(words[1])) {
                client.close();
                return;
            }
            if ("LIST".equals(words[2])) {
                list(client);
            } else if ("OPEN".equals(words[2]) && words.length == 4) {
                open(client, words[3].trim());
            } else {
                answer(client, "ERR bad_address");
                client.close();
            }
        } catch (IOException e) {
            closeQuietly(client);
        }
    }

    private boolean sameToken(String given) {
        return MessageDigest.isEqual(given.getBytes(StandardCharsets.UTF_8), token.getBytes(StandardCharsets.UTF_8));
    }

    private static String readLine(InputStream in) throws IOException {
        StringBuilder line = new StringBuilder();
        while (line.length() < MAX_LINE) {
            int b = in.read();
            if (b < 0) {
                throw new IOException("closed before the first line ended");
            }
            if (b == '\n') {
                return line.toString().trim();
            }
            line.append((char) b);
        }
        throw new IOException("the first line does not end");
    }

    static void answer(Socket client, String line) throws IOException {
        client.getOutputStream().write((line + "\n").getBytes(StandardCharsets.UTF_8));
        client.getOutputStream().flush();
    }

    private boolean mayConnect() {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.S
                || context.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED;
    }

    private BluetoothAdapter adapter() {
        BluetoothManager manager = context.getSystemService(BluetoothManager.class);
        return manager != null ? manager.getAdapter() : null;
    }

    private void list(Socket client) throws IOException {
        BluetoothAdapter adapter = adapter();
        if (!mayConnect()) {
            answer(client, "ERR no_permission");
        } else if (adapter == null || !adapter.isEnabled()) {
            answer(client, "ERR off");
        } else {
            StringBuilder lines = new StringBuilder("OK\n");
            try {
                Set<BluetoothDevice> bonded = adapter.getBondedDevices();
                for (BluetoothDevice device : bonded) {
                    String name = device.getName();
                    lines.append(device.getAddress()).append('\t')
                            .append(name == null ? "" : name.replace('\t', ' ').replace('\n', ' ')).append('\n');
                }
            } catch (SecurityException e) {
                answer(client, "ERR no_permission");
                client.close();
                return;
            }
            lines.append('\n');
            client.getOutputStream().write(lines.toString().getBytes(StandardCharsets.UTF_8));
        }
        client.close();
    }

    private void open(Socket client, String address) throws IOException {
        Matcher classic = CLASSIC.matcher(address);
        Matcher lowEnergy = LOW_ENERGY.matcher(address);
        if (BuildConfig.PRETEND_DOOR && classic.matches() && PRETEND_ADDRESS.equals(mac(classic.group(1)))) {
            openPretend(client);
        } else if (classic.matches()) {
            openClassic(client, mac(classic.group(1)));
        } else if (lowEnergy.matches()) {
            openLowEnergy(client, mac(lowEnergy.group(1)), lowEnergy.group(2));
        } else {
            answer(client, "ERR bad_address");
            client.close();
        }
    }

    private static String mac(String address) {
        return address.replace('-', ':').toUpperCase(Locale.ROOT);
    }

    private void openPretend(Socket client) throws IOException {
        Socket tnc = new Socket();
        try {
            tnc.connect(new InetSocketAddress(PRETEND_HOST, BuildConfig.PRETEND_PORT), 10000);
        } catch (IOException e) {
            closeQuietly(tnc);
            answer(client, "ERR no_answer");
            client.close();
            return;
        }
        Log.i(NeoService.TAG, "the pretend TNC is connected");
        answer(client, "OK");
        pump(client, tnc.getInputStream(), tnc.getOutputStream(), tnc);
    }

    private void openClassic(Socket client, String address) throws IOException {
        BluetoothAdapter adapter = adapter();
        if (!mayConnect()) {
            answer(client, "ERR no_permission");
            client.close();
            return;
        }
        if (adapter == null || !adapter.isEnabled()) {
            answer(client, "ERR off");
            client.close();
            return;
        }
        BluetoothSocket radio;
        try {
            BluetoothDevice device = adapter.getRemoteDevice(address);
            if (device.getBondState() != BluetoothDevice.BOND_BONDED) {
                answer(client, "ERR not_paired");
                client.close();
                return;
            }
            try {
                adapter.cancelDiscovery(); // a search slows a connect down
            } catch (SecurityException e) {
                Log.i(NeoService.TAG, "the search for devices could not be stopped");
            }
            radio = device.createRfcommSocketToServiceRecord(SERIAL_PORT);
        } catch (SecurityException e) {
            answer(client, "ERR no_permission");
            client.close();
            return;
        } catch (IllegalArgumentException e) {
            answer(client, "ERR bad_address");
            client.close();
            return;
        }
        try {
            radio.connect();
        } catch (IOException | SecurityException e) {
            Log.i(NeoService.TAG, address + ": " + e.getMessage());
            closeQuietly(radio);
            answer(client, "ERR no_answer");
            client.close();
            return;
        }
        Log.i(NeoService.TAG, address + ": connected (serial port)");
        answer(client, "OK");
        pump(client, radio.getInputStream(), radio.getOutputStream(), radio);
    }

    private void openLowEnergy(Socket client, String address, String profile) throws IOException {
        BluetoothAdapter adapter = adapter();
        if (!mayConnect()) {
            answer(client, "ERR no_permission");
            client.close();
            return;
        }
        if (adapter == null || !adapter.isEnabled()) {
            answer(client, "ERR off");
            client.close();
            return;
        }
        BleLink link = new BleLink(context, adapter, address, profile, client);
        String refusal = link.connect();
        if (refusal != null) {
            try {
                answer(client, "ERR " + refusal);
            } finally {
                link.close();
                client.close();
            }
            return;
        }
        Log.i(NeoService.TAG, address + ": connected (Bluetooth LE)");
        answer(client, "OK");
        link.carry();
    }

    /** Copies both ways until either side ends, then closes both. */
    static void pump(Socket client, InputStream radioIn, OutputStream radioOut, Closeable radio) throws IOException {
        InputStream clientIn = client.getInputStream();
        OutputStream clientOut = client.getOutputStream();
        Thread down = new Thread(() -> {
            copy(radioIn, clientOut);
            closeQuietly(client);
            closeQuietly(radio);
        }, "neoaprs-bridge-in");
        down.start();
        copy(clientIn, radioOut);
        closeQuietly(radio);
        closeQuietly(client);
    }

    private static void copy(InputStream in, OutputStream out) {
        byte[] buffer = new byte[CHUNK];
        try {
            int n;
            while ((n = in.read(buffer)) >= 0) {
                out.write(buffer, 0, n);
                out.flush();
            }
        } catch (IOException e) {
            // one side ended: the other is closed by the caller
        }
    }

    static void closeQuietly(Closeable thing) {
        try {
            thing.close();
        } catch (IOException e) {
            // already closed
        }
    }

    @Override
    public void close() {
        closed = true;
        closeQuietly(server);
    }
}

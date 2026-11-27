package com.supercover;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.RectF;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Typeface;
import android.util.Base64;
import android.util.DisplayMetrics;

import com.facebook.react.bridge.Arguments;
import com.facebook.react.bridge.Promise;
import com.facebook.react.bridge.ReactApplicationContext;
import com.facebook.react.bridge.ReactContextBaseJavaModule;
import com.facebook.react.bridge.ReactMethod;
import com.facebook.react.bridge.ReadableMap;
import com.facebook.react.bridge.WritableArray;
import com.facebook.react.bridge.WritableMap;

import java.io.File;
import java.io.FileOutputStream;

/**
 * Draws a notebook cover (plain background shade, big title lines, two small lines)
 * at the device's page size and saves it as a PNG.
 *
 * The layout is designed on a 1920 x 2560 page (Supernote Manta) and scaled by
 * width, so the Nomad (1404 x 1872, same 3:4 shape) gets the same cover.
 */
public class SuperCoverModule extends ReactContextBaseJavaModule {
    private Typeface bold, semi;

    public SuperCoverModule(ReactApplicationContext ctx) {
        super(ctx);
    }

    @Override
    public String getName() {
        return "SuperCoverNative";
    }

    private Typeface loadFont(String base64, String name) throws Exception {
        File out = new File(getReactApplicationContext().getCacheDir(), name + ".ttf");
        if (!out.exists() || out.length() == 0) {
            byte[] bytes = Base64.decode(base64, Base64.DEFAULT);
            try (FileOutputStream fos = new FileOutputStream(out)) {
                fos.write(bytes);
            }
        }
        return Typeface.createFromFile(out);
    }

    /** Load the two bundled Jost weights. Call once before render. */
    @ReactMethod
    public void init(String boldB64, String semiB64, Promise promise) {
        try {
            if (bold == null) bold = loadFont(boldB64, "Jost-Bold");
            if (semi == null) semi = loadFont(semiB64, "Jost-SemiBold");
            promise.resolve(true);
        } catch (Exception e) {
            promise.reject("FONT_FAILED", e.getClass().getSimpleName() + ": " + e.getMessage(), e);
        }
    }

    /** Page size in pixels, portrait: {width, height}. */
    @ReactMethod
    public void pageSize(Promise promise) {
        DisplayMetrics m = getReactApplicationContext().getResources().getDisplayMetrics();
        WritableMap r = Arguments.createMap();
        r.putInt("width", Math.min(m.widthPixels, m.heightPixels));
        r.putInt("height", Math.max(m.widthPixels, m.heightPixels));
        promise.resolve(r);
    }

    @ReactMethod
    public void cacheDir(Promise promise) {
        promise.resolve(getReactApplicationContext().getCacheDir().getAbsolutePath());
    }

    @ReactMethod
    public void exists(String path, Promise promise) {
        promise.resolve(new File(path).exists());
    }

    @ReactMethod
    public void deleteFile(String path, Promise promise) {
        try {
            promise.resolve(new File(path).delete());
        } catch (Throwable e) {
            promise.resolve(false);
        }
    }

    private static Paint paint(Typeface tf, float size, float spacingPx, int colour) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.SUBPIXEL_TEXT_FLAG);
        p.setTypeface(tf);
        p.setTextSize(size);
        p.setLetterSpacing(spacingPx / size); // Android letter spacing is in ems
        p.setTextAlign(Paint.Align.CENTER);
        p.setColor(colour);
        return p;
    }

    /**
     * Draw a cover and save it as PNG.
     * spec: title1, title2, line1, line2 (strings, any may be empty); width, height (pixels);
     *       shade (0-255 grey, used when bgPath is empty); bgPath (picture to fill the page);
     *       text ("white" | "black"); label ("none" | "band" | "box").
     * Layout is designed on 1920 x 2560 and scaled by width; it matches tools/shades_preview.py.
     */
    @ReactMethod
    public void render(ReadableMap spec, String outPath, Promise promise) {
        try {
            if (bold == null || semi == null) throw new IllegalStateException("fonts not loaded");
            int w = spec.getInt("width"), h = spec.getInt("height");
            String t1 = spec.getString("title1"), t2 = spec.getString("title2");
            String l1 = spec.getString("line1"), l2 = spec.getString("line2");
            String bgPath = spec.hasKey("bgPath") ? spec.getString("bgPath") : "";
            boolean white = !"black".equals(spec.getString("text"));
            String label = spec.getString("label");
            int fg = white ? Color.WHITE : Color.BLACK;
            // band/box colour and frame: chosen by the user (older callers: opposite of the letters, box framed)
            int ground = spec.hasKey("ground") ? ("white".equals(spec.getString("ground")) ? Color.WHITE : Color.BLACK) : (white ? Color.BLACK : Color.WHITE);
            boolean frame = spec.hasKey("frame") ? spec.getBoolean("frame") : "box".equals(label);
            float k = w / 1920f;
            float maxW = 1640 * k;

            Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            Canvas c = new Canvas(bmp);
            if (bgPath != null && !bgPath.isEmpty()) {
                c.drawColor(Color.WHITE);
                Bitmap bg = BitmapFactory.decodeFile(stripScheme(bgPath));
                if (bg == null) throw new IllegalStateException("cannot read background " + bgPath);
                // cover the page, keeping the picture's shape (crop the overflow, centred)
                float sc = Math.max(w / (float) bg.getWidth(), h / (float) bg.getHeight());
                float dw = bg.getWidth() * sc, dh = bg.getHeight() * sc;
                Paint fp = new Paint(Paint.FILTER_BITMAP_FLAG | Paint.ANTI_ALIAS_FLAG);
                c.drawBitmap(bg, null, new RectF((w - dw) / 2, (h - dh) / 2, (w + dw) / 2, (h + dh) / 2), fp);
                bg.recycle();
            } else {
                int shade = spec.getInt("shade");
                c.drawColor(Color.rgb(shade, shade, shade));
            }

            Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
            if ("band".equals(label)) {
                fill.setColor(ground);
                c.drawRect(0, 390 * k, w, 1450 * k, fill);
                if (frame) {
                    // a thick and a thin rule along the top and bottom edges
                    fill.setColor(fg);
                    c.drawRect(0, 402 * k, w, 410 * k, fill);
                    c.drawRect(0, 424 * k, w, 427 * k, fill);
                    c.drawRect(0, 1413 * k, w, 1416 * k, fill);
                    c.drawRect(0, 1430 * k, w, 1438 * k, fill);
                }
            } else if ("box".equals(label)) {
                fill.setColor(ground);
                c.drawRect(200 * k, 370 * k, 1720 * k, 1470 * k, fill);
                if (frame) {
                    Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
                    line.setStyle(Paint.Style.STROKE);
                    line.setColor(fg);
                    line.setStrokeWidth(8 * k);
                    c.drawRect(204 * k, 374 * k, 1716 * k, 1466 * k, line);
                    line.setStrokeWidth(3 * k);
                    c.drawRect(223.5f * k, 393.5f * k, 1696.5f * k, 1446.5f * k, line);
                }
                maxW = 1380 * k;
            }

            // Big title: both lines share one size, shrunk together to fit the widest.
            float size = 270 * k, spacing = 80 * k;
            Paint big = paint(bold, size, spacing, fg);
            float widest = Math.max(big.measureText(t1), big.measureText(t2));
            if (widest > maxW) {
                float s = maxW / widest;
                big = paint(bold, size * s, spacing * s, fg);
            }
            if (!t1.isEmpty() && !t2.isEmpty()) {
                c.drawText(t1, w / 2f, 700 * k, big);
                c.drawText(t2, w / 2f, 1000 * k, big);
            } else if (!t1.isEmpty() || !t2.isEmpty()) {
                c.drawText(t1.isEmpty() ? t2 : t1, w / 2f, 850 * k, big);
            }

            // Small lines: each shrinks on its own if it is too long.
            String[] small = {l1, l2};
            float[] ys = {1225 * k, 1330 * k};
            for (int i = 0; i < 2; i++) {
                if (small[i].isEmpty()) continue;
                Paint p = paint(semi, 70 * k, 6 * k, fg);
                float lw = p.measureText(small[i]);
                if (lw > maxW) p = paint(semi, 70 * k * maxW / lw, 6 * k * maxW / lw, fg);
                c.drawText(small[i], w / 2f, ys[i], p);
            }

            File out = new File(stripScheme(outPath));
            File dir = out.getParentFile();
            if (dir != null && !dir.exists() && !dir.mkdirs()) throw new IllegalStateException("cannot make folder " + dir);
            // Replacing: delete the old file first so the new one is a new file. The tablet keeps
            // its own copy of a template or cover under the file's id, and a file written over in
            // place keeps its id, so the tablet would go on showing the old picture. Deleting needs
            // FILE:DELETE; without it the file is written over in place.
            boolean fresh = true;
            if (out.exists()) {
                try {
                    fresh = out.delete();
                } catch (SecurityException e) {
                    fresh = false;
                }
            }
            try (FileOutputStream fos = new FileOutputStream(out, false)) {
                bmp.compress(Bitmap.CompressFormat.PNG, 100, fos);
                fos.getFD().sync();
            }
            bmp.recycle();
            WritableMap res = Arguments.createMap();
            res.putString("path", out.getPath());
            res.putBoolean("fresh", fresh);
            promise.resolve(res);
        } catch (Throwable e) {
            promise.reject("RENDER_FAILED", e.getClass().getSimpleName() + ": " + e.getMessage(), e);
        }
    }

    private static String stripScheme(String p) {
        return p.startsWith("file://") ? p.substring(7) : p;
    }

    /** Sub-folders of a folder (names only, sorted, hidden ones left out). */
    @ReactMethod
    public void listFolders(String path, Promise promise) {
        WritableArray out = Arguments.createArray();
        File[] fs = new File(path).listFiles();
        if (fs != null) {
            java.util.List<String> names = new java.util.ArrayList<>();
            for (File f : fs) if (f.isDirectory() && !f.getName().startsWith(".")) names.add(f.getName());
            java.util.Collections.sort(names, String.CASE_INSENSITIVE_ORDER);
            for (String n : names) out.pushString(n);
        }
        promise.resolve(out);
    }

    /** Picture files (png/jpg/jpeg/webp) in a folder, full paths, sorted. */
    @ReactMethod
    public void listImages(String path, Promise promise) {
        WritableArray out = Arguments.createArray();
        File[] fs = new File(path).listFiles();
        if (fs != null) {
            java.util.List<String> names = new java.util.ArrayList<>();
            for (File f : fs) {
                String n = f.getName().toLowerCase(java.util.Locale.ROOT);
                if (f.isFile() && !n.startsWith(".") && (n.endsWith(".png") || n.endsWith(".jpg") || n.endsWith(".jpeg") || n.endsWith(".webp")))
                    names.add(f.getAbsolutePath());
            }
            java.util.Collections.sort(names, String.CASE_INSENSITIVE_ORDER);
            for (String n : names) out.pushString(n);
        }
        promise.resolve(out);
    }

    @ReactMethod
    public void makeFolder(String path, Promise promise) {
        File f = new File(path);
        promise.resolve(f.isDirectory() || f.mkdirs());
    }

    @ReactMethod
    public void readText(String path, Promise promise) {
        try {
            File f = new File(path);
            if (!f.exists()) { promise.resolve(null); return; }
            byte[] b = new byte[(int) f.length()];
            try (java.io.FileInputStream in = new java.io.FileInputStream(f)) {
                int off = 0;
                while (off < b.length) { int r = in.read(b, off, b.length - off); if (r < 0) break; off += r; }
            }
            promise.resolve(new String(b, java.nio.charset.StandardCharsets.UTF_8));
        } catch (Throwable e) {
            promise.reject("READ_FAILED", e.getClass().getSimpleName() + ": " + e.getMessage(), e);
        }
    }

    @ReactMethod
    public void writeText(String path, String text, Promise promise) {
        try {
            File f = new File(path);
            File dir = f.getParentFile();
            if (dir != null && !dir.exists()) dir.mkdirs();
            // written straight to the file: plugins may not delete or rename files
            try (FileOutputStream fos = new FileOutputStream(f, false)) {
                fos.write(text.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            }
            promise.resolve(true);
        } catch (Throwable e) {
            promise.reject("WRITE_FAILED", e.getClass().getSimpleName() + ": " + e.getMessage(), e);
        }
    }
}

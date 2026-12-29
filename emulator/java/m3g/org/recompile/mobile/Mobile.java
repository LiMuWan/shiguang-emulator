// SPDX-License-Identifier: GPL-3.0-or-later
// K21 adapter for the FreeJ2ME+ rasterizer, 2026-12-29.
package org.recompile.mobile;

import java.io.InputStream;
import org.microemu.MIDletBridge;

/** Only the parts used by the M3G sources. No platform, network or file access. */
public final class Mobile {
    private Mobile() {}

    public static final boolean m3gDisableFog = false, halfResM3GRaster = false,
            M3GRenderUntexturedPolygons = true;
    // The upstream value 1 lets the MIDlet choose its own rendering hints.
    public static final int m3gAntiAliasingMode = 1, m3gPerspectiveCorrectionMode = 1,
            m3gMipmapMode = 1, m3gBilinearFilterMode = 1, m3gDitheringMode = 1,
            m3gPerspCorrSubFactor = 0;
    public static final int LOG_DEBUG = 0, LOG_WARNING = 1, LOG_ERROR = 2;

    public static void log(int level, String message) {
        if (level >= LOG_WARNING) System.err.println(message);
    }

    // No desktop object inspector. Assets live only as long as the game needs them.
    public static void addM3GImageReference(Object ignored) {}
    public static void addM3GObjectReference(Object ignored) {}

    public static InputStream getMIDletResourceAsStream(String path) {
        if (!path.startsWith("/") || path.contains(":") || path.indexOf('\\') >= 0
                || path.contains("/../") || path.startsWith("//")) return null;
        return MIDletBridge.getCurrentMIDlet().getClass().getResourceAsStream(path);
    }
}

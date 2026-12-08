package me.sorihiko.dango.legacy;

import net.minecraft.client.gui.FontRenderer;

import java.lang.reflect.Method;

/**
 * 绕过 FontRenderer.getCharWidth(char) 的 private 访问限制。
 *
 * 1.8.9 里该方法签名是 `private int getCharWidth(char)`，
 * 但 DangoMusic 的 LegacyText 直接 invokevirtual 调用，运行期抛 IllegalAccessError。
 * 这里用反射 + setAccessible 取到它；拿不到则用 getStringWidth 兜底。
 *
 * 返回 int，与原方法保持一致，调用方（pixelCharWidth）之后沿用原有的 i2f。
 */
public final class LegacyTextPatch {

    private static Method mCharWidth;
    private static boolean lookupDone = false;

    private LegacyTextPatch() {
    }

    public static int charWidth(FontRenderer fr, char c) {
        if (fr == null) return 0;
        if (!lookupDone) {
            lookupDone = true;
            try {
                Method m = FontRenderer.class.getDeclaredMethod("getCharWidth", char.class);
                m.setAccessible(true);
                mCharWidth = m;
            } catch (Throwable t) {
                mCharWidth = null;
            }
        }
        if (mCharWidth != null) {
            try {
                Object v = mCharWidth.invoke(fr, Character.valueOf(c));
                if (v instanceof Integer) return ((Integer) v).intValue();
            } catch (Throwable ignored) {
            }
        }
        try {
            return fr.getStringWidth(String.valueOf(c));
        } catch (Throwable t) {
            return 0;
        }
    }
}

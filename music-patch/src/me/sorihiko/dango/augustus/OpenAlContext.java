package me.sorihiko.dango.augustus;

import java.lang.reflect.Method;

/**
 * 只读地检查游戏的 OpenAL 环境是否可用。
 *
 * 同样用反射读 alcGetCurrentContext()：FCL/Krypton 跑的是 LWJGL 3.3.6 + LWJGLX 兼容层，
 * 返回类型可能是 long 也可能是 ALCcontext，编译期绑定会踩 NoSuchMethodError。
 *
 * 本类**不会**创建或切换环境。
 */
public final class OpenAlContext {

    public static final OpenAlContext INSTANCE = new OpenAlContext();

    private static volatile boolean failed = false;
    private static Method mGetContext;
    private static boolean  lookupFailed = false;

    private OpenAlContext() {
    }

    /** 游戏声音环境可用则返回 true（与原 Kotlin 版同名同签名） */
    public synchronized boolean ensureCurrent() {
        if (failed) return false;
        Object ctx = readCurrent();
        if (ctx == null) {
            failed = true;
            return false;
        }
        return true;
    }

    /** 游戏重启声音系统后重置 */
    public static void reset() {
        failed = false;
    }

    /** 当前环境标识；不可用返回 null */
    public static Object currentContext() {
        return readCurrent();
    }

    private static Object readCurrent() {
        if (lookupFailed) return null;
        try {
            if (mGetContext == null) {
                Class<?> alc10 = Class.forName("org.lwjgl.openal.ALC10");
                mGetContext = alc10.getMethod("alcGetCurrentContext");
            }
            Object v = mGetContext.invoke(null);
            if (v == null) return null;
            if (v instanceof Long) {
                return (((Long) v).longValue() == 0L) ? null : v;
            }
            return v;
        } catch (ClassNotFoundException e) {
            lookupFailed = true;
            return null;
        } catch (NoSuchMethodException e) {
            lookupFailed = true;
            return null;
        } catch (Throwable t) {
            return null;
        }
    }
}

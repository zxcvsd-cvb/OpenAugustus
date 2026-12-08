package me.sorihiko.dango.augustus;

import me.sorihiko.dango.music.AudioOutput;
import org.lwjgl.openal.AL10;
import org.lwjgl.openal.AL11;

import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.ArrayDeque;

/**
 * 用游戏自己的 OpenAL 放歌。
 *
 * 【为什么用反射读当前环境】
 * FCL / Krypton 环境实际跑的是 LWJGL 3.3.6（日志：LWJGL Version: 3.3.6-snapshot），
 * 通过 LWJGLX 兼容层提供 org.lwjgl.openal.* 这些 LWJGL2 风格的类。
 * 但兼容层里 alcGetCurrentContext 的**返回类型可能与 LWJGL2 官方不同**
 * （LWJGL3 原生版返回 long，LWJGL2 与 LWJGLX 返回 ALCcontext 对象）。
 * 编译期一旦绑定错签名就会 NoSuchMethodError，所以这里统一用反射取值。
 *
 * 【绝不切换环境】只读当前环境，建自己的音源和缓冲，不调用 alcMakeContextCurrent。
 */
public final class OpenAlAudioOutput implements AudioOutput {

    public static final int BUFFER_COUNT = 4;
    public static final double SECONDS_PER_BUFFER = 0.25d;

    private static final int BUFFERS = 5;

    /** 反射缓存 */
    private static Method M_GET_CONTEXT;
    private static boolean  CONTEXT_LOOKUP_FAILED = false;

    /** 当前环境标识（Object 或 Long 都装得下） */
    private final Object context;

    private final int sampleRate;
    private final int channels;
    private final int format;
    private final int frameBytes;
    private final int chunkBytes;
    private final Object lock = new Object();

    private int source;
    private final ArrayDeque<Integer> freeBuffers = new ArrayDeque<Integer>();
    private final ArrayDeque<Integer> queuedFrames = new ArrayDeque<Integer>();
    private int createdBuffers = 0;
    private long playedFrames = 0L;

    private final ByteBuffer pending;

    private volatile boolean running = false;
    private volatile boolean closed = false;
    private long lastPositionMicros = 0L;

    public OpenAlAudioOutput(int sampleRate, int channels) {
        if (sampleRate <= 0 || channels <= 0) {
            throw new IllegalArgumentException("bad audio format: " + sampleRate + "Hz/" + channels + "ch");
        }
        Object ctx = currentContext();
        if (ctx == null) {
            throw new IllegalStateException("no OpenAL context (game sound system not ready)");
        }
        this.context = ctx;
        this.sampleRate = sampleRate;
        this.channels = channels;
        this.format = (channels >= 2) ? AL10.AL_FORMAT_STEREO16 : AL10.AL_FORMAT_MONO16;
        this.frameBytes = 2 * Math.max(1, Math.min(2, channels));
        this.chunkBytes = Math.max(sampleRate / 20, 256) * frameBytes;
        this.pending = ByteBuffer.allocateDirect(chunkBytes).order(ByteOrder.nativeOrder());

        AL10.alGetError();
        this.source = AL10.alGenSources();
        if (AL10.alGetError() != AL10.AL_NO_ERROR) {
            throw new IllegalStateException("OpenAL source unavailable");
        }
        AL10.alSourcei(source, AL10.AL_SOURCE_RELATIVE, AL10.AL_TRUE);
        AL10.alSource3f(source, AL10.AL_POSITION, 0f, 0f, 0f);
        AL10.alSourcef(source, AL10.AL_ROLLOFF_FACTOR, 0f);
    }

    /** 用反射读 alcGetCurrentContext()，兼容 long / ALCcontext 两种返回类型 */
    private static Object currentContext() {
        if (CONTEXT_LOOKUP_FAILED) return null;
        try {
            if (M_GET_CONTEXT == null) {
                Class<?> alc10 = Class.forName("org.lwjgl.openal.ALC10");
                M_GET_CONTEXT = alc10.getMethod("alcGetCurrentContext");
            }
            Object v = M_GET_CONTEXT.invoke(null);
            if (v == null) return null;
            if (v instanceof Long) {
                long l = ((Long) v).longValue();
                return (l == 0L) ? null : v;   // LWJGL3: 0 表示没有环境
            }
            return v;                          // LWJGL2/LWJGLX: ALCcontext 对象
        } catch (ClassNotFoundException e) {
            CONTEXT_LOOKUP_FAILED = true;
            return null;
        } catch (NoSuchMethodException e) {
            CONTEXT_LOOKUP_FAILED = true;
            return null;
        } catch (Throwable t) {
            return null;
        }
    }

    private boolean alive() {
        Object now = currentContext();
        if (now == null) return false;
        if (context instanceof Long && now instanceof Long) {
            return ((Long) context).longValue() == ((Long) now).longValue();
        }
        return now == context;
    }

    @Override
    public long getPositionMicros() {
        synchronized (lock) {
            if (closed) return 0L;
            if (!alive()) return lastPositionMicros;
            try {
                long offset = AL10.alGetSourcei(source, AL11.AL_SAMPLE_OFFSET);
                long v = (playedFrames + offset) * 1000000L / sampleRate;
                lastPositionMicros = v;
                return v;
            } catch (Throwable t) {
                return lastPositionMicros;
            }
        }
    }

    @Override
    public boolean getLost() {
        return !closed && !alive();
    }

    @Override
    public boolean isRunning() {
        return running;
    }

    @Override
    public void start() {
        synchronized (lock) {
            running = true;
            if (!closed && alive() && !queuedFrames.isEmpty()) {
                AL10.alSourcePlay(source);
            }
        }
    }

    @Override
    public void stop() {
        synchronized (lock) {
            running = false;
            if (!closed && alive()) {
                AL10.alSourcePause(source);
            }
        }
    }

    @Override
    public void write(byte[] data, int offset, int length) {
        int off = offset;
        int left = length - length % frameBytes;
        while (left > 0) {
            if (closed) return;
            int n = Math.min(left, pending.remaining());
            pending.put(data, off, n);
            off += n;
            left -= n;
            if (!pending.hasRemaining()) submit();
        }
    }

    private void submit() {
        Integer buffer = takeBuffer();
        if (buffer == null) return;
        synchronized (lock) {
            if (closed) return;
            checkContext();
            pending.flip();
            int frames = pending.remaining() / frameBytes;
            AL10.alBufferData(buffer.intValue(), format, pending, sampleRate);
            pending.clear();
            AL10.alSourceQueueBuffers(source, buffer.intValue());
            queuedFrames.addLast(Integer.valueOf(frames));
            if (running && AL10.alGetSourcei(source, AL10.AL_SOURCE_STATE) != AL10.AL_PLAYING) {
                AL10.alSourcePlay(source);
            }
            if (AL10.alGetError() != AL10.AL_NO_ERROR) {
                throw new IllegalStateException("OpenAL playback error");
            }
        }
    }

    private Integer takeBuffer() {
        while (true) {
            synchronized (lock) {
                if (closed) return null;
                checkContext();
                reclaim();
                Integer free = freeBuffers.pollFirst();
                if (free != null) return free;
                if (createdBuffers < BUFFERS) {
                    createdBuffers++;
                    return Integer.valueOf(AL10.alGenBuffers());
                }
            }
            try { Thread.sleep(5); } catch (InterruptedException e) { Thread.currentThread().interrupt(); return null; }
        }
    }

    private void reclaim() {
        int done = AL10.alGetSourcei(source, AL10.AL_BUFFERS_PROCESSED);
        while (done-- > 0) {
            freeBuffers.addLast(Integer.valueOf(AL10.alSourceUnqueueBuffers(source)));
            Integer f = queuedFrames.pollFirst();
            playedFrames += (f == null) ? 0 : f.intValue();
        }
    }

    private void checkContext() {
        if (!alive()) throw new IllegalStateException("Game audio was restarted");
    }

    @Override
    public void drain() {
        if (pending.position() > 0) submit();
        while (true) {
            synchronized (lock) {
                if (closed) return;
                checkContext();
                reclaim();
                if (queuedFrames.isEmpty()) return;
                if (running && AL10.alGetSourcei(source, AL10.AL_SOURCE_STATE) != AL10.AL_PLAYING) {
                    AL10.alSourcePlay(source);
                }
            }
            try { Thread.sleep(10); } catch (InterruptedException e) { Thread.currentThread().interrupt(); return; }
        }
    }

    @Override
    public void flush() {
        synchronized (lock) {
            if (closed) return;
            pending.clear();
            if (!alive()) return;
            AL10.alSourceStop(source);
            reclaim();
        }
    }

    @Override
    public void close() {
        synchronized (lock) {
            if (closed) return;
            closed = true;
            running = false;
            try {
                if (alive()) {
                    AL10.alSourceStop(source);
                    reclaim();
                    AL10.alSourcei(source, AL10.AL_BUFFER, 0);
                    AL10.alDeleteSources(source);
                    for (Integer b : freeBuffers) AL10.alDeleteBuffers(b.intValue());
                    freeBuffers.clear();
                    AL10.alGetError();
                }
            } catch (Throwable ignored) {
            }
        }
    }

    @Override
    public void setVolume(float volume) {
        float v = Float.isNaN(volume) ? 0f : Math.max(0f, Math.min(1f, volume));
        synchronized (lock) {
            if (!closed && alive()) {
                AL10.alSourcef(source, AL10.AL_GAIN, v);
            }
        }
    }
}

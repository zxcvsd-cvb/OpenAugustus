package net.augustus.utils.audio;

import net.augustus.Augustus;
import net.augustus.utils.file.ClientFileUtil;
import javax.sound.sampled.AudioFormat;
import javax.sound.sampled.AudioInputStream;
import javax.sound.sampled.AudioSystem;
import javax.sound.sampled.Clip;
import javax.sound.sampled.FloatControl;
import java.io.BufferedInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;

/**
 * Non-JavaFX audio player replacement (pure JDK 8 Java Sound).
 * Keeps the exact same public API surface used by the client so all
 * call sites compile and behave the same, minus JavaFX.
 */
public class JavaFxAudioPlayer {
   private Clip clip = null;
   private int cycleCount = 1;
   private boolean loopForever = false;

   public void playResource(String str, boolean flag) {
      if (str.startsWith("assets/augustus/")) {
         str = str.replace("assets/augustus/", "");
      }

      String[] strings = str.split("/");
      StringBuilder sb = new StringBuilder(Augustus.getInstance().getName().toLowerCase() + "/temp/musicplayer/");

      for (int i = 0; i < strings.length - 1; i++) {
         sb.append(strings[i]);
      }

      String str2 = "assets/augustus/" + str;
      String str3 = sb.toString();
      ClientFileUtil.extractResource(str2, str3, flag);
      this.playFile(ClientFileUtil.WORKING_DIR + sb + "/" + strings[strings.length - 1]);
   }

   public void stop() {
      try {
         Clip c = this.clip;
         if (c != null) {
            c.stop();
            c.setFramePosition(0);
            c.close();
         }
      } catch (Throwable e) {
         System.err.println("Failed to stop music player");
      }
      this.clip = null;
   }

   public void playResource(String str) {
      boolean flag = false;
      this.playResource(str, flag);
   }

   public boolean isPlaying() {
      Clip c = this.clip;
      return c != null && c.isActive();
   }

   public void playFile(String str) {
      this.stop();
      this.clip = this.createClip(str);
      if (this.clip != null) {
         try {
            if (this.loopForever) {
               this.clip.loop(Clip.LOOP_CONTINUOUSLY);
            } else {
               this.clip.loop(Math.max(0, this.cycleCount - 1));
            }
            this.clip.start();
         } catch (Throwable e) {
            System.err.println("Failed to play audio: " + str);
         }
      }
   }

   public void setCycleCount(int n) {
      this.cycleCount = n;
   }

   public void setVolume(double d) {
      try {
         Clip c = this.clip;
         if (c != null && c.isOpen()) {
            if (c.isControlSupported(FloatControl.Type.MASTER_GAIN)) {
               FloatControl fc = (FloatControl) c.getControl(FloatControl.Type.MASTER_GAIN);
               float f = (float) d;
               if (f <= 0.0F) {
                  fc.setValue(fc.getMinimum());
               } else {
                  float db = (float) (Math.log10(f) * 20.0F);
                  fc.setValue(Math.max(fc.getMinimum(), Math.min(fc.getMaximum(), db)));
               }
            }
         }
      } catch (Throwable e) {
         System.err.println("Failed to set volume");
      }
   }

   private Clip createClip(String path) {
      try {
         File file = new File(path);
         if (!file.exists()) {
            System.err.println("Audio file not found: " + path);
            return null;
         }
         InputStream in = new BufferedInputStream(new FileInputStream(file));
         AudioInputStream ais = AudioSystem.getAudioInputStream(in);
         AudioFormat baseFormat = ais.getFormat();
         AudioFormat decoded = new AudioFormat(
            AudioFormat.Encoding.PCM_SIGNED,
            baseFormat.getSampleRate(),
            16,
            baseFormat.getChannels(),
            baseFormat.getChannels() * 2,
            baseFormat.getSampleRate(),
            false
         );
         AudioInputStream decodedAis = AudioSystem.getAudioInputStream(decoded, ais);
         Clip c = AudioSystem.getClip();
         c.open(decodedAis);
         return c;
      } catch (Throwable e) {
         System.err.println("Failed to open audio: " + path);
         return null;
      }
   }
}
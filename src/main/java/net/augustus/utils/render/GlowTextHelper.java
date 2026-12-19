package net.augustus.utils.render;

import net.augustus.font.DynamicFontUtil;
import net.minecraft.client.gui.FontRenderer;

/**
 * ArrayList 字体发光的绘制助手。
 *
 * <p>原理：对同一字符串在周边半径内多次偏移重绘（alpha 随距离衰减），
 * 最后一次以原色实绘，从而形成柔和的光晕。</p>
 *
 * <p>本类在定制版中由 ASM 注入 ArrayList 调用，原版源码中不存在此类。</p>
 */
public class GlowTextHelper {

   /**
    * 用 Minecraft 原版 FontRenderer 绘制带光晕的字符串。
    *
    * @param fontRenderer 原版字体渲染器
    * @param text         要绘制的文字
    * @param x            横坐标
    * @param y            纵坐标
    * @param color        主色（ARGB）
    * @param shadow       是否带阴影
    * @param radius       光晕半径（像素）
    * @param strength     光晕强度，0-255
    */
   public static void drawWithGlow(FontRenderer fontRenderer, String text, float x, float y,
                                   int color, boolean shadow, int radius, int strength) {
      if (fontRenderer == null || text == null || text.isEmpty()) {
         return;
      }
      if (radius > 0 && strength > 0) {
         int rgb = color & 0xFFFFFF;
         for (int r = radius; r >= 1; r--) {
            int alpha = (int) ((float) strength * (float) (radius - r + 1) / (float) (radius * radius));
            if (alpha <= 0) {
               alpha = 1;
            }
            if (alpha > 255) {
               alpha = 255;
            }
            int glowColor = (alpha << 24) | rgb;
            for (int dx = -r; dx <= r; dx++) {
               for (int dy = -r; dy <= r; dy++) {
                  if (dx == 0 && dy == 0) {
                     continue;
                  }
                  if (dx * dx + dy * dy > r * r) {
                     continue;
                  }
                  fontRenderer.drawString(text, x + (float) dx, y + (float) dy, glowColor, false);
               }
            }
         }
      }
      fontRenderer.drawString(text, x, y, color, shadow);
   }

   /**
    * 用自定义 DynamicFontUtil 绘制带光晕的字符串。
    */
   public static void drawWithGlow(DynamicFontUtil font, String text, double x, double y,
                                   int color, boolean shadow, int radius, int strength) {
      if (font == null || text == null || text.isEmpty()) {
         return;
      }
      if (radius > 0 && strength > 0) {
         int rgb = color & 0xFFFFFF;
         for (int r = radius; r >= 1; r--) {
            int alpha = (int) ((float) strength * (float) (radius - r + 1) / (float) (radius * radius));
            if (alpha <= 0) {
               alpha = 1;
            }
            if (alpha > 255) {
               alpha = 255;
            }
            int glowColor = (alpha << 24) | rgb;
            for (int dx = -r; dx <= r; dx++) {
               for (int dy = -r; dy <= r; dy++) {
                  if (dx == 0 && dy == 0) {
                     continue;
                  }
                  if (dx * dx + dy * dy > r * r) {
                     continue;
                  }
                  font.drawString(text, x + (double) dx, y + (double) dy, glowColor, false);
               }
            }
         }
      }
      font.drawString(text, x, y, color, shadow);
   }

   /**
    * 只绘制光晕，不绘制主文字（供需要自行控制主文字绘制时机的调用方使用）。
    */
   public static void drawGlowOnly(DynamicFontUtil font, String text, double x, double y,
                                   int color, int radius, int strength) {
      if (font == null || text == null || text.isEmpty()) {
         return;
      }
      if (radius > 0 && strength > 0) {
         int rgb = color & 0xFFFFFF;
         for (int r = radius; r >= 1; r--) {
            int alpha = (int) ((float) strength * (float) (radius - r + 1) / (float) (radius * radius));
            if (alpha <= 0) {
               alpha = 1;
            }
            if (alpha > 255) {
               alpha = 255;
            }
            int glowColor = (alpha << 24) | rgb;
            for (int dx = -r; dx <= r; dx++) {
               for (int dy = -r; dy <= r; dy++) {
                  if (dx == 0 && dy == 0) {
                     continue;
                  }
                  if (dx * dx + dy * dy > r * r) {
                     continue;
                  }
                  font.drawString(text, x + (double) dx, y + (double) dy, glowColor, false);
               }
            }
         }
      }
   }
}

package net.augustus.modules.misc;

import java.awt.FileDialog;
import java.io.File;
import java.io.FileFilter;
import java.util.Arrays;
import java.util.Comparator;
import net.augustus.utils.ChatUtil;
import net.augustus.utils.file.ClientPaths;

/**
 * RotationRenderer 的 FileDialog 兼容层（新增）。
 *
 * <p>Android / caciocavallo 下 {@code new FileDialog().setVisible(true)}
 * 会直接 NPE（没有本地窗口系统），导致点击 RotationRenderer 就崩溃。
 * 本类通过 ASM 字节码注入，把 FileDialog 的 setVisible / getDirectory /
 * getFile 三个调用替换成这里的静态方法：从 {@code augustus/rotation/}
 * 目录挑最新的录制文件返回。</p>
 */
public class RotationRendererHook {

   private static boolean resolved;
   private static String cachedDir;
   private static String cachedName;

   /** 替换 FileDialog.setVisible(boolean) */
   public static void noop(FileDialog dialog, boolean visible) {
      resolve();
   }

   /** 替换 FileDialog.getDirectory() */
   public static String getLatestDir(FileDialog dialog) {
      resolve();
      return cachedDir == null ? "" : cachedDir;
   }

   /** 替换 FileDialog.getFile() */
   public static String getLatestName(FileDialog dialog) {
      resolve();
      return cachedName == null ? "" : cachedName;
   }

   /** 扫描 rotation 目录，挑最新的录制文件并缓存。只做一次。 */
   public static void resolve() {
      if (resolved) {
         return;
      }
      resolved = true;
      try {
         String dirPath = ClientPaths.CLIENT_DIR + File.separator + "rotation";
         File dir = new File(dirPath);
         if (!dir.isDirectory()) {
            report("§cRotationRenderer: 目录不存在");
            cachedDir = dirPath + File.separator;
            cachedName = "";
            return;
         }
         File[] files = dir.listFiles(new FileFilter() {
            public boolean accept(File file) {
               return file.isFile() && !file.getName().startsWith(".");
            }
         });
         if (files == null || files.length == 0) {
            report("§cRotationRenderer: 没有有效的录制文件");
            cachedDir = dirPath + File.separator;
            cachedName = "";
            return;
         }
         Arrays.sort(files, new Comparator() {
            public int compare(Object a, Object b) {
               return Long.compare(((File) b).lastModified(), ((File) a).lastModified());
            }
         });
         File latest = files[0];
         cachedDir = dirPath + File.separator;
         cachedName = latest.getName();
         report("§a载入 " + latest.getName() + " §7(" + (latest.length() / 1024L) + " KB)");
      } catch (Throwable t) {
         report("§cRotationRenderer 失败: " + t);
         cachedDir = "";
         cachedName = "";
      }
   }

   private static void report(String message) {
      try {
         System.out.println("[Augustus] RotationRenderer: " + message);
         ChatUtil.sendChat3("§7[§bAugustus§7] " + message);
      } catch (Throwable ignored) {
      }
   }
}

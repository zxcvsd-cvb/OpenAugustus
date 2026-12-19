package net.augustus.modules.misc;

import java.io.File;
import java.util.List;
import net.augustus.utils.ChatUtil;
import net.augustus.utils.file.ClientPaths;
import net.minecraft.client.Minecraft;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityLivingBase;
import net.minecraft.entity.player.EntityPlayer;

/**
 * RotationRecorder 启用时的一次性诊断输出（新增）。
 *
 * <p>用于排查“为什么录不到数据”：把 rotation 目录状态、
 * 世界里加载的生物/玩家实体、玩家自身坐标都打到聊天栏，
 * 方便确认 findTargetEntity 到底有没有目标可找。</p>
 */
public class RotationRecorderDiag {

   public static void run() {
      Minecraft mc = Minecraft.getMinecraft();
      StringBuilder sb = new StringBuilder();
      sb.append("§7===== RotationRecorder 诊断 =====");
      if (mc.theWorld == null) {
         send("§c不在世界中");
         return;
      }
      if (mc.thePlayer == null) {
         send("§cthePlayer 为 null");
         return;
      }

      String dirPath = ClientPaths.CLIENT_DIR + File.separator + "rotation";
      File dir = new File(dirPath);
      send("§7目录: §f" + dirPath);
      send("§7存在: §f" + dir.isDirectory());

      if (dir.isDirectory()) {
         File[] files = dir.listFiles();
         send("§7文件数: §f" + (files == null ? 0 : files.length));
         if (files != null) {
            for (int i = 0; i < Math.min(files.length, 5); i++) {
               send("  §8" + files[i].getName() + " §7(" + files[i].length() + " B)");
            }
         }
      }

      List loaded = mc.theWorld.loadedEntityList;
      send("§7加载实体: §f" + loaded.size());
      int players = 0;
      int living = 0;
      double px = mc.thePlayer.posX;
      double py = mc.thePlayer.posY;
      double pz = mc.thePlayer.posZ;

      for (Object obj : loaded) {
         Entity entity = (Entity)obj;
         if (!(entity instanceof EntityLivingBase)) {
            continue;
         }
         living++;
         if (entity == mc.thePlayer) {
            continue;
         }
         double dist = mc.thePlayer.getDistanceToEntity(entity);
         boolean isPlayer = entity instanceof EntityPlayer;
         if (isPlayer) {
            players++;
         }
         String label = isPlayer ? "§aPlayer" : ("§e" + entity.getClass().getSimpleName());
         send("  " + label + " §7dist=§f" + String.format("%.1f", dist)
              + " §7hurt=§f" + ((EntityLivingBase)entity).hurtTime
              + " §7invis=§f" + entity.isInvisible()
              + " §7dead=§f" + ((EntityLivingBase)entity).isDead);
      }

      send("§7生物实体: §f" + living + " §7其中玩家: §f" + players);
      send("§7玩家坐标: §f" + String.format("%.1f, %.1f, %.1f", px, py, pz));
      send("§7===== 结束 =====");
   }

   private static void send(String message) {
      try {
         ChatUtil.sendChat3("§7[§bAugustus§7] " + message);
      } catch (Throwable ignored) {
      }
   }
}

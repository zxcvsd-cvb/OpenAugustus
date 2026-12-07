package net.augustus.utils.combat;

import net.augustus.viaversion.ViaAugustus;
import com.viaversion.viaversion.api.protocol.version.ProtocolVersion;

/**
 * 1.9+ 剑格挡状态追踪器。
 *
 * 背景：
 *   Minecraft 1.9 移除了「持剑右键格挡」机制，改成盾牌。因此在 1.9+ 协议下：
 *     - ItemStack.useItemRightClick 对剑不再返回 itemInUse
 *     - EntityPlayer.isUsingItem() 永远返回 false
 *     - EntityPlayer.getItemInUse() 永远是 null
 *
 *   但很多 1.9+ 协议的中国 PvP 服务器仍在使用 1.8 战斗机制（服务端跑 1.8，
 *   客户端通过 ViaVersion 连上去）。这类服务器上「剑格挡」依然是有效操作，
 *   只是客户端本地的 isUsingItem() 状态不会自己更新。
 *
 *   结果就是：
 *     - blockMode 为 Constant2 / UnblockOnHit2 / OldHypixel 时，
 *       !isUsingItem() 恒为 true → 每 tick 都发一次格挡包 → 被判 spam / 掉线
 *     - blockMode 为 Legit / AAC / AACOld / Test 时，
 *       isUsingItem() 恒为 false → 永远进不了「已格挡」分支 → 完全不打人
 *
 * 解决办法：
 *   客户端自己记一个「虚拟格挡状态」，替代 isUsingItem() 的判断。
 *   1.8 及以下保持原样，不改变既有行为。
 */
public final class BlockStateTracker {

   /** 客户端虚拟格挡状态（仅在 1.9+ 生效） */
   private static boolean blocking;

   /** 上一次发格挡包的游戏 tick，用于节流 */
   private static int lastBlockTick = -100;

   private BlockStateTracker() {
   }

   /**
    * 当前是否处于「格挡中」。
    * 1.8 及以下直接透传给 isUsingItem()，行为完全不变。
    */
   public static boolean isBlocking(net.minecraft.entity.player.EntityPlayer player) {
      if (player == null) {
         return false;
      }
      if (!isAbove1_9()) {
         return player.isUsingItem();
      }
      return blocking;
   }

   /** 标记开始格挡 */
   public static void setBlocking(boolean value) {
      blocking = value;
   }

   /**
    * 是否应该「跳过」这次格挡包。
    * 1.9+ 下如果已经在格挡，就不需要重复发包，避免刷包被反作弊抓。
    */
   public static boolean shouldSkipBlock(net.minecraft.entity.player.EntityPlayer player) {
      if (!isAbove1_9()) {
         return player != null && player.isUsingItem();
      }
      return blocking;
   }

   /** 记录本次格挡发生的 tick */
   public static void markBlockSent(int ticksExisted) {
      lastBlockTick = ticksExisted;
   }

   public static int lastBlockTick() {
      return lastBlockTick;
   }

   /** 客户端是否连接在 1.9+ 协议上 */
   public static boolean isAbove1_9() {
      try {
         ProtocolVersion version = ViaAugustus.targetProtocolVersion;
         return version != null && version.newerThan(ProtocolVersion.v1_9);
      } catch (Throwable ignored) {
         return false;
      }
   }

   /** 切换世界 / 断线时重置，避免状态残留 */
   public static void reset() {
      blocking = false;
      lastBlockTick = -100;
   }
}

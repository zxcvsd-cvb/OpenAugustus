package net.augustus.modules.misc.helper;

import com.google.gson.ExclusionStrategy;
import com.google.gson.FieldAttributes;
import net.augustus.modules.misc.RotationRecorder;

public class RotationRecorderExclusionStrategy implements ExclusionStrategy {
   public final RotationRecorder rotationRecorder;

   public RotationRecorderExclusionStrategy(RotationRecorder rotationRecorder2) {
      this.rotationRecorder = rotationRecorder2;
   }

   public boolean shouldSkipField(FieldAttributes fieldAttributes) {
      return false;
   }

   public boolean shouldSkipClass(Class clazz) {
      // 原值 "net.49pz" 是不存在的类名，等于永远返回 false。
      // 真正需要排除的是 GameSettings：
      //   MovementInputFromOptions -> gameSettings -> GameSettings.mc
      //   -> Minecraft.thePlayer -> movementInput -> ...
      // 构成循环引用，Gson 反射序列化会无限递归，
      // 最终 StackOverflow 到 JVM 层表现为 "recursive segv. expanding stack"。
      return clazz.getName().equals("net.minecraft.client.settings.GameSettings");
   }
}

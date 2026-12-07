package net.augustus.utils;

import net.augustus.Augustus;
import net.augustus.modules.ModuleManager;
import net.augustus.modules.misc.NameProtect;

/**
 * Statischer Hook fuer NameProtect.
 * Wird von Entity.getDisplayNameString() aufgerufen (per ASM injiziert).
 * Robust gegen null / deaktiviertes Modul.
 */
public final class NameProtectHook {

   private NameProtectHook() {
   }

   public static NameProtect get() {
      try {
         Augustus inst = Augustus.getInstance();
         if (inst == null) {
            return null;
         }
         ModuleManager mm = inst.getModuleManager();
         if (mm == null) {
            return null;
         }
         net.augustus.modules.Module module = mm.getModuleByName("NameProtect");
         if (!(module instanceof NameProtect)) {
            return null;
         }
         NameProtect np = (NameProtect) module;
         if (!np.isToggled()) {
            return null;
         }
         return np;
      } catch (Throwable t) {
         return null;
      }
   }

   public static String replace(String input) {
      if (input == null) {
         return null;
      }
      try {
         NameProtect np = get();
         if (np == null) {
            return input;
         }
         String out = np.replaceNick(input);
         return out == null ? input : out;
      } catch (Throwable t) {
         return input;
      }
   }
}

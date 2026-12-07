package net.augustus.modules.misc;

import java.awt.Color;
import java.util.regex.Matcher;
import net.augustus.modules.Categorys;
import net.augustus.modules.Module;
import net.augustus.settings.BooleanValue;
import net.augustus.settings.StringValue;
import net.augustus.settings.TextInputSetting;

/**
 * NameProtect - lokal Schutz des eigenen Namens.
 *
 * Portiert aus Zak0 (NameProtect). Unterschiede zum Original:
 *  - Original nutzt TextProperty/BooleanProperty (andere Codebasis) -> hier StringValue/BooleanValue/TextInputSetting.
 *  - Original filtert Scoreboard-Zeilen ueber kaputte Regex-Literale (mojibake) -> hier sauber neu implementiert.
 *  - Zusaetzlich: beliebige weitere Namen koennen per Komma ersetzt werden (Replace More).
 */
public class NameProtect extends Module {

   public final TextInputSetting protectName;
   public final BooleanValue scoreboard;
   public final BooleanValue level;
   public final BooleanValue augustusCustomName;
   public final BooleanValue tabList;
   public final TextInputSetting alsoReplace;

   public NameProtect() {
      super("NameProtect", "Namensschutz", new Color(97, 61, 214), Categorys.MISC);
      this.protectName = new TextInputSetting(this, "Name", "TR114514");
      this.scoreboard = new BooleanValue(this, "Scoreboard", true);
      this.level = new BooleanValue(this, "Level", true);
      this.augustusCustomName = new BooleanValue(this, "AugustusCustomName", false);
      this.tabList = new BooleanValue(this, "TabList", true);
      this.alsoReplace = new TextInputSetting(this, "Also Replace", "");
   }

   @Override
   public void onEnable() {
   }

   @Override
   public void onDisable() {
   }

   @Override
   public void updateEventSubscriptions() {
   }

   private String getFakeName() {
      String s = this.protectName.getValue();
      if (s == null || s.isEmpty()) {
         return mc.thePlayer != null ? mc.thePlayer.getName() : "";
      }
      return s;
   }

   /**
    * Ersetzt den echten Namen im String durch den Fake-Namen.
    * Wird auch von Mixins/Patches aufgerufen.
    */
   public String replaceNick(String input) {
      if (input == null || mc.thePlayer == null) {
         return input;
      }

      String out = input;

      if (this.scoreboard.getValue() && this.isScoreboardLine(out)) {
         out = this.stripScoreboardNoise(out);
      }

      String real = mc.thePlayer.getName();
      if (real == null || real.isEmpty()) {
         return out;
      }

      String fake = this.getFakeName();
      if (this.augustusCustomName.getValue()) {
         fake = this.decorate(fake);
      }

      out = out.replaceAll(Matcher.quoteReplacement(real), Matcher.quoteReplacement(fake));

      // weitere Namen (kommagetrennt)
      String more = this.alsoReplace.getValue();
      if (more != null && !more.isEmpty()) {
         for (String extra : more.split(",")) {
            String t = extra.trim();
            if (!t.isEmpty() && !t.equals(real)) {
               out = out.replaceAll(Matcher.quoteReplacement(t), Matcher.quoteReplacement(fake));
            }
         }
      }

      return out;
   }

   /**
    * Ersetzt den Namen nur fuer die Tabliste.
    */
   public String replaceTabList(String input) {
      if (!this.tabList.getValue()) {
         return input;
      }
      return this.replaceNick(input);
   }

   /**
    * Ersetzt den Namen fuer das Level (z.B. "Lv. 12").
    */
   public String replaceLevel(String input) {
      if (!this.level.getValue()) {
         return input;
      }
      return this.replaceNick(input);
   }

   private String decorate(String name) {
      return "\u00a76[\u00a7r\u00a79" + name + "\u00a7r\u00a76]\u00a7r\u00a77[\u00a7r\u00a79User\u00a7r\u00a77]\u00a7r\u00a77[\u00a7r\u00a7e1\u00a7r\u00a77]\u00a7r";
   }

   /**
    * Scoreboard-Zeile im Format "xx/dd/mm/yy ..." ?
    */
   private boolean isScoreboardLine(String s) {
      return s != null && s.matches(".*\\d{2}/\\d{2}/\\d{2}(?:\\d{2})?.*");
   }

   /**
    * Entfernt Nicht-ASCII / Steuerzeichen-Reste aus Scoreboard-Zeilen.
    */
   private String stripScoreboardNoise(String s) {
      if (s == null) {
         return null;
      }
      return s.replaceAll("[^\\x20-\\x7E\\u00a7]", "?");
   }
}

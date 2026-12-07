package net.augustus.config;

import net.augustus.Augustus;
import net.augustus.settings.Setting;
import net.augustus.settings.property.ConfigProperty;
import net.augustus.utils.TextFormatUtil;
import net.augustus.utils.UnaryFunction;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.Map.Entry;
import net.augustus.modules.AbstractFeature;
import net.augustus.modules.FeatureBase;
import net.augustus.modules.Module;
import net.augustus.settings.DoubleValue;

public class ModuleSettingsConfigSection extends AbstractFeatureConfigFile {
   public static AbstractFeature abstractFeature = new AbstractFeature(null);

   private JsonObject serializeRestrictedProperties() {
      FeatureListJsonCodec codec2 = this.getCodec();
      UnaryFunction readOnlySaveFilter = this.getReadOnlySaveFilter();
      return codec2.serializeToObject(readOnlySaveFilter);
   }

   @Override
   public String getSubDirectory() {
      return "settings";
   }

   public ModuleSettingsConfigSection() {
      super(new AbstractFeature[]{abstractFeature});
   }

   private static Boolean isAllowedInReadOnlyConfig(ConfigProperty configProperty) {
      String[] stateMarkers = TextFormatUtil.getStateMarkers();
      if (configProperty instanceof Module) {
         return true;
      } else if (configProperty instanceof Setting) {
         Setting setting = (Setting)configProperty;
         Module parentModule = setting.getParentModule();
         if (parentModule != null && !parentModule.isLoadFromConfig()) {
            return true;
         } else if (setting.isVisualOnly()) {
            return true;
         } else {
            return setting instanceof DoubleValue ? true : false;
         }
      } else {
         FeatureBase featureBase = configProperty.getFeatureBase();
         if (featureBase instanceof Module) {
            Module module = (Module)featureBase;
            return !module.isLoadFromConfig();
         } else if (featureBase instanceof Setting) {
            Setting setting2 = (Setting)featureBase;
            Module parentModule2 = setting2.getParentModule();
            if (parentModule2 != null && !parentModule2.isLoadFromConfig()) {
               return true;
            } else {
               return setting2.isVisualOnly() ? true : false;
            }
         } else {
            return true;
         }
      }
   }

   /**
    * 关键修复：每次保存都重新序列化当前设置。
    *
    * 原实现缺失这个重写，导致 JsonConfigFile.save() 里：
    *     if (cachedJson == null || alwaysReserializeOnSave()) captureSnapshot();
    * 永远不成立，于是 save() 一直把「旧快照」写回磁盘。
    *
    * 表现就是：在 ClickGUI 里调了半天的视觉设置，点保存后看着像成功了，
    * 但重新加载 / 重启后全部回到上一次快照的值。
    *
    * 对照组：ClientSettingsConfigFile 一直是重写并返回 true 的，
    * 所以 ClickGUI 的窗口大小之类能正常保存 —— 唯独模块设置会丢。
    */
   @Override
   public boolean alwaysReserializeOnSave() {
      return true;
   }

   @Override
   public void captureSnapshot() {
      String[] stateMarkers = TextFormatUtil.getStateMarkers();
      if (Augustus.getInstance().isConfigEditingEnabled()) {
         super.captureSnapshot();
      } else {
         this.mergeRestrictedSnapshot();
      }
   }

   private void mergeRestrictedSnapshot() {
      JsonObject cachedJson2 = (JsonObject)this.getCachedJson();
      TextFormatUtil.getStateMarkers();
      JsonObject json = this.serializeRestrictedProperties();
      if (json != null) {
         JsonObject json2;
         if (cachedJson2 != null) {
            json2 = deepMergeJson(cachedJson2, json);
         } else {
            json2 = json;
         }

         this.setCachedJson((JsonElement)json2);
      }
   }

   @Override
   public String getName() {
      return "Modules_Settings";
   }

   private static JsonObject deepMergeJson(JsonObject json, JsonObject json2) {
      JsonObject json3 = new JsonObject();
      TextFormatUtil.getStateMarkers();

      for (Entry entry : json.entrySet()) {
         json3.add((String)entry.getKey(), (JsonElement)entry.getValue());
      }

      for (Entry entry2 : json2.entrySet()) {
         String key = (String)entry2.getKey();
         JsonElement value = (JsonElement)entry2.getValue();
         if (json3.has(key) && json3.get(key).isJsonObject() && value.isJsonObject()) {
            JsonObject asJsonObject = json3.get(key).getAsJsonObject();
            JsonObject asJsonObject2 = value.getAsJsonObject();
            json3.add(key, deepMergeJson(asJsonObject, asJsonObject2));
         } else {
            json3.add(key, value);
         }
      }

      return json3;
   }

   private UnaryFunction getReadOnlySaveFilter() {
      return obj -> isAllowedInReadOnlyConfig((ConfigProperty)obj);
   }

}

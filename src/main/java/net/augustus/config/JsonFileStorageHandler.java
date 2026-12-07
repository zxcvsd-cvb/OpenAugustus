package net.augustus.config;

import net.augustus.settings.Setting;
import net.augustus.utils.UnaryFunction;
import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.function.Supplier;

public class JsonFileStorageHandler {
   private final UnaryFunction encoder;
   private final UnaryFunction decoder;

   public void ensureParentDirectory(File file) {
      Setting[] cachedSettings = ConfigManager.getCachedSettings();
      Path path = file.getParentFile().toPath();
      if (!Files.exists(path)) {
         try {
            Files.createDirectories(path);
         } catch (IOException e) {
            e.printStackTrace();
         }
      }
   }

   public JsonElement read(File file, Gson gson, Class clazz, Supplier supplier) {
      this.ensureParentDirectory(file);
      Setting[] cachedSettings = ConfigManager.getCachedSettings();
      JsonElement elem;
      try {
         byte[] bytes = Files.readAllBytes(file.toPath());
         if (this.decoder != null) {
            String str = (String)this.decoder.apply(bytes);
            elem = (JsonElement)gson.fromJson(str, clazz);
         } else {
            elem = (JsonElement)gson.fromJson(new String(bytes), clazz);
         }
      } catch (Exception e) {
         elem = supplier != null ? (JsonElement)supplier.get() : null;
      }

      if (supplier != null && this.isEmpty(elem)) {
         elem = (JsonElement)supplier.get();
      }

      return elem;
   }

   public JsonElement read(File file, Gson gson, Class clazz) {
      Object obj = null;
      return this.read(file, gson, clazz, (Supplier)obj);
   }

   public JsonFileStorageHandler() {
      this.encoder = null;
      this.decoder = null;
   }

   public boolean isEmpty(JsonElement elem) {
      Setting[] cachedSettings = ConfigManager.getCachedSettings();
      if (elem == null) {
         return true;
      } else {
         if (elem instanceof JsonObject) {
            JsonObject json = (JsonObject)elem;
            if (json.entrySet().isEmpty()) {
               return true;
            }
         } else if (elem instanceof JsonArray) {
            JsonArray array = (JsonArray)elem;
            if (array.isEmpty()) {
               return true;
            }
         }

         return false;
      }
   }

   public JsonFileStorageHandler(UnaryFunction unaryFunction, UnaryFunction unaryFunction2) {
      this.encoder = unaryFunction;
      this.decoder = unaryFunction2;
   }

   public void write(File file, JsonElement elem, Gson gson) {
      Setting[] cachedSettings = ConfigManager.getCachedSettings();
      this.ensureParentDirectory(file);

      File tmp = new File(file.getAbsolutePath() + ".tmp");
      try {
         String str = gson.toJson(elem);
         byte[] payload;
         if (this.encoder != null) {
            payload = (byte[])this.encoder.apply(str);
         } else {
            payload = str.getBytes("UTF-8");
         }

         java.io.FileOutputStream fos = new java.io.FileOutputStream(tmp);
         try {
            fos.write(payload);
            fos.flush();
            fos.getFD().sync();
         } finally {
            try {
               fos.close();
            } catch (IOException ignored) {
            }
         }

         boolean moved = false;
         try {
            java.nio.file.Files.move(
               tmp.toPath(),
               file.toPath(),
               java.nio.file.StandardCopyOption.REPLACE_EXISTING,
               java.nio.file.StandardCopyOption.ATOMIC_MOVE
            );
            moved = true;
         } catch (Exception atomicFail) {
            try {
               java.nio.file.Files.move(
                  tmp.toPath(),
                  file.toPath(),
                  java.nio.file.StandardCopyOption.REPLACE_EXISTING
               );
               moved = true;
            } catch (Exception moveFail) {
               moveFail.printStackTrace();
            }
         }

         if (!moved) {
            try {
               java.nio.file.Files.write(
                  file.toPath(),
                  payload,
                  StandardOpenOption.CREATE,
                  StandardOpenOption.TRUNCATE_EXISTING
               );
            } catch (IOException ioe) {
               ioe.printStackTrace();
            }
         }
      } catch (Exception e) {
         e.printStackTrace();
      } finally {
         if (tmp.exists()) {
            try {
               tmp.delete();
            } catch (Exception ignored) {
            }
         }
      }
   }
}

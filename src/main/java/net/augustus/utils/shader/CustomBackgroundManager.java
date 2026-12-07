package net.augustus.utils.shader;

import java.awt.image.BufferedImage;
import java.io.File;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import javax.imageio.ImageIO;
import net.augustus.utils.interfaces.MC;
import net.minecraft.client.renderer.Tessellator;
import net.minecraft.client.renderer.WorldRenderer;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.renderer.vertex.DefaultVertexFormats;
import net.minecraft.util.ResourceLocation;
import org.lwjgl.opengl.GL11;

/**
 * Laedt Bild-Hintergruende aus <Spielverzeichnis>/nyxclient/gui/background/.
 * Analog zu NyxClient, aber fuer 1.8.9 umgesetzt (DynamicTexture + Tessellator).
 */
public class CustomBackgroundManager implements MC {

   public static final String DEFAULT_KEY = "Default";

   private static final String[] IMAGE_EXT = {"png", "jpg", "jpeg", "bmp", "gif"};

   private final File directory;
   private final Map registered = new HashMap();
   private final List fileNames = new ArrayList();

   private String currentName = DEFAULT_KEY;
   private ResourceLocation currentTexture;
   private boolean dirty = true;

   public CustomBackgroundManager() {
      this.directory = new File(System.getProperty("user.dir"), "Augustus/gui/background");
      this.loadSelection();
   }

   /** 读取上次选择（持久化，纯文本存储）。 */
   private void loadSelection() {
      File f = new File(this.directory, ".selection.txt");
      if (f.isFile()) {
         try {
            String name = new String(java.nio.file.Files.readAllBytes(f.toPath()), "UTF-8").trim();
            if (!name.isEmpty() && !name.equals(DEFAULT_KEY)) {
               this.currentName = name;
            }
         } catch (Throwable ignored) {
         }
      }
   }

   /** 保存当前选择。 */
   private void saveSelection() {
      try {
         if (!this.directory.isDirectory()) {
            this.directory.mkdirs();
         }
         java.nio.file.Files.write(new File(this.directory, ".selection.txt").toPath(), this.currentName.getBytes("UTF-8"));
      } catch (Throwable ignored) {
      }
   }

   public File getDirectory() {
      return this.directory;
   }

   /** Liste aller verfuegbaren Hintergruende (inkl. "Default"). */
   public List refresh() {
      this.fileNames.clear();
      if (this.directory.isDirectory()) {
         File[] files = this.directory.listFiles();
         if (files != null) {
            List tmp = new ArrayList();
            for (int i = 0; i < files.length; i++) {
               File f = files[i];
               if (f.isFile() && this.isSupported(f.getName())) {
                  tmp.add(f.getName());
               }
            }
            Collections.sort(tmp, String.CASE_INSENSITIVE_ORDER);
            this.fileNames.addAll(tmp);
         }
      }
      return this.fileNames;
   }

   public List getAvailableNames() {
      if (this.dirty) {
         this.refresh();
         this.dirty = false;
      }
      return this.fileNames;
   }

   public String[] getAvailableNamesArray() {
      List names = this.getAvailableNames();
      String[] arr = new String[names.size() + 1];
      arr[0] = DEFAULT_KEY;
      for (int i = 0; i < names.size(); i++) {
         arr[i + 1] = (String)names.get(i);
      }
      return arr;
   }

   public void invalidate() {
      this.dirty = true;
   }

   public String getCurrentName() {
      return this.currentName;
   }

   public void select(String name) {
      if (name == null || name.isEmpty()) {
         name = DEFAULT_KEY;
      }
      this.currentName = name;
      this.currentTexture = null;
      this.saveSelection();
      if (DEFAULT_KEY.equalsIgnoreCase(name)) {
         return;
      }
      File file = new File(this.directory, name);
      if (!file.isFile()) {
         System.err.println("[CustomBackground] missing file: " + file.getAbsolutePath());
         return;
      }
      try {
         BufferedImage img = ImageIO.read(file);
         if (img == null) {
            System.err.println("[CustomBackground] unsupported image: " + name);
            return;
         }
         DynamicTexture tex = new DynamicTexture(img);
         this.currentTexture = mc.getTextureManager().getDynamicTextureLocation("augustus_bg", tex);
         System.out.println("[CustomBackground] loaded: " + name + " (" + img.getWidth() + "x" + img.getHeight() + ")");
      } catch (Throwable t) {
         System.err.println("[CustomBackground] failed to load " + name + ": " + t);
         this.currentTexture = null;
      }
   }

   /** In der Liste weiterschalten: Default -> Bild1 -> Bild2 -> ... -> Default. */
   public void cycle() {
      List names = this.getAvailableNames();
      String[] arr = this.getAvailableNamesArray();
      if (arr.length <= 1) {
         return;
      }
      int cur = 0;
      for (int i = 0; i < arr.length; i++) {
         if (arr[i].equalsIgnoreCase(this.currentName)) {
            cur = i;
            break;
         }
      }
      int next = (cur + 1) % arr.length;
      this.select(arr[next]);
   }

   public boolean isDefault() {
      return this.currentTexture == null || DEFAULT_KEY.equalsIgnoreCase(this.currentName);
   }

   public boolean hasTexture() {
      return this.currentTexture != null || !DEFAULT_KEY.equalsIgnoreCase(this.currentName);
   }

   /** Zeichnet das Bild bildschirmfuellend (Cover). */
   public void render() {
      if (this.currentTexture == null && !DEFAULT_KEY.equalsIgnoreCase(this.currentName)) {
         File file = new File(this.directory, this.currentName);
         if (file.isFile()) {
            try {
               BufferedImage img = ImageIO.read(file);
               if (img != null) {
                  DynamicTexture tex = new DynamicTexture(img);
                  this.currentTexture = mc.getTextureManager().getDynamicTextureLocation("augustus_bg", tex);
               }
            } catch (Throwable ignored) {
            }
         }
      }
      if (this.currentTexture == null) {
         return;
      }
      net.minecraft.client.gui.ScaledResolution sr = new net.minecraft.client.gui.ScaledResolution(mc);
      float width = (float)sr.getScaledWidth();
      float height = (float)sr.getScaledHeight();
      mc.getTextureManager().bindTexture(this.currentTexture);
      GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MIN_FILTER, GL11.GL_LINEAR);
      GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_MAG_FILTER, GL11.GL_LINEAR);
      GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_S, GL11.GL_CLAMP);
      GL11.glTexParameteri(GL11.GL_TEXTURE_2D, GL11.GL_TEXTURE_WRAP_T, GL11.GL_CLAMP);
      GL11.glColor4f(1.0F, 1.0F, 1.0F, 1.0F);
      GL11.glEnable(GL11.GL_TEXTURE_2D);
      GL11.glDisable(GL11.GL_BLEND);

      Tessellator tess = Tessellator.getInstance();
      WorldRenderer wr = tess.getWorldRenderer();
      wr.begin(7, DefaultVertexFormats.POSITION_TEX_COLOR);
      wr.pos(0.0D, height, 0.0D).tex(0.0D, 1.0D).color(255, 255, 255, 255).endVertex();
      wr.pos(width, height, 0.0D).tex(1.0D, 1.0D).color(255, 255, 255, 255).endVertex();
      wr.pos(width, 0.0D, 0.0D).tex(1.0D, 0.0D).color(255, 255, 255, 255).endVertex();
      wr.pos(0.0D, 0.0D, 0.0D).tex(0.0D, 0.0D).color(255, 255, 255, 255).endVertex();
      tess.draw();
   }

   /** Wird von der UI aufgerufen, wenn der Ordner sich aendert. */
   public void reloadAndKeepSelection() {
      String keep = this.currentName;
      this.invalidate();
      this.getAvailableNames();
      this.select(keep);
   }

   public boolean exists(String name) {
      if (name == null || DEFAULT_KEY.equalsIgnoreCase(name)) {
         return true;
      }
      return new File(this.directory, name).isFile();
   }

   private boolean isSupported(String fileName) {
      int dot = fileName.lastIndexOf('.');
      if (dot < 0 || dot == fileName.length() - 1) {
         return false;
      }
      String ext = fileName.substring(dot + 1).toLowerCase(Locale.ROOT);
      for (int i = 0; i < IMAGE_EXT.length; i++) {
         if (IMAGE_EXT[i].equals(ext)) {
            return true;
         }
      }
      return false;
   }
}

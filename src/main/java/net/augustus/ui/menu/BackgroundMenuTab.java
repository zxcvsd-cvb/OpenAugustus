package net.augustus.ui.menu;

import net.augustus.Augustus;
import net.augustus.ClientManagers;
import net.augustus.render.RenderUtil;
import net.augustus.ui.AugustusGuiScreen;
import net.augustus.ui.widgets.ScrollBar;
import net.augustus.utils.shader.BackgroundShader;
import net.augustus.utils.shader.CustomBackgroundManager;
import net.augustus.utils.shader.BackgroundShaderManager;
import java.io.IOException;
import java.util.List;
import net.augustus.modules.misc.AugustusServer;
import net.minecraft.util.EnumChatFormatting;
import org.lwjgl.opengl.GL11;

public class BackgroundMenuTab extends ClientMenuTab {
   private final ScrollBar scrollBar;

   public void handleMouseInput() throws IOException {
      super.handleMouseInput();
      this.scrollBar.handleMouseWheel();
   }

   public void mouseClickMove(int mouseX, int mouseY, int clickedMouseButton, long timeSinceLastClick) {
      super.mouseClickMove(mouseX, mouseY, clickedMouseButton, timeSinceLastClick);
      double d = (double)mouseY;
      this.scrollBar.handleMouseDrag(d);
   }

   public void initContent() {
      super.initContent();
      ScrollBar scrollBar2 = this.scrollBar;
      int size = this.getBackgroundShaders().size() + 1; // +1 = Custom Background
      scrollBar2.setItemCount(size);
      float f = (float)(this.width + 102) / 2.0F;
      int n = (int)(f + 152.0F);
      int n2 = (int)(f + 155.0F);
      int height2 = this.height;
      int n3 = n2;
      byte b = 52;
      int n4 = n;
      this.scrollBar.setBounds(n4, b, n3, height2);
   }

   public void drawContent(int n, int n2, float f) {
      super.drawContent(n, n2, f);
      this.scrollBar.updateAndDraw();
      GL11.glPushMatrix();
      GL11.glTranslatef(0.0F, 52.0F, 0.0F);
      int n3 = 0;
      float f2 = (float)(this.width + 102) / 2.0F;

      // --- Custom Background (Bild aus nyxclient/gui/background/) ---
      {
         float f3 = (float)((double)((float)((double)n3 * this.scrollBar.itemHeight)) + this.scrollBar.getClampedScrollOffset());
         double d = this.scrollBar.itemHeight + ((double)n3 * this.scrollBar.itemHeight - 2.0);
         if (ClientManagers.moduleManager.augustusServer.roundedButtons.getValue()) {
            RenderUtil.drawRoundedRect(f2 - 150.0F, f3, f2 + 150.0F, (float)((double)((float)d) + this.scrollBar.getClampedScrollOffset()), (float)ClientManagers.moduleManager.augustusServer.roundFactor.getValue(), 1, -2147483648);
         } else {
            RenderUtil.drawRect2(f2 - 150.0F, f3, f2 + 150.0F, (float)((double)((float)d) + this.scrollBar.getClampedScrollOffset()), -2147483648);
         }
         CustomBackgroundManager cbm = Augustus.getInstance().getCustomBackgroundManager();
         boolean selected = (cbm != null && cbm.isDefault());
         String curName = "Background";
         if (cbm != null && cbm.getCurrentName() != null && !cbm.getCurrentName().equals(CustomBackgroundManager.DEFAULT_KEY)) {
            curName = cbm.getCurrentName();
         }
         String label = (selected ? EnumChatFormatting.GREEN.toString() : EnumChatFormatting.RESET.toString()) + "Custom: " + curName;
         float f4 = f2 / 1.5F;
         float f5 = f3 / 1.5F + 2.0F;
         ((AugustusGuiScreen)this).drawCenteredScaledString(label, f4, f5, 1.5F);
      }
      n3++;

      for (BackgroundShader backgroundShader : (Iterable<BackgroundShader>)(this.getBackgroundShaders())) {
         float f3 = (float)((double)((float)((double)n3 * this.scrollBar.itemHeight)) + this.scrollBar.getClampedScrollOffset());
         double d = this.scrollBar.itemHeight + ((double)n3 * this.scrollBar.itemHeight - 2.0);
         if (ClientManagers.moduleManager.augustusServer.roundedButtons.getValue()) {
            RenderUtil.drawRoundedRect(
               f2 - 150.0F,
               f3,
               f2 + 150.0F,
               (float)((double)((float)d) + this.scrollBar.getClampedScrollOffset()),
               (float)ClientManagers.moduleManager.augustusServer.roundFactor.getValue(),
               1,
               -2147483648
            );
         } else {
            RenderUtil.drawRect2(f2 - 150.0F, f3, f2 + 150.0F, (float)((double)((float)d) + this.scrollBar.getClampedScrollOffset()), -2147483648);
         }

         BackgroundShader currentShader = Augustus.getInstance().getBackgroundShaderManager().getCurrentShader();
         Object name = backgroundShader.getName();
         String str = (currentShader == backgroundShader ? EnumChatFormatting.GREEN.toString() : EnumChatFormatting.RESET.toString()) + name;
         float f4 = f2 / 1.5F;
         float f5 = f3 / 1.5F + 2.0F;
         float f6 = 1.5F;
         float f7 = f5;
         float f8 = f4;
         String str2 = str;
         ((AugustusGuiScreen)this).drawCenteredScaledString(str2, f8, f7, f6);
         n3++;
      }

      GL11.glPopMatrix();
   }

   private List getBackgroundShaders() {
      return Augustus.getInstance().getBackgroundShaderManager().getSortedShaders();
   }

   public void mouseClicked(int mouseX, int mouseY, int mouseButton) throws IOException {
      super.mouseClicked(mouseX, mouseY, mouseButton);
      mouseY -= 52;
      int n = 0;

      // Custom Background 项（第一行）
      {
         float f = (float)(this.width + 102) / 2.0F;
         float f2 = (float)((double)((float)((double)n * this.scrollBar.itemHeight)) + this.scrollBar.getClampedScrollOffset());
         if (RenderUtil.isPointInBounds(
            mouseX,
            mouseY,
            (double)(f - 150.0F),
            (double)f2,
            (double)(f + 150.0F),
            (double)((float)((double)((float)(this.scrollBar.itemHeight + ((double)n * this.scrollBar.itemHeight - 2.0))) + this.scrollBar.getClampedScrollOffset()))
         )) {
            CustomBackgroundManager cbm = Augustus.getInstance().getCustomBackgroundManager();
            if (cbm != null) {
               cbm.cycle();
               AugustusServer.playButtonClickSound();
            }
         }
      }
      n++;

      for (BackgroundShader backgroundShader : (Iterable<BackgroundShader>)(this.getBackgroundShaders())) {
         float f = (float)(this.width + 102) / 2.0F;
         float f2 = (float)((double)((float)((double)n * this.scrollBar.itemHeight)) + this.scrollBar.getClampedScrollOffset());
         if (RenderUtil.isPointInBounds(
            mouseX,
            mouseY,
            (double)(f - 150.0F),
            (double)f2,
            (double)(f + 150.0F),
            (double)((float)((double)((float)(this.scrollBar.itemHeight + ((double)n * this.scrollBar.itemHeight - 2.0))) + this.scrollBar.getClampedScrollOffset()))
         )) {
            BackgroundShaderManager backgroundShaderManager = Augustus.getInstance().getBackgroundShaderManager();
            String str = backgroundShader.getName().toLowerCase();
            String str2 = str;
            backgroundShaderManager.selectShader(str2);
            AugustusServer.playButtonClickSound();
         }

         n++;
      }

      double d = (double)mouseX;
      double d2 = (double)mouseY;
      double d3 = d2;
      double d4 = d;
      this.scrollBar.handleMouseClick(d4, d3);
   }

   public BackgroundMenuTab() {
       super("Background");
      this.scrollBar = new ScrollBar(21);
   }

}

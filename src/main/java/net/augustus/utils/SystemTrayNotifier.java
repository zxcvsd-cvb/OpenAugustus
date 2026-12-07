package net.augustus.utils;

import net.augustus.Augustus;
import net.augustus.ui.UiIconResources;
import java.awt.AWTException;
import java.awt.SystemTray;
import java.awt.TrayIcon;
import java.awt.TrayIcon.MessageType;
import java.io.IOException;
import java.io.InputStream;
import java.util.Objects;
import javax.imageio.ImageIO;

public class SystemTrayNotifier {
   private static TrayIcon trayIcon;

   public static void displayNotification(String str, String str2) {
      try {
         TrayIcon icon = trayIcon;
         if (icon != null) {
            icon.displayMessage(str, str2, MessageType.INFO);
         }
      } catch (Throwable e) {
         // 无托盘环境（Android/无桌面）直接忽略
      }
   }

   public static void init() {
      // Android 等无桌面环境下 AWT SystemTray 不可用，
      // 这里必须吞掉所有异常，否则会中断 Augustus.initializeClient() 后续初始化。
      try {
         if (!SystemTray.isSupported()) {
            return;
         }
      } catch (Throwable e) {
         return;
      }

      try {
         InputStream in = UiIconResources.class
            .getClassLoader()
            .getResourceAsStream("assets/augustus/pictures/logoWindows.png");
         if (in == null) {
            return;
         }
         trayIcon = new TrayIcon(ImageIO.read(in), "Augustus Message");
      } catch (Throwable e) {
         return;
      }

      try {
         SystemTray systemTray = SystemTray.getSystemTray();
         if (trayIcon == null) {
            return;
         }
         trayIcon.setImageAutoSize(true);
         trayIcon.setToolTip("Message from " + Augustus.getInstance().getName() + " hack client");
         systemTray.add(trayIcon);
      } catch (Throwable e) {
         trayIcon = null;
      }
   }
}
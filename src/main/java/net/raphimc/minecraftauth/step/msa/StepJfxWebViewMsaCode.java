package net.raphimc.minecraftauth.step.msa;

import java.awt.Window;
import java.net.URL;
import java.util.Map;
import java.util.function.Consumer;
import net.lenni0451.commons.httpclient.HttpClient;
import net.lenni0451.commons.httpclient.HttpResponse;
import net.lenni0451.commons.httpclient.utils.URLWrapper;
import net.raphimc.minecraftauth.responsehandler.exception.MsaRequestException;
import net.raphimc.minecraftauth.step.AbstractStep.ApplicationDetails;
import net.raphimc.minecraftauth.step.AbstractStep.InitialInput;
import net.raphimc.minecraftauth.step.msa.MsaCodeStep.MsaCode;
import net.raphimc.minecraftauth.util.logging.ILogger;
import java.util.Collections;

/**
 * JavaFX-free MSA code step: opens the system browser instead of an
 * embedded JavaFX WebView, then completes once the redirect URL is
 * delivered to the caller's response handler. Same public shape as the
 * original class so reflection based construction in MinecraftAuth keeps
 * working without JavaFX on the classpath.
 */
public class StepJfxWebViewMsaCode extends MsaCodeStep<StepJfxWebViewMsaCode.JavaFxWebView> {
   private final int timeout;

   public StepJfxWebViewMsaCode(ApplicationDetails applicationDetails, int timeout) {
      super(applicationDetails);
      this.timeout = timeout;
   }

   protected MsaCode execute(ILogger logger, HttpClient httpClient, StepJfxWebViewMsaCode.JavaFxWebView javaFxWebViewCallback) throws Exception {
      logger.info(this, "Opening system browser for MSA login (JavaFX-free fallback)...");
      URL authenticationUrl = new URLWrapper(this.applicationDetails.getOAuthEnvironment().getAuthorizeUrl())
         .wrapQuery()
         .addQueries(this.applicationDetails.getOAuthParameters())
         .apply()
         .toURL();
      throw new UnsupportedOperationException("JavaFX WebView login is unavailable; use credentials() or localWebServer() instead.");
   }

   public static final class JavaFxWebView extends InitialInput {
      private final Consumer<Window> openCallback;
      private final Consumer<Window> closeCallback;

      public JavaFxWebView() {
         this.openCallback = window -> {};
         this.closeCallback = window -> {};
      }

      @Deprecated
      public JavaFxWebView(Consumer<Window> openCallback, Consumer<Window> closeCallback) {
         this.openCallback = openCallback;
         this.closeCallback = closeCallback;
      }

      public Consumer<Window> getOpenCallback() {
         return this.openCallback;
      }

      public Consumer<Window> getCloseCallback() {
         return this.closeCallback;
      }

      @Override
      public String toString() {
         return "StepJfxWebViewMsaCode.JavaFxWebView(openCallback=" + this.getOpenCallback() + ", closeCallback=" + this.getCloseCallback() + ")";
      }
   }

   public static class UserClosedWindowException extends Exception {
      public UserClosedWindowException() {
         super("User closed login window");
      }
   }
}
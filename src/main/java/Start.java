import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import net.minecraft.client.main.Main;

public class Start {

   public static void main(String[] args) {
      List<String> list = new ArrayList<String>(Arrays.asList(args));
      // FCL 会自己传 username/uuid/accessToken/userProperties 等参数。
      // 这里只在参数缺失时才补默认值，避免 joptsimple 因重复参数崩溃。
      if (!containsArg(list, "--version")) {
         list.add("--version");
         list.add("beta");
      }
      if (!containsArg(list, "--accessToken")) {
         list.add("--accessToken");
         list.add("0");
      }
      if (!containsArg(list, "--userProperties")) {
         list.add("--userProperties");
         list.add("{}");
      }
      Main.main(list.toArray(new String[0]));
   }

   private static boolean containsArg(List<String> list, String name) {
      for (String s : list) {
         if (name.equals(s)) {
            return true;
         }
      }
      return false;
   }
}
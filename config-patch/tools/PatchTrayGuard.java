
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class PatchTrayGuard {
    public static void main(String[] a) throws Exception {
        byte[] data = Files.readAllBytes(Paths.get(a[0]));
        ClassReader cr = new ClassReader(data);
        ClassNode cn = new ClassNode();
        cr.accept(cn, 0);
        System.out.println("class: " + cn.name);

        int done = 0;
        for (MethodNode mn : cn.methods) {
            if (!mn.name.equals("init") || !mn.desc.equals("()V")) continue;
            System.out.println("found init()V, 指令数=" + mn.instructions.size());

            if (mn.tryCatchBlocks == null) mn.tryCatchBlocks = new ArrayList<TryCatchBlockNode>();

            LabelNode start = new LabelNode();
            LabelNode end   = new LabelNode();
            LabelNode handler = new LabelNode();

            mn.instructions.insert(start);
            mn.instructions.add(end);
            mn.instructions.add(handler);
            mn.instructions.add(new InsnNode(Opcodes.POP));
            mn.instructions.add(new InsnNode(Opcodes.RETURN));

            mn.tryCatchBlocks.add(new TryCatchBlockNode(start, end, handler, "java/lang/Throwable"));
            done++;
            System.out.println("  >>> 已包裹 try/catch(Throwable)，任何异常静默吞掉");
        }
        if (done == 0) { System.out.println("FAILED: 未找到 init()V"); System.exit(2); }

        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS | ClassWriter.COMPUTE_FRAMES) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(Paths.get(a[1]), cw.toByteArray());
        System.out.println("OK -> " + a[1]);
    }
}

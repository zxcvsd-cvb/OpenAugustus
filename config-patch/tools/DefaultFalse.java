
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/**
 * 把 Module 里 M_C / LoadFromConfig 的默认值 true 改为 false
 *
 * 原字节码：
 *   ldc "M_C" ; iconst_1 ; Boolean.valueOf(Z) ; new BooleanProperty(...)
 *   ldc "LoadFromConfig" ; iconst_1 ; new BooleanValue(String, Z)
 * 改为 iconst_0
 */
public class DefaultFalse {
    public static void main(String[] a) throws Exception {
        byte[] data = Files.readAllBytes(Paths.get(a[0]));
        ClassReader cr = new ClassReader(data);
        ClassNode cn = new ClassNode();
        cr.accept(cn, 0);
        System.out.println("class: " + cn.name);

        int mC = 0, lfc = 0;
        for (MethodNode mn : cn.methods) {
            if (!mn.name.equals("<init>")) continue;
            System.out.println("  扫描构造器 " + mn.desc);

            for (AbstractInsnNode n = mn.instructions.getFirst(); n != null; n = n.getNext()) {
                if (!(n instanceof LdcInsnNode)) continue;
                Object cst = ((LdcInsnNode) n).cst;
                if (!(cst instanceof String)) continue;
                String s = (String) cst;

                // 找 ldc 后面的 iconst_1，改成 iconst_0
                if (s.equals("M_C") || s.equals("LoadFromConfig")) {
                    AbstractInsnNode p = n.getNext();
                    // 跳过可能的中间指令，找最近一个 iconst_1
                    int guard = 0;
                    while (p != null && guard < 6) {
                        if (p.getOpcode() == Opcodes.ICONST_1) {
                            mn.instructions.set(p, new InsnNode(Opcodes.ICONST_0));
                            if (s.equals("M_C")) mC++; else lfc++;
                            System.out.println("    修改 " + s + " 默认值 -> false");
                            break;
                        }
                        if (p.getOpcode() == Opcodes.ICONST_0) {
                            System.out.println("    " + s + " 已是 false，跳过");
                            break;
                        }
                        p = p.getNext();
                        guard++;
                    }
                }
            }
        }

        System.out.println("M_C 修改: " + mC + "   LoadFromConfig 修改: " + lfc);
        if (mC == 0 && lfc == 0) { System.out.println("FAILED: 未修改任何项"); System.exit(2); }

        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS | ClassWriter.COMPUTE_FRAMES) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(Paths.get(a[1]), cw.toByteArray());
        System.out.println("OK -> " + a[1]);
    }
}

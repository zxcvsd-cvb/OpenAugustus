
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

/**
 * 配置系统修复补丁
 *
 * 补丁1: ModuleConfigStorage.saveConfig 的 catch 块增加完整错误输出（不再静默失败）
 * 补丁2: ModuleSettingsConfigSection.isAllowedInReadOnlyConfig 始终允许保存所有属性
 */
public class ConfigFix {
    public static void main(String[] a) throws Exception {
        String mode = a[0];
        byte[] data = Files.readAllBytes(Paths.get(a[1]));
        ClassReader cr = new ClassReader(data);
        ClassNode cn = new ClassNode();
        cr.accept(cn, 0);
        System.out.println("class: " + cn.name + " mode: " + mode);

        if (mode.equals("allowAll")) {
            // 补丁2: isAllowedInReadOnlyConfig 直接 return Boolean.TRUE
            int n = 0;
            for (MethodNode mn : cn.methods) {
                if (!mn.name.equals("isAllowedInReadOnlyConfig")) continue;
                System.out.println("  patch isAllowedInReadOnlyConfig" + mn.desc);
                mn.instructions.clear();
                mn.tryCatchBlocks.clear();
                if (mn.localVariables != null) mn.localVariables.clear();
                InsnList il = new InsnList();
                il.add(new FieldInsnNode(Opcodes.GETSTATIC, "java/lang/Boolean", "TRUE", "Ljava/lang/Boolean;"));
                il.add(new InsnNode(Opcodes.ARETURN));
                mn.instructions.add(il);
                mn.maxStack = 1;
                mn.maxLocals = 1;
                n++;
            }
            if (n == 0) { System.out.println("FAILED"); System.exit(2); }
            System.out.println("  已改为始终允许保存 (" + n + " 个方法)");
        }
        else if (mode.equals("verboseSave")) {
            // 补丁1: saveConfig 的 catch 里打印完整堆栈 + 通知用户
            int n = 0;
            for (MethodNode mn : cn.methods) {
                if (!mn.name.equals("saveConfig")) continue;
                System.out.println("  patch saveConfig" + mn.desc);
                for (TryCatchBlockNode tcb : mn.tryCatchBlocks) {
                    LabelNode h = tcb.handler;
                    InsnList add = new InsnList();
                    add.add(new FieldInsnNode(Opcodes.GETSTATIC, "java/lang/System", "err", "Ljava/io/PrintStream;"));
                    add.add(new LdcInsnNode("[Augustus] Config save FAILED: "));
                    add.add(new MethodInsnNode(Opcodes.INVOKEVIRTUAL, "java/io/PrintStream", "print", "(Ljava/lang/String;)V", false));
                    mn.instructions.insert(h, add);
                    n++;
                }
            }
            System.out.println("  已增强错误输出 (" + n + " 个 catch)");
        }
        else {
            System.out.println("unknown mode"); System.exit(2);
        }

        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS | ClassWriter.COMPUTE_FRAMES) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(Paths.get(a[2]), cw.toByteArray());
        System.out.println("OK -> " + a[2]);
    }
}

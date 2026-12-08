
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class DangoInject2 {
    public static void main(String[] a) throws Exception {
        Path in = Paths.get(a[0]);
        Path out = Paths.get(a[1]);
        byte[] data = Files.readAllBytes(in);

        ClassReader cr = new ClassReader(data);
        ClassNode cn = new ClassNode();
        cr.accept(cn, 0);

        if (!cn.name.equals("net/augustus/Augustus")) {
            System.out.println("ERROR: not Augustus class: " + cn.name);
            System.exit(3);
        }

        int injected = 0;
        for (MethodNode mn : cn.methods) {
            if (!mn.name.equals("initializeClient")) continue;
            System.out.println("Found: " + mn.name + mn.desc + " instrs=" + mn.instructions.size());

            // 找到 putfield moduleManager 指令
            AbstractInsnNode anchor = null;
            for (AbstractInsnNode n = mn.instructions.getFirst(); n != null; n = n.getNext()) {
                if (n instanceof FieldInsnNode) {
                    FieldInsnNode f = (FieldInsnNode) n;
                    if (f.getOpcode() == Opcodes.PUTFIELD
                        && f.owner.equals("net/augustus/Augustus")
                        && f.name.equals("moduleManager")) {
                        anchor = n;
                        break;
                    }
                }
            }
            if (anchor == null) { System.out.println("  !! moduleManager putfield not found"); continue; }
            System.out.println("  anchor: putfield moduleManager @ " + anchor);

            InsnList il = new InsnList();
            // aload_0
            il.add(new VarInsnNode(Opcodes.ALOAD, 0));
            // new AugustusModule
            il.add(new TypeInsnNode(Opcodes.NEW, "me/sorihiko/dango/augustus/AugustusModule"));
            il.add(new InsnNode(Opcodes.DUP));
            // <init>()V
            il.add(new MethodInsnNode(Opcodes.INVOKESPECIAL,
                "me/sorihiko/dango/augustus/AugustusModule", "<init>", "()V", false));
            // putfield dangoMusic
            il.add(new FieldInsnNode(Opcodes.PUTFIELD,
                "net/augustus/Augustus", "dangoMusic", "Ljava/lang/Object;"));

            mn.instructions.insert(anchor, il);
            injected++;
            System.out.println("  >>> injected after putfield moduleManager");
        }

        if (injected == 0) { System.out.println("FAILED"); System.exit(2); }

        // 添加 dangoMusic 字段
        boolean has = false;
        for (FieldNode fn : cn.fields) if (fn.name.equals("dangoMusic")) { has = true; break; }
        if (!has) {
            cn.fields.add(new FieldNode(Opcodes.ACC_PUBLIC, "dangoMusic", "Ljava/lang/Object;", null, null));
            System.out.println("Added field: public Object dangoMusic");
        }

        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS | ClassWriter.COMPUTE_FRAMES) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(out, cw.toByteArray());
        System.out.println("OK -> " + out);
    }
}

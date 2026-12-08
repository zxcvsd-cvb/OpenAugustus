
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import java.io.*;
import java.nio.file.*;

/**
 * 把 LegacyText.pixelCharWidth(char) 里对 FontRenderer.getCharWidth(char)
 * 的 invokevirtual 改成调用我们自己的 LegacyTextPatch.charWidth(FontRenderer, char)，
 * 后者用反射 + setAccessible 绕过 private。
 */
public class PatchLegacyText {
    public static void main(String[] a) throws Exception {
        byte[] data = Files.readAllBytes(Paths.get(a[0]));
        ClassReader cr = new ClassReader(data);
        ClassNode cn = new ClassNode();
        cr.accept(cn, 0);
        System.out.println("class: " + cn.name);

        int patched = 0;
        for (MethodNode mn : cn.methods) {
            if (!mn.name.equals("pixelCharWidth")) continue;
            System.out.println("found pixelCharWidth" + mn.desc);
            for (AbstractInsnNode n = mn.instructions.getFirst(); n != null; n = n.getNext()) {
                if (n instanceof MethodInsnNode) {
                    MethodInsnNode m = (MethodInsnNode) n;
                    if (m.getOpcode() == Opcodes.INVOKEVIRTUAL
                        && m.owner.equals("net/minecraft/client/gui/FontRenderer")
                        && m.name.equals("getCharWidth")) {
                        System.out.println("  replacing getCharWidth call");
                        // 栈上此时是 [FontRenderer, char]
                        // 改为 invokestatic me/sorihiko/dango/legacy/LegacyTextPatch.charWidth(LFontRenderer;C)F
                        InsnList repl = new InsnList();
                        repl.add(new MethodInsnNode(Opcodes.INVOKESTATIC,
                            "me/sorihiko/dango/legacy/LegacyTextPatch",
                            "charWidth",
                            "(Lnet/minecraft/client/gui/FontRenderer;C)I",
                            false));
                        mn.instructions.insertBefore(n, repl);
                        mn.instructions.remove(n);
                        patched++;
                    }
                }
            }
        }

        if (patched == 0) { System.out.println("FAILED: no call replaced"); System.exit(2); }

        ClassWriter cw = new ClassWriter(ClassWriter.COMPUTE_MAXS) {
            @Override protected String getCommonSuperClass(String t1, String t2) { return "java/lang/Object"; }
        };
        cn.accept(cw);
        Files.write(Paths.get(a[1]), cw.toByteArray());
        System.out.println("OK patched=" + patched + " -> " + a[1]);
    }
}

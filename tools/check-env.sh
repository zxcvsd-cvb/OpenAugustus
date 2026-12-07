#!/usr/bin/env bash
# OpenAugustus 构建环境自检
set -uo pipefail

# 切到项目根目录（脚本位于 tools/ 下）
cd "$(dirname "$0")/.." || { echo "无法定位项目根目录"; exit 1; }

OK=0; FAIL=0
ok()   { echo "  [OK]   $1"; OK=$((OK+1)); }
fail() { echo "  [FAIL] $1"; FAIL=$((FAIL+1)); }
warn() { echo "  [WARN] $1"; }

echo "=========================================="
echo " OpenAugustus 构建环境自检"
echo "=========================================="
echo "目录: $(pwd)"
echo
echo "[1] Java"
if ! command -v java >/dev/null 2>&1; then
  fail "java 未安装或不在 PATH"
else
  JV=$(java -version 2>&1 | head -1)
  echo "      $JV"
  # 兼容 "1.8.0_504" 与 "8" 两种写法
  MAJ=$(java -version 2>&1 | head -1 | sed -n 's/.*version "\([0-9]*\)\.\([0-9]*\).*/\1/p')
  [ -z "$MAJ" ] && MAJ=$(java -version 2>&1 | head -1 | sed -n 's/.*version "\([0-9]*\)".*/\1/p')
  if [ "$MAJ" = "1" ]; then
    MIN=$(java -version 2>&1 | head -1 | sed -n 's/.*version "1\.\([0-9]*\).*/\1/p')
    MAJ=$MIN
  fi
  echo "      检测到 major = $MAJ"
  if [ "$MAJ" = "8" ]; then ok "Java 8"; else fail "需要 Java 8，当前 $MAJ（JDK 11+ 会编译失败）"; fi
fi
echo "      JAVA_HOME=${JAVA_HOME:-<未设置>}"
if [ -n "${JAVA_HOME:-}" ] && [ -x "$JAVA_HOME/bin/javac" ]; then
  echo "      javac: $($JAVA_HOME/bin/javac -version 2>&1)"
fi
echo
echo "[2] Maven"
if command -v mvn >/dev/null 2>&1; then
  echo "      $(mvn -v 2>&1 | head -1)"
  ok "Maven 可用"
else
  fail "mvn 未安装"
fi
echo
echo "[3] 必需文件"
for f in pom.xml libs/augustus-runtime-deps.jar src/main/java; do
  if [ -e "$f" ]; then
    if [ -f "$f" ]; then ok "$f ($(du -h "$f" 2>/dev/null | cut -f1))"; else ok "$f/"; fi
  else
    fail "$f 缺失"
  fi
done
echo
echo "[4] 内存"
if [ -r /proc/meminfo ]; then
  TOT=$(awk '/MemTotal/{printf "%.0f", $2/1024/1024}' /proc/meminfo)
  echo "      ${TOT} GB"
  if [ "$TOT" -ge 4 ]; then ok "内存充足（>=4GB）"; else warn "建议 >=4GB（编译需 -Xmx3072m）"; fi
fi
echo
echo "[5] 关键源码"
for f in \
  src/main/java/net/augustus/Augustus.java \
  src/main/java/net/augustus/modules/misc/NameProtect.java \
  src/main/java/net/augustus/utils/NameProtectHook.java \
  src/main/java/net/augustus/utils/shader/CustomBackgroundManager.java \
  src/main/java/net/augustus/ui/menu/BackgroundMenuTab.java \
  version/OpenAugustus-b4.23.3.json ; do
  if [ -f "$f" ]; then ok "$(basename "$f")"; else fail "$(basename "$f") 缺失"; fi
done
echo
echo "[6] 已删除内容确认（应全部为 0）"
VID=$(find src -name 'VideoBackgroundManager.java' 2>/dev/null | wc -l)
LOF=$(find src -name 'Lofity*.java' 2>/dev/null | wc -l)
BJD=$(find src -path '*org/bytedeco*' -name '*.java' 2>/dev/null | wc -l)
echo "      VideoBackground: $VID | Lofity: $LOF | bytedeco: $BJD"
if [ "$VID" = "0" ] && [ "$LOF" = "0" ]; then ok "删除干净"; else warn "发现残留，请检查"; fi
echo
echo "=========================================="
echo " 通过 $OK 项，失败 $FAIL 项"
if [ "$FAIL" = "0" ]; then
  echo " 环境就绪：mvn -B -DskipTests clean package"
  exit 0
else
  echo " 请先解决标记 FAIL 的问题"
  exit 1
fi

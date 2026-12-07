#!/usr/bin/env bash
# OpenAugustus 一键构建
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=========================================="
echo " OpenAugustus 构建"
echo "=========================================="

# Java 检查
if ! command -v java >/dev/null 2>&1; then
  echo "ERROR: java 未安装"; exit 1
fi
MAJ=$(java -version 2>&1 | head -1 | grep -oP '(?<=version ")1?\K[0-9]+' | head -1)
if [ "$MAJ" != "8" ]; then
  echo "ERROR: 需要 Java 8，当前 $MAJ"
  echo "       export JAVA_HOME=/path/to/jdk8 && export PATH=\$JAVA_HOME/bin:\$PATH"
  exit 1
fi

# 依赖检查
if [ ! -f libs/augustus-runtime-deps.jar ]; then
  echo "ERROR: libs/augustus-runtime-deps.jar 缺失"
  echo "       该文件 54MB，若用 git clone 未完整拉取，请重新拉取或从 Release 下载"
  exit 1
fi

echo "[1/2] 编译打包..."
if ! mvn -B -DskipTests -Dmaven.test.skip=true package; then
  echo ""
  echo "构建失败。若卡在 surefire，用离线方式："
  echo "  mvn -B -DskipTests compile"
  echo "  cd target/classes && jar cfm ../openaugustus-1.0.0.jar /tmp/MANIFEST.MF ."
  exit 1
fi

echo "[2/2] 产物："
ls -lh target/*.jar 2>/dev/null || echo "  (未找到 jar，检查 Maven 输出)"

echo ""
echo "完成。安装到启动器："
echo "  cp target/openaugustus-1.0.0.jar <versions>/OpenAugustus-b4.23.3/OpenAugustus-b4.23.3.jar"
echo "  cp version/OpenAugustus-b4.23.3.json <versions>/OpenAugustus-b4.23.3/"

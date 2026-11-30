#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -n "${AAT_JAVA_HOME:-}" ]]; then
  export JAVA_HOME="$AAT_JAVA_HOME"
elif [[ -x /Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home/bin/java ]]; then
  export JAVA_HOME=/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home
fi
[[ -z "${JAVA_HOME:-}" || -x "$JAVA_HOME/bin/java" ]] || { echo "Missing Java executable: $JAVA_HOME/bin/java" >&2; exit 1; }
[[ -z "${JAVA_HOME:-}" ]] || export PATH="$JAVA_HOME/bin:$PATH"
MVN="${AAT_MAVEN:-mvn}"
if ! command -v "$MVN" >/dev/null && [[ -x .local/apache-maven-3.9.9/bin/mvn ]]; then
  MVN="$PWD/.local/apache-maven-3.9.9/bin/mvn"
fi
command -v "$MVN" >/dev/null || { echo 'Missing Maven: set AAT_MAVEN to an installed mvn.' >&2; exit 1; }
[[ -x frontend/node_modules/.bin/vite ]] || { echo 'Missing frontend dependencies: provision frontend/node_modules with npm ci before rebuilding.' >&2; exit 1; }
(cd frontend && npm run build)
"$MVN" -o -f backend/pom.xml clean package
cp backend/target/demand-workbench-1.0.0.jar app/workbench.jar

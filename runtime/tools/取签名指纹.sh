#!/usr/bin/env bash
# 蛊仙传 · D 档 / 6b：取 release 签名证书 SHA-256，填进 gradle.properties 的
# QM_EXPECTED_SIGNATURE_SHA256（留空=不启用完整性校验）。
#
# 用法：bash tools/取签名指纹.sh qm-release.keystore qm
# 输出：纯小写 hex（64 位），无冒号，可直接粘贴。
set -euo pipefail
KS="${1:-qm-release.keystore}"
ALIAS="${2:-qm}"
if [ ! -f "$KS" ]; then echo "找不到 keystore：$KS" >&2; exit 1; fi
LINE="$(keytool -list -v -keystore "$KS" -alias "$ALIAS" 2>/dev/null | grep -i 'SHA256:' | head -1 || true)"
if [ -z "$LINE" ]; then echo "没读到 SHA256 指纹，检查 alias / 密码" >&2; exit 1; fi
echo "$LINE" | sed -E 's/.*SHA256:[[:space:]]*//I' | tr -d ' :' | tr 'A-F' 'a-f'

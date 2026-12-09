# 热更新目录（v0.1.0）

- `manifest.json`：版本清单 + RSA 签名（**唯一入口**，安卓启动时拉取）
- `<版本>.zip`：某次热更的前端资源包，由 `tools/生成热更新.py` 产出
- 私钥在 `tools/hotfix_keys/private.pem`，**绝不放到本目录、绝不进交付包**

## 出一次热更新

在 `青茅山/` 目录下执行：

```bash
python tools/生成热更新.py "修了主界面详情栏"
```

脚本会：读当前 manifest 版本 → 最后一位 +1（v0.1.0 → v0.1.1）→ 打包前端资源 →
逐文件 sha256 → 用私钥签 manifest → 覆盖 `hotfix/manifest.json` 并写出 `hotfix/v0.1.1.zip`。

把 `hotfix/` 整个目录同步到服务器 `/opt/qms/hotfix/` 即可，**不用重启 node、不用重新发 APK**。
玩家下次启动 App 会自动拉到新版本；若新版本启动异常，App 自动回退到 APK 内置 assets。

## 回滚 / 紧急停用

把 manifest 里的 `disabled` 设为 `true` 并重新签名（或执行 `python tools/生成热更新.py --disable`），
所有 App 会立即回退到 APK 内置前端。

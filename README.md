# 蛊仙传 · 联机版 v0.2.0

> 仓库 `zmlydml/lianji` · 基线 `main @ 1a83d336`（620 文件、完整历史，**非空仓**）。
> 本版由基于该 HEAD 的 `--binary` patch 应用而来，不含重建的 `.git`，不删历史、不 force。

- **部署入口**：[部署说明.md](部署说明.md)（apply→commit→push、出 APK、版本号、热修回流、回滚）
- **APK 资源**：`app/src/main/assets/`（根级，CI 定位 `.`）与
  `runtime/android/app/src/main/assets/`（新结构）**两套同源**，装上不依赖热更
- **CI**：`.github/workflows/build-apk.yml` —— push 到 `main` 自动构建 debug APK；
  配齐签名 Secrets 才额外出 release 与证书指纹（**不配不会失败**）
- **契约自检**：`python 契约/check_contract.py`（293 项 HARD）
- **可选开箱默认皮肤**：`python 开箱默认皮肤.py`（默认仍是原版，局内齿轮也能切）

版本号 **v0.2.0** / versionCode **19**。大寨内部 24 名贴图本版先不动。

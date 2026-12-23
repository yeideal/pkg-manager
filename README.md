# Pkg Manager

一套可以部署在自己服务器上的移动端安装包与版本发布管理工具。

我希望把 Android 和 iOS 的版本发布、构建记录、下载链接、历史版本和日常维护集中在一个轻量的管理后台，而不是依赖临时传文件和群消息。

## 功能

- 管理 Android APK、iOS IPA，区分正式与测试版本
- 上传和查看构建记录、版本历史、安装链接与二维码
- Jenkins 构建关联、CI 上传令牌、发布 Tag 和 Webhook 配置
- 历史版本保留、锁定、渠道包及构建附件

## Docker 部署

需要 Docker Engine（或 Docker Desktop）及 Compose V2，以及 openssl。推荐至少 4 GB 可用内存。

下载 [Releases](https://github.com/yeideal/pkg-manager/releases) 中的部署包，解压后：

```sh
sh setup.sh
docker compose up -d
```

打开 http://127.0.0.1:8089 。默认管理账号为 `admin`，初始密码位于自己生成的 `.env` 中。首次登录后可在后台修改密码。部署默认仅监听本机。镜像使用 GHCR，无需 GitHub 登录即可拉取公开发行版。

MySQL 和 S3 兼容对象存储均使用本地 Docker 数据卷持久化，不需要准备第三方云账户。首次启动可能需要几分钟。请不要删除 `.env` 或执行 `docker compose down -v`；后者会删除存储的数据。

### 局域网与 HTTPS

如果需要手机访问，请修改 `.env` 中的 `BIND_ADDRESS` 为局域网地址，按需设置 `PUBLIC_URL` 为最终服务器地址并重新运行 `docker compose up -d`。默认访问控制允许持有安装链接或访问站点的用户浏览并下载应用；管理操作需要登录。请仅在可信局域网、VPN 或经访问控制的 HTTPS 反向代理后部署。MySQL 与对象存储没有宿主机端口映射。

iOS 在线安装需要受设备信任的 HTTPS、有效签名和适用的 Apple 分发权限；Pkg Manager 不会签名应用或绕过系统限制。

### 升级与备份

保留相同的 Compose 项目名称及数据卷，备份 config、data、database、storage 及 `.env` 后将镜像版本切换为发行说明中对应的版本。运行 `docker compose pull && docker compose up -d`。不要覆盖已有密码或把配置文件提交到 GitHub。

[意见反馈](https://github.com/yeideal/pkg-manager/issues/new)（不要在公开 Issue 上传业务安装包、账号密码或真实设备信息）。

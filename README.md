# Pkg Manager

一套可以部署在自己服务器上的移动端安装包与版本发布管理工具。

我希望把 Android 和 iOS 的版本发布、构建记录、下载链接、历史版本和日常维护集中在一个轻量的管理后台，而不是依赖临时传文件和群消息。

## 功能

- 管理 Android APK、iOS IPA，区分正式与测试版本
- 上传和查看构建记录、版本历史、安装链接与二维码
- Jenkins 构建关联、CI 上传令牌、发布 Tag 和 Webhook 配置
- 历史版本保留、锁定、渠道包及构建附件

## 快速部署：Docker Compose（推荐）

需要 Docker Engine（或 Docker Desktop）、Compose V2、curl、unzip 与 openssl。建议至少 4 GB 可用内存。镜像支持 Linux amd64 / arm64（Mac 上 Docker Desktop 同样可以使用），无需 GitHub 登录。

```sh
mkdir pkg-manager && cd pkg-manager
curl -fL -o pkg-manager-deploy.zip https://github.com/yeideal/pkg-manager/releases/download/v2.0.1/pkg-manager-2.0.1-deploy.zip
unzip pkg-manager-deploy.zip
sh setup.sh
docker compose up -d
docker compose ps
```

打开 **http://127.0.0.1:8089**，管理后台为 **http://127.0.0.1:8089/admin**。默认账号 `admin`，初始密码在自己生成的 `.env` 文件中：

```sh
grep '^ADMIN_PASSWORD=' .env
```

首次启动时，Compose 自动准备 MySQL、S3 兼容对象存储、应用配置与数据卷，无需第三方云账号。首次拉镜像和初始化数据库可能需要几分钟。请不要删除 `.env` 或执行 `docker compose down -v`；后者会删除持久化数据。

**同一台电脑运行多个独立实例：** 仅换一个目录并不能隔离实例，因为默认 Compose 项目名是 `pkg-manager`。在第二个全新目录解压、运行 `sh setup.sh` 后，将该目录 `.env` 中的 `HTTP_PORT` 从 `8089` 改为未占用的端口（例如 `8090`），并始终使用独立项目名：

```sh
docker compose -p pkg-manager-demo up -d
docker compose -p pkg-manager-demo ps
```

然后访问 `http://127.0.0.1:8090/admin`。后续停止、升级或查看日志也应保留相同的 `-p pkg-manager-demo` 参数。不要在已有实例所在目录重新生成密码；密码和数据卷应一起备份。

## Docker run：接入已有 MySQL 和 S3（进阶）

应用镜像本身不包含数据库和对象存储。如果已经有运行中的 MySQL 8 与 S3 兼容存储（如 MinIO），先创建独立数据库 `pkg_manager`、数据库账号、私有 S3 存储桶 `packages` 和对应读写凭据。确保容器能够访问这两个服务。下面假设它们已在名为 `my-services` 的 Docker 网络中，网络别名为 `mysql` 和 `storage`（S3 API 端口 9000）；按实际情况替换。

在本机创建 `key.conf`，将所有占位符替换为自己的值，文件不要提交到 GitHub：

```properties
db-url=jdbc:mysql://mysql:3306/pkg_manager?serverTimezone=UTC
db-name=pkg_manager
db-user=YOUR_DB_USER
db-password=YOUR_DB_PASSWORD
minio.endpoint=http://storage:9000
minio.access-key=YOUR_S3_ACCESS_KEY
minio.secret-key=YOUR_S3_SECRET_KEY
minio.bucket=packages
admin.username=admin
admin.password=YOUR_LONG_RANDOM_PASSWORD
```

初始化命名卷（重复执行不会覆盖已有配置），然后启动：

```sh
chmod 600 key.conf
docker pull ghcr.io/yeideal/pkg-manager:2.0.1
docker volume create pkg-manager-config
docker volume create pkg-manager-data

docker run --rm -i --user 0:0 \
  -v pkg-manager-config:/app/config \
  -v pkg-manager-data:/app/data \
  --entrypoint /bin/sh ghcr.io/yeideal/pkg-manager:2.0.1 -ec '
    umask 077
    mkdir -p /app/config /app/data/packages
    if [ ! -e /app/config/key.conf ]; then cat > /app/config/key.conf; fi
    chown 10001:10001 /app/config /app/config/key.conf /app/data /app/data/packages
    chmod 700 /app/config
    chmod 600 /app/config/key.conf
  ' < key.conf

docker run -d --name pkg-manager --restart unless-stopped \
  --network my-services \
  -p 127.0.0.1:8089:8080 \
  -e APP_STORAGE_MIGRATE_ICONS=false \
  -v pkg-manager-config:/app/config \
  -v pkg-manager-data:/app/data \
  ghcr.io/yeideal/pkg-manager:2.0.1
```

如果数据库或对象存储在其他主机上，把配置里的主机名和端口调整为容器可达的实际地址。不要将数据库或对象存储管理端口暴露到公网。生产环境使用受信任的 TLS。

## 快速接入 Jenkins / 其他 CI

1. 在管理后台的 Jenkins 配置区域生成 **CI 上传令牌**。
2. 在 Jenkins Credentials 中把令牌保存为 Secret text（例如凭据 ID `pkg-ci-token`）；其他 CI 使用同等的加密 Secret。不要写到仓库或日志中。
3. 构建完成后执行以下上传命令（`PKG_MANAGER_URL` 应是 CI 机器能够访问的服务地址，不是容器外不可见的 localhost）：

```sh
# APK、IPA 都可以；先发布到测试版本，确认后再使用 release
curl -fsS "${PKG_MANAGER_URL}/api/ci/builds?releaseType=test" \
  -H "Authorization: Bearer ${PKG_CI_TOKEN}" \
  -F "file=@${APK_OR_IPA_PATH}" \
  -F "jobName=${JOB_NAME}" \
  -F "buildNumber=${BUILD_NUMBER}" \
  -F "gitCommit=${GIT_COMMIT:-}" \
  -F "gitBranch=${GIT_BRANCH:-}"
```

上传成功后在后台选择对应应用查看版本、构建信息及安装链接。正式版本将 `releaseType=test` 改为 `release`；如需上传加固包，可增加 `-F "hardened=@path/to/hardened.apk"`。iOS 包应当由现有签名流程产生。

### 局域网与 HTTPS

如果需要手机访问，请修改 `.env` 中的 `BIND_ADDRESS` 为局域网地址，按需设置 `PUBLIC_URL` 为最终服务器地址并重新运行 `docker compose up -d`。默认访问控制允许持有安装链接或访问站点的用户浏览并下载应用；管理操作需要登录。请仅在可信局域网、VPN 或经访问控制的 HTTPS 反向代理后部署。MySQL 与对象存储没有宿主机端口映射。

iOS 在线安装需要受设备信任的 HTTPS、有效签名和适用的 Apple 分发权限；Pkg Manager 不会签名应用或绕过系统限制。

### 升级与备份

保留相同的 Compose 项目名称及数据卷，备份 config、data、database、storage 及 `.env` 后将镜像版本切换为发行说明中对应的版本。运行 `docker compose pull && docker compose up -d`。不要覆盖已有密码或把配置文件提交到 GitHub。

[意见反馈](https://github.com/yeideal/pkg-manager/issues/new)（不要在公开 Issue 上传业务安装包、账号密码或真实设备信息）。

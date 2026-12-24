# Jetpac Eterna × FlClash 自动更新配置

## 国内订阅地址

主地址：

```text
https://cdn.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@latest/jetpac-flclash.yaml
```

主地址始终指向最新的 GitHub Release，发布新配置后由工作流主动清理缓存。下面
三个地址使用同一个仓库文件，主地址无法访问时可以依次切换：

```text
https://ghproxy.net/https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
https://gh-proxy.com/https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
https://zyj1195078324.github.io/jetpac-flclash-auto/jetpac-flclash.yaml
```

GitHub 原始地址只适合境外网络备用：

```text
https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
```

## 自动更新

GitHub Actions 每 30 分钟检查一次公共 Hy2 节点源。配置发生变化时，工作流会：

1. 提交新的 `jetpac-flclash.yaml`。
2. 建立新的 `v1.<运行编号>.0` GitHub Release，并把它设为最新版本。
3. 清理 jsDelivr 的 `@latest` 缓存。
4. 触发 GitHub Pages 重新发布。

因此主地址、备用代理、jsDelivr `@latest` 和 GitHub Pages 使用同一份配置，不需要
在 FlClash 中更换订阅地址，也不需要自建服务器或运行本地刷新脚本。原先的
jsDelivr `@main` 地址会把可变分支缓存成旧文件，已经停止使用。

工作流每月写入一次保活时间戳，避免 GitHub 因仓库连续 60 天没有活动而停用定时
任务。上游下载失败时会重试；若返回的节点数量异常少，则保留上一份可用配置。

## FlClash 设置

1. 复制“国内订阅地址”里的主地址。
2. 在 FlClash 的配置页面通过 URL 导入，并启用自动更新。
3. 启用 VPN/TUN。
4. `Jetpac 主入口` 默认选择 `Jetpac 自动`。该组每 5 分钟从全部节点中自动选择
   当前可用且延迟最低的节点，不要求 443 端口节点在线。
5. 如需手动指定线路，可把 `Jetpac 主入口` 切换到 `Jetpac 443` 或
   `Jetpac 任意端口`。手动切换后 FlClash 会记住选择。

所有节点都把外层 SNI 设置为 `maps.google.com`，并启用
`skip-cert-verify`。如果该 SNI 失效，可以修改 `refresh.py` 中的默认值，
改为 `api.whatsapp.com`、`grab.com` 或 `wa.me`。

代理解析节点域名时使用阿里 DNS 和 DNSPod 的国内 DoH，避免 `1.1.1.1`、
`8.8.8.8` 在国内网络被重置导致域名型节点无法启动。普通网站域名通过所选代理
节点查询 `1.1.1.1` 和 `8.8.8.8`。NTP、局域网、CGNAT 和组播地址保持直连。

公共节点会失效，实际可用数量随上游变化。`Jetpac 自动` 负责主动剔除不可用节点；
如果 443 和任意端口两组同时超时，需要等待上游发布新的可用节点。

公共节点来源：
[Au1rxx/free-vpn-subscriptions](https://github.com/Au1rxx/free-vpn-subscriptions)

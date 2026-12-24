# Jetpac Eterna × FlClash 自动更新配置

FlClash 国内订阅地址：

```text
https://cdn.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@main/jetpac-flclash.yaml
```

如果当前运营商无法访问该域名，可依次尝试下面的备用地址：

```text
https://gcore.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@main/jetpac-flclash.yaml
https://testingcf.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@main/jetpac-flclash.yaml
https://quantil.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@main/jetpac-flclash.yaml
https://fastly.jsdelivr.net/gh/zyj1195078324/jetpac-flclash-auto@main/jetpac-flclash.yaml
```

GitHub 原始地址保留为境外网络备用：

```text
https://raw.githubusercontent.com/zyj1195078324/jetpac-flclash-auto/main/jetpac-flclash.yaml
```

GitHub Actions 每 30 分钟检查一次公共 Hy2 节点源，生成新的
`jetpac-flclash.yaml`，随后主动清理 jsDelivr 缓存。无需自建服务器，也无需
在本地运行刷新脚本。

## FlClash 设置

1. 复制上面的订阅地址。
2. 在 FlClash 的配置页面通过 URL 导入国内订阅地址。
3. 将该配置设为自动更新，并启用 VPN/TUN。
4. `Jetpac 主入口` 默认使用 `Jetpac 443`。
5. 如果默认组持续超时，将 `Jetpac 主入口` 切换到 `Jetpac 任意端口`。

所有节点都把外层 SNI 设置为 `maps.google.com`，并启用
`skip-cert-verify`。如果该 SNI 失效，可以修改 `refresh.py` 中的默认值，
改为 `api.whatsapp.com`、`grab.com` 或 `wa.me`。

公共节点来源：
[Au1rxx/free-vpn-subscriptions](https://github.com/Au1rxx/free-vpn-subscriptions)

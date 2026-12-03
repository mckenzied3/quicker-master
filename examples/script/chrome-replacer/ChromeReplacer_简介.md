# Chrome 替换器

有时 Chrome 更新后需要手动把准备好的 `new_chrome.exe` 换上去，每次都要关浏览器、找目录、改文件名、留备份，既麻烦又容易出错。所以我做了这个动作：把待替换的文件放进 Chrome 安装目录，点一下就能完成结束进程、备份、替换和回滚。

## 功能

- 自动检测 Chrome 安装目录：优先正在运行的 Chrome 所在目录，其次 `Program Files`、`Program Files (x86)`、`%LOCALAPPDATA%`，最后读取注册表 `App Paths\chrome.exe`。也可通过 `appDir` 变量手动指定。
- 自动查找 `new_chrome.exe`：既支持单个文件，也支持同名文件夹（文件夹内优先取 `new_chrome.exe`，其次 `chrome.exe`）。
- 结束该目录下的 `chrome.exe` / `chrome_proxy.exe` 进程，最多重试 15 次。
- 先把原 `chrome.exe` 备份为 `chrome.exe.bak`（已存在则加时间戳），再复制新文件。
- 复制失败自动回滚；成功、失败均有明确结果提示。
- 替换成功后自动打开 Chrome。
- 目录可写时无需提权（适合 `%LOCALAPPDATA%` 下的用户级安装）；写入 `Program Files` 等受保护目录时会自动请求管理员权限。

## 使用说明

1. 把 `new_chrome.exe`（或包含它的文件夹）放到 Chrome 的 `Application` 目录。
2. 运行本动作，等待提示。
3. 确认 Chrome 能正常启动后，可删除 `chrome.exe.bak` 备份。

> 注意：替换前会强制结束 Chrome，请先保存网页中的未提交内容。

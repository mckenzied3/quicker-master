# 模块速查（176 个内置模块）

> ⚠ 本页参数表来自 **2.x** 目录。用 1.4x（如 1.45.5）时一律加 `--v1`：
> `qk.py show sys:notify --v1`，差异用 `qk.py diff sys:notify`。
> 典型差别：1.x 的 `sys:notify` 只有 `type/msg/maxLines/style/clickAction`（没有 `title`/`placement`）。

权威数据是 `data/catalog.json`（官方模块目录快照，含每个参数的类型、取值模式、默认值、枚举候选）。
写作时**永远先查再写**，别凭记忆拼参数名：

```bash
cd ~/.dsh/skills/quicker-action
python3 scripts/qk.py categories                 # 14 个分类的模块数
python3 scripts/qk.py search 剪贴板              # 按中文名/key/说明搜
python3 scripts/qk.py list --category Flow       # 按分类列
python3 scripts/qk.py show sys:each sys:notify   # 看完整参数表（含枚举与输出）
python3 scripts/qk.py enum sys:notify type       # 只看某个参数的候选值
```

## 分类一览

| 分类 | 数量 | 代表模块 |
| --- | ---: | --- |
| 第三方软件交互 | 27 | `sys:excelreadwrite`、`sys:officehelper`、`sys:uiautomation`、`sys:photoshopcontrol` |
| Windows系统 | 24 | `sys:windowOperations`、`sys:getWindowTitle`、`sys:getCurrentTime`、`sys:getSelectedFiles` |
| 程序流程 | 15 | `sys:if`、`sys:each`、`sys:repeat`、`sys:group`、`sys:subprogram`、`sys:csscript` |
| 图片处理 | 15 | `sys:screenCapture`、`sys:imgProcess`、`sys:readQrCode`、`sys:searchBmp` |
| 基础 | 14 | `sys:notify`、`sys:MsgBox`、`sys:openUrl`、`sys:run`、`sys:comment` |
| 计算与比较 | 14 | `sys:assign`、`sys:compute`、`sys:listOperations`、`sys:dictOperations` |
| 网络服务 | 14 | `sys:http`、`sys:download`、`sys:basic-ocr`、`sys:aiText` |
| 界面组件 | 13 | `sys:form`、`sys:showmenu`、`sys:custompanel`、`sys:showWaitWin` |
| 系统操作 | 11 | `sys:playSound`、`sys:activateProcessMainWindow`、`sys:virtualDesktop` |
| 文本处理 | 11 | `sys:stringProcess`、`sys:formatString`、`sys:regexExtract`、`sys:jsonExtract` |
| AI | 7 | `sys:aiText`、`sys:aiVision`、`sys:aiExtract`、`sys:askAi` |
| 剪贴板操作 | 5 | `sys:getClipboardText`、`sys:writeClipboard` |
| 等待 | 4 | `sys:delay`、`sys:waitWindow`、`sys:waitKeyboard`、`sys:waitClipboardChange` |
| 键鼠输入 | 2 | `sys:keyInput`、`sys:sendKeys` |

## 常用模块（参数已核对）

下面只列高频参数；`qk.py show` 里的完整清单才是准。

### 流程与结构

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:if` | 如果/否则 | `condition` | — （配 `IfSteps`/`ElseSteps`） |
| `sys:simpleIf` | 如果 | `condition` | — （只有 `IfSteps`，用来串 else-if） |
| `sys:each` | 每个 | `input`(List)、`useMultiThread`、`threadDelay` | `item`、`count`、`isSuccess` |
| `sys:repeat` | 重复 | `count`、`startIndex`、`stopCondition`、`repeatDelayMs` | `count`(当前序号) |
| `sys:group` | 步骤组 | `skipErr`、`useMultiThread`、`waitAny` | `isSuccess`、`errorMessage` |
| `sys:break` / `sys:continue` | 跳出/跳过 | — | — |
| `sys:stop` | 停止(return) | `method`(`default`/`forcestop`)、`isError`、`return`、`showMessage` | — |
| `sys:delay` | 等待时间 | `delayMs`、`monitorWaitWin` | — |
| `sys:comment` | 注释 | `note` | — |
| `sys:subprogram` | 运行子程序 | `subProgram`(名称)、`var:<入参名>` | `var:<出参名>` |
| `sys:runAction` | 运行或停止动作 | `type`(`StartAction`/`StopAction`/…)、`actionId`、`inputParam`、`wait` | `isSuccess`、`output`、`count` |

### 交互与提示

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:notify` | 提示消息 | `type`(`Success`/`Info`/`Warning`/`Error`/`WindowsToast`)、`msg`、`title`、`placement`(`BottomCenter` 等) | — |
| `sys:MsgBox` | 弹窗 | `operation`(`default`/`custom`)、`message`、`title`、`icon`、`buttons`(`OK`/`OKCancel`/`YesNo`) | `result`、`okOrYes` |
| `sys:userInput` | 用户输入 | `type`(`text`/`multiline`/`number`/`date_time`)、`prompt`、`defaultValue`、`isRequired`、`submitWithReturn` | `textValue`、`numberValue`、`isSuccess`、`isEmpty` |
| `sys:select` | 用户选择 | `type`(`single`/`multi`)、`prompt`、`items`（每行 `显示文本|值`）、`defaultValue`、`showFilter` | `textValue`、`selectedIndex`、`multiSelected` |
| `sys:showmenu` | 显示菜单 | `operation`(`contextmenu`/`toolbar`)、`menuData`、`maxDirectItems` | `selectedItem`、`selectedItemData` |
| `sys:form` | 多字段表单 | `formDef`、`dictVar`、`title` | `isSuccess`、`button` |

### 剪贴板 / 文本

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:getClipboardText` | 获取剪贴板文本 | `format`(`UnicodeText`/`Html`/…)、`waitMs` | `output`、`isSuccess` |
| `sys:writeClipboard` | 写入剪贴板 | `type`(`auto`/`text`/`html`/`image`)、`input`(**UseVar**)、`text`、`imageVar`(**UseVar**) | `isSuccess` |
| `sys:getClipboardFiles` | 剪贴板文件列表 | — | `output`(List) |
| `sys:stringProcess` | 文本处理 | `data`、`method`(大小写/截取/编码转换…)、`start`、`length` | `output` |
| `sys:formatString` | 组合成文本 | `formatString`(`{0}{1}`)、`p0`…`p4` | `output` |
| `sys:strReplace` | 替换文本 | `input`、`old`、`new`、`useRegex`、`ignoreCase` | `output` |
| `sys:splitString` | 拆分为列表 | `data`、`separator`、`removeEmpty` | `output`(List) |
| `sys:joinList` | 列表合成文本 | `list`、`separator` | `output` |
| `sys:regexExtract` | 正则提取 | `data`、`pattern`、`getGroup` | `matches`、`match1`…（注意输出名末尾有空格，见 show） |
| `sys:jsonExtract` | 提取JSON | `data`、`p0`…`p4`（如 `data.items[0].name`） | `v0`…`v4`、`rootToken` |
| `sys:textCounter` | 字数统计 | `content` | `char`、`line`、`cnChar` |

### 文件与状态

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:readFile` | 读取文件 | `path`、`type`(`text`/`image`)、`encoding` | `txt`、`image` |
| `sys:WriteTextFile` | 写入文本文件 | `content`、`filePath`、`encoding`、`appendMode` | `isSuccess` |
| `sys:checkPathExists` | 检查路径/文件信息 | `path` | `isExists`、`fileLength`、`sha256hash` 等 |
| `sys:fileOperation` | 文件/目录操作 | `type`(`copyInto`/`moveInto`/`rename`…)、`path`、`dstPath` | `isSuccess`、`files` |
| `sys:pathExtraction` | 路径信息/生成路径 | `operation`(`getInfo`/`changeExt`/`combine`…)、`path` | `resultPath`、`name`、`ext` |
| `sys:stateStorage` | 状态存取 | `type`(`readActionState`/`saveActionState`/`readGlobalState`/`saveGlobalState`…)、`key`、`value` | `value`、`isEmpty` |
| `sys:zip` | Zip 压缩/解压 | `type`(`Zip`/`Unzip`)、`sourcePath`、`targetZipFile` | `resultPath` |

### 键鼠 / 窗口 / 系统

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:keyInput` | 模拟按键A（录入） | `keys`(Keyboard类型)、`repeat`、`interval` | — |
| `sys:sendKeys` | 模拟按键B（参数） | `keys`（`{Ctrl}c` 风格） | — |
| `sys:mouse` | 鼠标输入 | `type`(`click`/`moveTo`/`dbclick`…)、`btn`、`x`、`y`、`xy` | `isSuccess` |
| `sys:windowOperations` | 窗口操作 | `type`(`move`/`setTopmost`/…)、`hWnd`、`x`、`y`、`width`、`height` | `isSuccess` |
| `sys:getWindowTitle` | 窗口信息/查找窗口 | `which`(`foreground`/`selectWindow`…)、`windowName`、`procIdOrName` | `handle`、`output`、`rect` |
| `sys:getSelectedFiles` | 选择的文件 | `operation`(`getSelection`)、`waitMs`、`sortType` | `files`、`firstFile`、`fileCount` |
| `sys:getCurrentTime` | 获取日期时间 | `source`(`currTime`)、`format`、`addDays` | `output`、`strValue`、`timeStamp` |
| `sys:getSysInfo` | 系统/动作信息 | — | `quickerVersion`、`actionName`、`textParam`、`actionDataDirectory` |

### 网络 / AI / 脚本

| key | 名称 | 常用输入 | 主要输出 |
| --- | --- | --- | --- |
| `sys:http` | HTTP请求 | `url`、`method`(`GET`/`POST`/…)、`header`、`bodyType`、`body`、`resultType` | `statusCode`、`content`、`respHeaders` |
| `sys:download` | 下载文件 | `url`、`savePath`、`saveName` | `savedPath` |
| `sys:basic-ocr` | 基础OCR | `operation`、`imgVar`、`lang` | `content`、`textList` |
| `sys:aiText` | AI 文本处理 | `operation`(`custom`/`summarize`/`translate`…)、`text`、`instructions` | `result` |
| `sys:aiVision` | AI 图片理解 | `image`、`question` | `result` |
| `sys:aiExtract` | AI 结构化提取 | `text`、`jsonSchema`、`instructions` | `resultObject`、`resultJson` |
| `sys:csscript` | 运行C#代码 | `script`、`mode`、`paramValue`、`reference` | `resp`、`rtn` |
| `sys:jsscript` | 运行JS代码 | `script`、`allClr` | `return` |
| `sys:pythonscript` | 运行Python代码 | `script`、`pythonPath` | `isSuccess` |
| `sys:runScript` | 运行脚本 | `script`、`type`(`CMD_K`/`BAT`/`PS`…)、`workingDir` | `stdout`、`stderr` |
| `sys:inputScript` | 多步骤输入 | `data`（`input:`/`sendkeys:`/`delay:`/`hotkey:` 逐行） | `isSuccess` |

## 选型规则

1. **能用一个模块解决就不用脚本**。`sys:stringProcess` / `sys:strReplace` / `sys:regexExtract` 覆盖大部分文本需求。
2. 需要多行逻辑、复杂解析、调用 .NET：`sys:csscript`，返回值经 `resp` / `rtn` 输出。
3. 要操作 Excel / Office / 浏览器：优先 `sys:excelreadwrite`、`sys:officehelper`、`sys:webview2`，别用键鼠硬点。
4. 界面自动化能用控件就不要坐标：`sys:uiautomation`（XPATH）优于 `sys:mouse` 点坐标。
5. `isRisky: true` 的模块（`sys:askAi`、`sys:csscript`、`sys:csharpFileApp`）会产生外部副作用或发送数据，动作说明里要写清。

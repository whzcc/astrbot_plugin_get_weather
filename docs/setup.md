# 天气查询配置

## 插件视图配置 JWT（最推荐）

**1. 获取 API Host 和开发者 ID**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」记下 **开发者 ID**，再复制自己的 **API Host**。只复制域名，图中均为示例。

![获取 API Host 和开发者 ID](fields.png)

**2. 打开插件视图**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点显示器图标「打开视图」。

![打开插件视图](entry.png)

**3. 生成密钥对**

选 **JWT**，粘贴 API Host，点「生成密钥对」。

![生成密钥对](wizard.png)

**4. 复制公钥**

点「复制公钥」，保留向导页面。

![复制公钥](copy.png)

**5. 打开项目**

在新标签页打开[和风天气项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。没有项目时先创建一个。

![打开项目](projects.png)

**6. 创建凭据**

在「凭据」下点「创建凭据」。先别复制项目 ID，以免覆盖公钥。

![创建凭据](project.png)

**7. 填写凭据**

填写名称，选 **JSON Web Token**，在「上传公钥」粘贴刚复制的完整公钥。保留「启用全部API」可直接点「保存」。

![填写凭据](permissions.png)

**8. 仅选「指定API」时操作**

若已保存，跳过此步。否则点「0个API」，勾选 **GeoAPI** 和 **天气预报**，点「确认」后保存。

![仅选「指定API」时操作](scope.png)

**9. 找到项目 ID 和凭据 ID**

在项目详情中找到 **项目 ID**，再找到刚创建的 JWT **凭据 ID**。保留页面，下一步逐项复制。

![找到项目 ID 和凭据 ID](jwt-detail.png)

**10. 填入三个 ID**

回到向导，依次填入设置页的 **开发者 ID**、项目详情的 **项目 ID** 和新凭据的 **凭据 ID**。点「测试连接」。

![填入三个 ID](ids.png)

**11. 保存配置**

看到「连接成功」后，点「保存配置」。

![保存配置](tested.png)

**12. 确认保存成功**

看到「配置已保存」后即可关闭向导。

![确认保存成功](saved.png)

**13. 验证查询**

在聊天窗口发送 `/天气 广州`，收到预报图即配置成功。下图使用模拟天气数据。

![验证查询](result.png)

## AstrBot 原生面板配置 JWT（推荐）

**1. 获取 API Host 和开发者 ID**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」记下 **开发者 ID**，再复制自己的 **API Host**。只复制域名，图中均为示例。

![获取 API Host 和开发者 ID](fields.png)

**2. 打开原生配置**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点「配置」。

![打开原生配置](config.png)

**3. 首次保存**

粘贴 API Host，选择 **jwt**。三个 ID、私钥和 API Key 留空，点「保存」。

![首次保存](native.png)

**4. 复制公钥**

在 AstrBot「日志」搜索 `Weather JWT 公钥`。从 `-----BEGIN PUBLIC KEY-----` 复制到 `-----END PUBLIC KEY-----`，包含首尾两行。

![复制公钥](log.png)

**5. 打开项目**

在新标签页打开[和风天气项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。没有项目时先创建一个。

![打开项目](projects.png)

**6. 创建凭据**

在「凭据」下点「创建凭据」。先别复制项目 ID，以免覆盖公钥。

![创建凭据](project.png)

**7. 填写凭据**

填写名称，选 **JSON Web Token**，在「上传公钥」粘贴刚复制的完整公钥。保留「启用全部API」可直接点「保存」。

![填写凭据](permissions.png)

**8. 仅选「指定API」时操作**

若已保存，跳过此步。否则点「0个API」，勾选 **GeoAPI** 和 **天气预报**，点「确认」后保存。

![仅选「指定API」时操作](scope.png)

**9. 找到项目 ID 和凭据 ID**

在项目详情中找到 **项目 ID**，再找到刚创建的 JWT **凭据 ID**。保留页面，下一步逐项复制。

![找到项目 ID 和凭据 ID](jwt-detail.png)

**10. 填入三个 ID**

重新打开 AstrBot 天气插件的「配置」，依次填入设置页的 **开发者 ID**、项目详情的 **项目 ID** 和新凭据的 **凭据 ID**。私钥和 API Key 留空，再点「保存」。

![填入三个 ID](refill.png)

**11. 验证查询**

在聊天窗口发送 `/天气 广州`，收到预报图即配置成功。下图使用模拟天气数据。

![验证查询](result.png)

## 插件视图配置 API Key（和风天气不推荐）

**1. 获取 API Host**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」复制自己的 **API Host**。只复制域名，图中均为示例。

![获取 API Host](host.png)

**2. 打开插件视图**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点显示器图标「打开视图」。

![打开插件视图](entry.png)

**3. 填入 API Host**

选 **API Key**，粘贴 API Host。先不要保存，保留这个页面。

![填入 API Host](api-host.png)

**4. 打开项目**

在新标签页打开[和风天气项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。没有项目时先创建一个。

![打开项目](projects.png)

**5. 创建凭据**

在「凭据」下点「创建凭据」。

![创建凭据](project.png)

**6. 填写凭据**

填写名称，选 **API KEY**。保留「启用全部API」可直接点「保存」。

![填写凭据](key.png)

**7. 仅选「指定API」时操作**

若已保存，跳过此步。否则点「0个API」，勾选 **GeoAPI** 和 **天气预报**，点「确认」后保存。

![仅选「指定API」时操作](scope.png)

**8. 复制密钥**

找到新凭据的 **API Key**，复制密钥值。凭据 ID 无需填写。

![复制密钥](key-detail.png)

**9. 填入 API Key**

回到向导，粘贴 API Key，点「测试连接」。

![填入 API Key](api.png)

**10. 保存配置**

看到「连接成功」后，点「保存配置」。

![保存配置](tested.png)

**11. 确认保存成功**

看到「配置已保存」后即可关闭向导。

![确认保存成功](saved.png)

**12. 验证查询**

在聊天窗口发送 `/天气 广州`，收到预报图即配置成功。下图使用模拟天气数据。

![验证查询](result.png)

## AstrBot 原生面板配置 API Key（和风天气不推荐）

**1. 获取 API Host**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」复制自己的 **API Host**。只复制域名，图中均为示例。

![获取 API Host](host.png)

**2. 打开原生配置**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点「配置」。

![打开原生配置](config.png)

**3. 填入 API Host**

粘贴 API Host，身份认证方式选 **api_key**。先不要保存，保留这个页面。

![填入 API Host](direct-host.png)

**4. 打开项目**

在新标签页打开[和风天气项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。没有项目时先创建一个。

![打开项目](projects.png)

**5. 创建凭据**

在「凭据」下点「创建凭据」。

![创建凭据](project.png)

**6. 填写凭据**

填写名称，选 **API KEY**。保留「启用全部API」可直接点「保存」。

![填写凭据](key.png)

**7. 仅选「指定API」时操作**

若已保存，跳过此步。否则点「0个API」，勾选 **GeoAPI** 和 **天气预报**，点「确认」后保存。

![仅选「指定API」时操作](scope.png)

**8. 复制密钥**

找到新凭据的 **API Key**，复制密钥值。凭据 ID 无需填写。

![复制密钥](key-detail.png)

**9. 填入 API Key**

回到原生配置，三个 JWT ID 和私钥留空，在 API Key 栏粘贴密钥值，点「保存」。

![填入 API Key](direct.png)

**10. 验证查询**

在聊天窗口发送 `/天气 广州`，收到预报图即配置成功。下图使用模拟天气数据。

![验证查询](result.png)

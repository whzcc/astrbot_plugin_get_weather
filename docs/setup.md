# 天气查询配置

## 插件视图配置 JWT（最推荐）

**1. 获取 API Host 和开发者 ID**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」中复制 **API Host**（只复制域名），同时记下 **开发者 ID**。

![获取 API Host 和开发者 ID](fields.png)

**2. 打开天气插件视图**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点击显示器图标 ①「打开视图」。

![打开天气插件视图](entry.png)

**3. 生成密钥对**

在「天气服务配置」中选 **JWT**，粘贴 API Host，点「生成密钥对」。

![生成密钥对](wizard.png)

**4. 复制公钥**

点「复制公钥」，保留向导页面。

![复制公钥](copy.png)

**5. 获取项目 ID**

打开[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。如果还没有项目，先创建一个项目再打开。记下 **项目 ID**，在「凭据」下点「创建凭据」。

![获取项目 ID](project.png)

**6. 创建 JWT 凭据**

填写凭据名称，选择 **JSON Web Token**，在「上传公钥」粘贴刚复制的公钥。保留「启用全部API」即可。若选「指定API」，点「0个API」，勾选「GeoAPI」和「天气预报」，点「确认」。点「保存」，复制新凭据的 **凭据 ID**。

![创建 JWT 凭据](permissions.png)

**7. 填入三个 ID 并保存**

回到 AstrBot「天气服务配置」，依次填入 **开发者 ID、项目 ID、凭据 ID**。点「测试连接」，成功后点「保存配置」。

![填入三个 ID 并保存](ids.png)

**8. 验证查询**

在机器人聊天窗口发送 `/天气 广州`，收到广州天气预报图即配置成功。

## AstrBot 原生面板配置 JWT（推荐）

**1. 获取 API Host 和开发者 ID**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」中复制 **API Host**（只复制域名），同时记下 **开发者 ID**。

![获取 API Host 和开发者 ID](fields.png)

**2. 打开天气插件配置**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点击蓝色按钮 ②「配置」。

![打开天气插件配置](entry.png)

**3. 首次保存**

填入 API Host，身份认证方式选 **jwt**。三个 ID、私钥和 API Key 都留空，点「保存」。

![首次保存](native.png)

**4. 从日志复制公钥**

打开 AstrBot「日志」，搜索 `Weather JWT 公钥`。复制从 `-----BEGIN PUBLIC KEY-----` 到 `-----END PUBLIC KEY-----` 的完整三行，包含首尾两行。

![从日志复制公钥](log.png)

**5. 获取项目 ID**

打开[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。如果还没有项目，先创建一个项目再打开。记下 **项目 ID**，在「凭据」下点「创建凭据」。

![获取项目 ID](project.png)

**6. 创建 JWT 凭据**

填写凭据名称，选择 **JSON Web Token**，在「上传公钥」粘贴刚复制的公钥。保留「启用全部API」即可。若选「指定API」，点「0个API」，勾选「GeoAPI」和「天气预报」，点「确认」。点「保存」，复制新凭据的 **凭据 ID**。

![创建 JWT 凭据](permissions.png)

**7. 填入三个 ID 并保存**

重新打开 AstrBot 天气插件的「配置」，依次填入 **开发者 ID、项目 ID、凭据 ID**。私钥继续留空，再点一次「保存」。

![填入三个 ID 并保存](refill.png)

**8. 验证查询**

在机器人聊天窗口发送 `/天气 广州`，收到广州天气预报图即配置成功。

## 插件视图配置 API Key（和风天气不推荐）

**1. 获取 API Host**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」中复制 **API Host**（只复制域名）。

![获取 API Host](fields.png)

**2. 打开和风天气项目**

打开[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。如果还没有项目，先创建一个项目再打开。在「凭据」下点「创建凭据」，项目 ID 无需填写。

**3. 获取 API Key**

填写凭据名称，选择 **API KEY**。保留「启用全部API」即可。若选「指定API」，点「0个API」，勾选「GeoAPI」和「天气预报」，点「确认」。点「保存」，复制 **API Key 密钥值**，不要复制凭据 ID。

![获取 API Key](key.png)

**4. 打开天气插件视图**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点击显示器图标 ①「打开视图」。

![打开天气插件视图](entry.png)

**5. 填写并保存**

在「天气服务配置」中选 **API Key**，填入 API Host 和 API Key。点「测试连接」，成功后点「保存配置」。

![填写并保存](api.png)

**6. 验证查询**

在机器人聊天窗口发送 `/天气 广州`，收到广州天气预报图即配置成功。

## AstrBot 原生面板配置 API Key（和风天气不推荐）

**1. 获取 API Host**

登录[和风天气设置](https://console.qweather.com/setting)，在「开发者信息」中复制 **API Host**（只复制域名）。

![获取 API Host](fields.png)

**2. 打开和风天气项目**

打开[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称。如果还没有项目，先创建一个项目再打开。在「凭据」下点「创建凭据」，项目 ID 无需填写。

**3. 获取 API Key**

填写凭据名称，选择 **API KEY**。保留「启用全部API」即可。若选「指定API」，点「0个API」，勾选「GeoAPI」和「天气预报」，点「确认」。点「保存」，复制 **API Key 密钥值**，不要复制凭据 ID。

![获取 API Key](key.png)

**4. 打开天气插件配置**

登录 AstrBot，进入「插件」，找到「天气查询 Weather」，点击蓝色按钮 ②「配置」。

![打开天气插件配置](entry.png)

**5. 填写并保存**

填入 API Host，身份认证方式选 **api_key**，粘贴 API Key。JWT 相关项留空，点「保存」。

![填写并保存](direct.png)

**6. 验证查询**

在机器人聊天窗口发送 `/天气 广州`，收到广州天气预报图即配置成功。

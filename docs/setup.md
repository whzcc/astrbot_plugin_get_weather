# 天气查询配置

打开[和风天气设置](https://console.qweather.com/setting)，复制 API Host。用 JWT 时也记下开发者 ID。

![打开和风天气设置，复制 API Host。用 JWT 时也记下开发者 ID。](fields.png)

AstrBot → 插件 → 天气查询。用向导点 ① 显示器，用原生面板点 ② 配置。

![AstrBot → 插件 → 天气查询。用向导点 ① 显示器，用原生面板点 ② 配置。](entry.png)

<a id="a"></a>
<details open><summary><strong>向导 · JWT（最推荐）</strong></summary>

点 ① 打开视图，选 JWT，填 Host，点「生成密钥对」。

![点 ① 打开视图，选 JWT，填 Host，点「生成密钥对」。](wizard.png)

点「复制公钥」，保留这个页面。

![点「复制公钥」，保留这个页面。](copy.png)

去[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称，记下项目 ID，点「创建凭据」。

![去项目管理，点击项目名称，记下项目 ID，点「创建凭据」。](project.png)

填名称，选 JSON Web Token，粘贴公钥。保存后复制凭据 ID。

![填名称，选 JSON Web Token，粘贴公钥。保存后复制凭据 ID。](permissions.png)

如选「指定API」，点「0个API」，勾选 GeoAPI 和天气预报，点确认。

回向导填三个 ID，点「测试连接」，成功后点「保存配置」。

![回向导填三个 ID，点「测试连接」，成功后点「保存配置」。](ids.png)

发 `/天气 广州`，收到预报图就配置好了。

</details>

<a id="b"></a>
<details><summary><strong>原生面板 · JWT（推荐）</strong></summary>

点 ② 配置，填 Host，选 jwt。首次配置其余留空，点保存。

![点 ② 配置，填 Host，选 jwt。首次配置其余留空，点保存。](native.png)

在 AstrBot 日志搜索「Weather JWT 公钥」，连同 BEGIN 和 END 两行一起复制。

![在 AstrBot 日志搜索「Weather JWT 公钥」，连同 BEGIN 和 END 两行一起复制。](log.png)

去[项目管理](https://console.qweather.com/project?lang=zh)，点击项目名称，记下项目 ID，点「创建凭据」。

![去项目管理，点击项目名称，记下项目 ID，点「创建凭据」。](project.png)

填名称，选 JSON Web Token，粘贴公钥。保存后复制凭据 ID。

![填名称，选 JSON Web Token，粘贴公钥。保存后复制凭据 ID。](permissions.png)

如选「指定API」，点「0个API」，勾选 GeoAPI 和天气预报，点确认。

回「配置」填三个 ID，私钥留空，再保存一次。

![回「配置」填三个 ID，私钥留空，再保存一次。](refill.png)

发 `/天气 广州`，收到预报图就配置好了。

</details>

<a id="c"></a>
<details><summary><strong>向导 · API Key（官方不推荐）</strong></summary>

在[项目管理](https://console.qweather.com/project?lang=zh)点项目名称 → 创建凭据，填名称，选 API KEY，保存后复制密钥值。

![在项目管理点项目名称 → 创建凭据，填名称，选 API KEY，保存后复制密钥值。](key.png)

如选「指定API」，点「0个API」，勾选 GeoAPI 和天气预报，点确认。

点 ① 打开视图，选 API Key，填 Host 和密钥，测试成功后保存。

![点 ① 打开视图，选 API Key，填 Host 和密钥，测试成功后保存。](api.png)

发 `/天气 广州`，收到预报图就配置好了。

</details>

<a id="d"></a>
<details><summary><strong>原生面板 · API Key（官方不推荐）</strong></summary>

在[项目管理](https://console.qweather.com/project?lang=zh)点项目名称 → 创建凭据，填名称，选 API KEY，保存后复制密钥值。

![在项目管理点项目名称 → 创建凭据，填名称，选 API KEY，保存后复制密钥值。](key.png)

如选「指定API」，点「0个API」，勾选 GeoAPI 和天气预报，点确认。

点 ② 配置，选 api_key，填 Host 和密钥，保存。

![点 ② 配置，选 api_key，填 Host 和密钥，保存。](direct.png)

发 `/天气 广州`，收到预报图就配置好了。

</details>

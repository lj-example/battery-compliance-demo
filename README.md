# 欧盟电池法规 (EU) 2023/1542 合规信息页

电池标签上的二维码指向**某一个型号**的公开合规页。这是 (EU) 2023/1542 第13条第6款(b) 的信息页，不是电池护照。轻型运输工具电池、电动汽车电池，以及超过 2 kWh 的工业电池，需要另一类护照页面，本模板不生成那种页面。

公开页只放第13条第6款(b)要求的最少内容：附件六 A 部分的识别和技术项、打叉垃圾桶、第74条 (a)–(f)、以及符合性声明（没有文件就显示待提供）。电压、能量、尺寸、外观和证书卡片留在后台。证书默认不公开；状态为已过期时，即使勾选也不会出现在公开页。欧盟授权代表、进口商和尽职调查报告只在填写了内容或报告文件后才显示。

数据目录为空时写入深圳市山河能源科技有限公司，以及已发布型号 `i9`、`brp-37-7000`。还不知道的技术项在后台留空，公开页显示「待补充 / To be provided」。法规要求但没有证据的标志显示「待提供 / Pending」，不会画成已经认证。本系统不构成法律意见。

本系统只提供信息页的结构和填写方式，不构成法律意见。内容是否准确、声明和证书是否有效，由你们自行负责。

## 数据怎么拆

很少改动的资料和型号资料分开存放，公开页在生成时再拼到一起。改公司或改一条认证，会重写所有引用了它的产品页。

| 内容 | 存在哪里 | 公开页上的位置 |
| --- | --- | --- |
| 公司名称、品牌、地址、网站、邮箱、三枚标志 | `DATA_DIR/company.json` | 制造商信息、页脚 |
| 废电池收集说明 PDF | 公司档案的 `collection_pdf` | 每个产品页的「下载 (PDF)」 |
| 认证/标志库（CE、CB、RoHS、单独收集标志等） | `DATA_DIR/certifications/<id>.json` | 产品勾选后出现 |
| 标志自己的可选 PDF（例如 CB 报告） | 该认证的 `document` | 认证区里的下载链接 |
| 型号字段、产品图、本型号 DoC | `DATA_DIR/products/<slug>.json` | 该型号页面 |
| 上传的图片和 PDF | `DATA_DIR/uploads/` | 生成站点时复制到 `SITE_DIR/assets/uploads/` |

型号 JSON 保留型号自己的字段：中英名称、品牌、类别（可标为建议值）、型号、标称电压、额定容量、额定能量、重量、尺寸、外观、电化学体系、有害物质、灭火剂、关键原材料、检测报告文本、IEC 标识、产地、产品图片、slug、是否发布，以及 `certification_ids`。没有批次号，也没有生产日期。空着的披露项会在公开页显示「待补充 / To be provided」。

**欧盟符合性声明 (DoC) 放在产品上。** DoC 是针对具体型号出具的，不是 CE 图标本身。认证库上的可选文档留给该标志自己的证书。废电池收集说明通常全型号共用，所以放在公司档案里，改一次，所有产品页一起更新。

单独收集标志在认证库里可以选择「废电池收集图」。勾选后，它出现在废电池说明旁边，而不是和 CE、CB、RoHS 排在一排。

## 文件布局

```
DATA_DIR/                      # 默认 ./data，环境变量 DATA_DIR
├── company.json
├── certifications/<id>.json
├── products/<slug>.json
└── uploads/
SITE_DIR/                      # 默认 ./site，环境变量 SITE_DIR
├── index.html                 # 已发布型号列表
├── notice/index.html          # 未发布或未知链接的提示页
├── assets/                    # 样式、语言脚本、通用图标、用到的上传文件
└── p/<slug>/index.html        # 每个已发布型号一页
```

写入 JSON 和上传文件时先写临时文件再 `rename`，避免写到一半。未发布的型号会从 `SITE_DIR/p/` 删掉；访问原链接时看到提示页，而不是空白的 404。

公开页是完整的静态 HTML，两种语言写在同一页里。默认英文。右上角按钮切换；地址加上 `?lang=zh` 也会显示中文（由页面里的 `/assets/lang.js` 读取）。不使用第三方 CDN。

## 本地运行

需要 Python 3.12。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，至少改掉 ADMIN_PASSWORD 和 SESSION_SECRET

uvicorn app.main:app --host 127.0.0.1 --port 8000
```

打开：

- 公开首页：<http://127.0.0.1:8000/>
- 型号 i9：<http://127.0.0.1:8000/p/i9/>
- 型号 BRP-37-7000：<http://127.0.0.1:8000/p/brp-37-7000/>
- 中文：在页面上点「中文」，或打开 <http://127.0.0.1:8000/p/i9/?lang=zh>
- 后台：<http://127.0.0.1:8000/admin/>

数据目录是空的时候，启动会写入山河能源的公司资料和两个已发布型号（`i9`、`brp-37-7000`）并生成静态页。已有数据时不会覆盖。以前的示例链接 `/p/example-aaa600/`、`/p/example-18650/` 会打开提示页。

只重建页面、不启动网站：

```bash
python -m app.build
```

测试：

```bash
pip install -r requirements-dev.txt
pytest
```

## 后台

登录账号来自环境变量 `ADMIN_USERNAME` 和 `ADMIN_PASSWORD`，只有这一个账号，没有角色。会话写在浏览器的 `battery_admin` cookie 里（HttpOnly），不记录扫码的人是谁。

后台是中文界面，三个栏目：

1. **公司信息**：名称、品牌、中英地址、网站、邮箱、制造商/品牌/页脚标志、废电池收集说明 PDF。保存后重新生成全部产品页。
2. **认证库**：名称、标志图片、可选中英说明、可选 PDF、排序，以及显示在「认证标志区」还是「废电池收集图」。保存后同样重写全部产品页。仍被产品引用的条目不能删除。
3. **产品**：列表、新建、编辑、下架/重新发布。编辑直接覆盖，没有历史版本。链接标识 `slug` 在创建时确定，之后不能改，这样已经印出去的二维码仍然有效。

产品列表里可以下载该型号的二维码 PNG 和 SVG。二维码内容是 `PUBLIC_BASE_URL/p/<slug>/`。本地默认是 `http://127.0.0.1:8000`。部署后把它设成对外的 https 地址，再重新下载二维码。

「重新生成全部公开页」和命令 `python -m app.build` 做的是同一件事。

## 备份

需要长期保存的是 `DATA_DIR`。`SITE_DIR` 可以随时重建。

打包：

```bash
DATA_DIR=/var/lib/battery-compliance/data ./scripts/backup-data.sh /var/backups/battery-data.tar.gz
```

恢复时把目录解回 `DATA_DIR`，再执行 `python -m app.build`。

也可以把 `DATA_DIR` 放进一个**私有** git 仓库定期推送（不要放公开仓库，里面有你们的声明和标志）。生成出来的 `site/` 不必入库。

## 部署到 Render（演示）

`render.yaml` 定义一个法兰克福区域、`plan: free` 的 Python Web 服务，没有数据库。

1. 把本仓库推到 GitHub / GitLab / Bitbucket。
2. 在 Render Dashboard 选 **New → Blueprint**，指向这个仓库。
3. 创建时按提示填写 `ADMIN_USERNAME`、`ADMIN_PASSWORD`、`PUBLIC_BASE_URL`。`SESSION_SECRET` 由 Render 生成。`PUBLIC_BASE_URL` 填服务分配到的地址，例如 `https://battery-compliance.onrender.com`，不要末尾斜杠。
4. 部署完成后打开 `/health`，应返回 `{"status":"ok"}`。再打开 `/admin/` 登录，检查 `/p/i9/` 和 `/p/brp-37-7000/`。

服务监听 `0.0.0.0:$PORT`。健康检查路径是 `/health`。Python 固定为 3.12.3：`render.yaml` 里的 `PYTHON_VERSION`，以及仓库根目录的 `.python-version`。不设置的话，2026-11-03 之后新建的 Render 服务会用 3.14。

**免费套餐的磁盘是临时的。** 不挂持久磁盘时，重新部署或重启后，后台做过的修改会消失。数据目录如果是空的，进程会重新写入示例数据并生成页面。免费实例空闲一段时间后会休眠，下次打开要等它醒来。

若要在 Render 上保留编辑结果，把服务改成**付费** Web Service，再挂一块持久磁盘（免费套餐不能挂）。Python 服务的代码目录是 `/opt/render/project/src`，磁盘不能直接挂在这个目录本身。可以挂到 `/var/data`，然后把环境变量设为：

```text
DATA_DIR=/var/data/data
SITE_DIR=/var/data/site
```

只有挂载路径下面的文件会保留。磁盘属于这一个实例：不能横向扩成多实例，部署时会先停掉旧进程再启动新的，中间会短暂停一下。容量以后可以加大，不能缩小。Render 每天做一次磁盘快照，保留 7 天；恢复快照会丢掉快照之后的修改。挂载和容量以 [Render 磁盘文档](https://render.com/docs/disks) 当时的说明为准。

更适合长期运行的做法，是放到法兰克福的阿里云 ECS（见下一节），数据就在那台机器的磁盘上。

## 部署到 ECS（Nginx + systemd）

目标是静态页由 Nginx 直接提供，FastAPI 只处理后台，并且只监听本机。

```bash
sudo useradd --system --create-home --home-dir /opt/battery-compliance battery || true
sudo mkdir -p /opt/battery-compliance /var/lib/battery-compliance/data /var/lib/battery-compliance/site
# 把代码放到 /opt/battery-compliance，然后：
sudo python3 -m venv /opt/battery-compliance/.venv
sudo /opt/battery-compliance/.venv/bin/pip install -r /opt/battery-compliance/requirements.txt
sudo chown -R battery:battery /opt/battery-compliance /var/lib/battery-compliance
```

`/etc/battery-compliance.env` 示例：

```text
ADMIN_USERNAME=admin
ADMIN_PASSWORD=请换成足够长的密码
SESSION_SECRET=请换成另一串足够长的随机字符
PUBLIC_BASE_URL=https://compliance.example.com
DATA_DIR=/var/lib/battery-compliance/data
SITE_DIR=/var/lib/battery-compliance/site
```

```bash
sudo cp deploy/battery-compliance.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now battery-compliance
sudo -u battery DATA_DIR=/var/lib/battery-compliance/data SITE_DIR=/var/lib/battery-compliance/site \
  /opt/battery-compliance/.venv/bin/python -m app.build
```

把 `deploy/nginx.conf` 里的 `root` 改成 `/var/lib/battery-compliance/site`（示例里已经是这个路径），放到站点配置里并重载 Nginx。对外建议再加 HTTPS。`/admin/` 和 `/health` 会转到本机 8000 端口，其余 URL 都是静态文件。不存在的产品路径返回提示页，HTTP 状态仍是 404。

## 隐私

公开页是静态文件，服务器不记录扫码者的 IP、也不做访问计数。后台只在管理员自己的浏览器里放一个会话 cookie，用来维持登录。不要在产品字段里填写个人数据。

## 测试覆盖

`pytest` 检查公开页内容（含没有批次号）、未知型号的提示页、后台登录、公司/认证/产品的保存与下架、公司或认证修改后两个示例页一起更新、二维码 PNG/SVG 的内容，以及 `render.yaml` 符合 Render Blueprint schema。

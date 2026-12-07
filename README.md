# 数知 Atlas 小学数学知识图谱平台

首版提供教材目录、可旋转缩放的知识星图与教材层级视图、节点及关系编辑、字段级证据、人工审核、Schema 编辑、备份导入导出和私有工作区持久保存。

## 十二册扩展更新

平台已补入其余十一册的候选图谱，合计 423 个课题、1,013 个教材知识点、1,271 条教学目标。使用 423 份主要教案建图；1,146 份资源均保留在资料库，补充教案尚待逐条消歧。四、五、六年级上册仅有 21、10、8 份资料，不宣称完整教材覆盖。

新增单元为明确标注的资料主题分组，不冒充已核验教材目录。新数据保留待审核状态；除原始试点 PDF 外，新增来源提供按 PDF 物理页组织的文本，可从证据跳转。

旧工作区按稳定 ID 合并新数据，保留已有名称、属性及审核修改。如果自定义 Schema 不兼容，保留旧工作区并返回提示。扩大后的完整快照采用有修订保护的分块事务保存，兼容旧版单行快照。

构建范围见 public/data/coverage.json。执行 tests/upgrade.mjs 可验证增量合并与 Unicode 分块；数据生成脚本位于上级 scripts/expand_books.py。

## 首版试点数据范围

- 资料库登记用户提供的 1,146 份 PDF，覆盖十二册。可搜索文件名、课题和开头摘录；这不是全文逐页内容审核。
- 一年级上册试点：从 006 至 013 号教案建立 8 个课题、24 个教材知识点、24 个规范概念及 24 条教学目标候选。
- 试点单元名称来自教案说明，教材编排、版本和页码仍待原书核验。
- 规范概念定义和前置关系均保留待审状态；词表中的素养定义需要补充课标原文证据。
- public/data/src-6.pdf 至 src-13.pdf 是对应试点教案。其他资料库项目提供文本摘录，原始文件仍保存在本地 edu 文件夹。

## 本地运行

建议 Node 22.13 及以上。macOS 上应确保安装和运行使用相同架构的 Node。

```sh
npm ci
npm run db:generate
npm run build
# 首次启动前，将 drizzle 目录中新迁移按序应用到本地 DB：
node --import ./scripts/sites-env.mjs ./node_modules/wrangler/bin/wrangler.js d1 execute DB --local --config dist/server/wrangler.json --persist-to .wrangler/state --file drizzle/0000_overjoyed_the_hunter.sql
npm run dev
```

本地地址以终端输出为准。开发环境提供模拟登录；正式网站通过 Sites 私有访问与 ChatGPT 登录验证身份。

## 保存与校验

Cloudflare D1 按用户 ID 保存图谱与 Schema。写入带修订号比较，旧页面写入返回 409。工作区中不保存访问令牌。修改属性后对象重新进入待审；通过单个对象审核不代表全图已经具备发布条件。

lib/validate.ts 实现本次契约所使用的 JSON Schema 子集及端点、基数、层级环、前置环、证据引用和发布门槛检查。编辑器会拒绝尚未支持的 Schema 关键字，不将其静默忽略。

## 检查

```sh
node node_modules/typescript/bin/tsc --noEmit
node tests/graph-validation.mjs
```

data/seed.json 是可复现的初始候选数据；用户保存数据存放于 D1，不会因更新前端而被替换。开发数据库与线上数据库相互独立。

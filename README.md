# CourseFlow — demo1

**Status: classroom demo / work in progress.** This branch is the team's first mobile demonstration baseline and may change substantially.

**Frontend prototype:** Pearl761 — mobile screen flows, interface design, and demo interactions. This credit describes the frontend contribution; backend contributions should be credited to their authors in their own commits and PRs.

- Team setup and backend collaboration: [demo1 guide](docs/DEMO1.md)
- Classroom presentation walkthrough: [DEMO.md](DEMO.md)
- Demo work lives on `demo1`; start backend changes from this branch and open a PR back to `demo1`.

React Native / Expo phone app prototype for the October 29, 2026 CSC 493 progress presentation. The app uses native React Native components, not a WebView wrapper. One codebase targets iPhone and Android. The browser target is only a convenient preview/fallback.

## 手机运行（推荐）

1. 在手机的 App Store / Google Play 安装 **Expo Go**：https://expo.dev/go 。使用与项目 SDK 58 兼容的版本。
2. iPhone 实机需要电脑与手机登录同一个 Expo 账号。电脑在项目目录运行 `npx expo login`，输入你自己的账号；手机 Expo Go 右上角账号入口登录相同账号。没有账号可在 https://expo.dev/signup 免费注册。
3. 电脑与手机连接同一个 Wi-Fi。
4. 在 Mac 上双击 `Start Mobile App.command`，保持终端窗口开启；也可以在本目录执行 `npm start`。
5. iPhone 用相机扫描终端二维码；Android 在 Expo Go 里扫码。应用会在 Expo Go 中打开。
6. 如果提示 SDK 不匹配，请检查 Expo Go 的版本；如果学校 Wi-Fi 阻止设备互联，可改用个人热点，让电脑和手机接入同一网络。

第一次在其他电脑运行，先安装 Node.js（建议当前受支持的 LTS）并在本目录运行 `npm ci`。本机依赖已安装。不要把 `node_modules` 发给队友。

## 电脑预览 / 演示备用

```sh
npm run web
```

打开终端显示的地址。此方式运行同一套 React Native 界面，可用来讲解原型，但不是手机安装包。`design-reference/` 保存了最初的网页设计稿，不是当前手机 App 入口；不要双击它当作 App 启动。

## 当前实现

按 10 月 9 日组会约定，底部四个入口为 Courses、To-do、Study、Profile。

- Courses：独立课程卡片，按压变灰；课程详情顶部显示分类权重、得分和当前加权总分。课程顶部导航显示返回箭头及居中的课程代码/名称；成绩卡独立保留四角圆弧，下方为与页面同色、无外框且仅选项之间有横线的三行菜单，点击跳转独立页面并可逐级返回。Syllabus 直接展开样例 PDF 页面预览并支持全屏放大；Materials 按 Week 1–10 和日期范围折叠；Schedule 显示作业/考试类型、日期、完成状态与分数。
- To-do：周日历顶部显示日期与星期，默认演示当天；只显示所选日期安排的任务。支持前后周、回到今天、课程筛选，完成后隐藏。预习绿色、复习紫色、作业蓝色、考试/展示橙色，每项显示独立的截止日期与时间。安排日期与截止日期分开。
- Study：顶部仅 Preview / Review。Preview 选择课次、显示简介和截止日期，资料入口直达对应 Week，附额外资源。Review 选择考试或 Quiz，显示截止日期、课程日程和练习入口；练习标注复习目标，结束后在 Review 显示答对/答错数量。成绩按复习目标分别记录在本次会话中。侧边课程选择保留。

- Profile：本机保存姓名和已完成任务；显示 Canvas 状态，可查看演示说明或确认后重置。

示例成绩、日程、资料、指南、计划和题目均为预先准备的数据。Syllabus 预览使用从 `output/pdf/` 中样例 PDF 预渲染的页面图片，适用于 Expo Go；尚未实现从 Canvas 下载任意 PDF 并动态渲染，也不提供 PDF 文本选择。当前总分按已评分项目计算，未评分项目不算零；无已评分项目的类别不纳入当前加权分母。日程提交/评分状态来自样例数据，与用户本地 To-do 勾选状态分开。Canvas、真实 AI、文件解析和后端尚未接入。资源按钮打开 YouTube 主题搜索。日期固定为 2026-10-29。测验结果保留在当前会话，切换课次会重置。考前计划是示例，不会通过 AI 动态生成。

## 文件结构

- `App.js`：手机页面、导航与交互。
- `src/CourseDetail.js`：成绩卡、Syllabus 预览、周次折叠和课程日程。
- `src/courseAssets.js` / `assets/syllabi/`：示例 PDF 预览页。
- `output/pdf/`：示例 PDF 源文件。
- `src/data.js`：示例课程、课次、资料、任务、考前计划和测验，后续替换为 API 数据。
- `src/model.mjs`：任务排序、筛选、测验评分和加权成绩计算。
- `index.js` / `app.json` / `package.json`：Expo 入口、应用配置、依赖。
- `tests/model.test.mjs`：排序、筛选、测验评分检查。
- `DEMO.md`：中文操作路线与英文讲稿。

## 验证

```sh
node --test tests/model.test.mjs
npx expo install --check
npx expo export --platform all
```

本项目不包含已签名的 IPA/APK，也没有提交应用商店。独立安装包需要后续配置签名和构建。手机原生运行需要用 Expo Go 或开发构建实机验证；浏览器预览不等于已完成实机测试。

Study：Preview 的 Course materials 使用 Courses 的 Materials 页面，保留全部 Week，只展开并定位对应周。Review 的 Course schedule 进入当前课程的 Schedule；返回箭头回到原来的 Study 模式。

# CourseFlow 手机原型演示

## 启动

电脑运行 `npm start`，手机用 Expo Go 扫码。iPhone 与电脑需登录同一 Expo 账号，并连接同一 Wi-Fi。代码更新后在运行 Expo 的终端按 `r` 重新加载。

演示前：Profile → Reset demo → Reset。所有课程、资料、计划和题目都是示例，Canvas 和真实 AI 尚未接入。

## 两分钟路线

1. **Courses** → Algorithms：顶部展示分类权重与当前总分。点 Syllabus 查看示例 PDF，顶部箭头返回课程首页；点 Schedule 查看作业考试与分数，再返回课程首页点 Materials，展开 Week 10 并点击 Lecture 9 查看笔记。
2. 点击 **Study this lesson**：进入该课次的 Review；切换 Preview，查看课前要点、Due 日期、当周资料和资源入口。
3. 在 **Review** 选择 Algorithms quiz，再点 Take quiz：逐题选择并点 Next，最后 Submit。Lecture 9 的三题答案依次是第一、第二、第三项。可故意答错一题，展示成绩与错题解析。
4. 打开 **To-do**：顶部周日历默认演示当天，点日期查看当天任务；按类别区分颜色，显示各自截止时间。用 All courses 筛选课程，勾选完成后，该任务立即从列表隐藏。
5. **Preview → Course materials**：进入课程 Materials，定位并展开 Week 10，其他周保持收起。返回 Study，切换 **Review → Course schedule**：进入当前课程日程。

英文说明：

“CourseFlow connects course materials with preview, review, and practice. Each study session belongs to a specific lecture. Assignments and study tasks share one to-do list, and upcoming exams have a focused review plan. This prototype uses prepared sample data. Next, we will connect Canvas and the AI pipeline.”

## 与组会讨论对应

- 05:33–05:34：原组会以按时间排列的资料为主；最新课程详情按用户要求增加成绩卡和课程日程。跨课程 To-do 仍保留。
- 05:35–05:36：To-do 包含作业、预习、课后复习、考前准备；测验使用选择题。
- 05:39–05:40：手机形式，底部四个入口：课程、待办、学习、个人信息。
- 06:09：学习内容与具体课次关联，同时提供外部资源。
- 06:16–06:17：原讨论提出考前复习安排；当前按最新要求在 Review 选择考试，并从 To-do 日历安排复习。

## 当前边界

日历日期、当天安排、截止时间、学习计划与题目均为固定样例。测验反馈不会自动改变复习推荐。Expo 登录属于开发预览工具，App 本身没有登录页面。

## 当前成绩演示

Algorithms：Exams 84/100，占40%；Assignments 45/50，占40%；Quizzes 9/10，占20%；当前总分87.6%。未评分项目不算零。Syllabus 是随项目打包的样例 PDF 页面预览，真实 Canvas 获取与动态 PDF 渲染尚未接入。

练习完成后用 Back to review 返回：Take quiz 下方显示 correct / wrong 数量。顶部已取消独立 Quiz 导航。选择其他考试时不会混用上一次考试的练习结果。

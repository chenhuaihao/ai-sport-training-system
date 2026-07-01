# 任务5测试目录说明

## 文件说明
- `task5_system_test.py`：任务5自动化测试主脚本
- `TASK5_TEST_CASES.md`：严格对照文档整理的用例清单
- `TASK5_TEST_REPORT_TEMPLATE.md`：完整测试报告模板
- `postman/Task5_API_Automation.postman_collection.json`：Postman 接口自动化集合
- `reports/task5_test_report.json`：自动化测试运行结果（执行后生成）
- `reports/task5_test_report.md`：自动化测试报告（执行后生成）

## 运行方式
在项目根目录执行：

```powershell
.\.venv\Scripts\python.exe .\testing\task5_system_test.py
```

或执行封装入口：

```powershell
.\.venv\Scripts\python.exe .\run_task5_tests.py
```

## 当前任务5已实现能力
- 登录身份必选校验
- 教师/学生登录后分流到各自页面
- 上传视频前端格式校验
- 后端上传格式校验
- 后端 500MB 上传限制
- 无人视频容错返回 0 次 / 0 分
- 教师/学生接口越权拦截
- 模型加载耗时指标
- 推理 FPS 指标
- Postman 接口自动化测试集合

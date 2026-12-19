# hoptodesk-test

Appium 3.x Android 自动化测试工程（夜神模拟器 + pytest + allure，
关键字驱动 + 数据驱动 + 探针先行）。

## 快速开始

1. 启动夜神模拟器（建议 Android 9 64 位）
2. 双击 `run.bat`（自动建 venv、装依赖、内嵌拉起 Appium server、跑探针、跑用例、出报告）

Appium server 无需手动启动：框架内嵌 `AppiumService`（core/appium_service.py），
本地已有 server 则直接复用，没有则按 conf/env.yaml 自动拉起、测完自动回收。

## 常用命令

```bash
pytest -m probe                                  # 探针：采集页面元素
pytest -m smoke                                  # 冒烟
pytest tests/test_login.py -k case_login_ok      # 单用例
allure serve reports/allure-results              # 报告
```

## 分层结构

| 目录 | 职责 | 禁止事项 |
|---|---|---|
| conf/ | 全局参数（环境/caps/超时/重试/熔断） | 代码里硬编码任何参数 |
| locators/ | 元素仓库，每模块一个 yaml | 混入用例数据 |
| data/ | 用例数据，每模块一个 yaml | 混入元素定义 |
| pages/ | 页面对象，组合关键字封装业务流 | 直连 driver、硬编码数据 |
| keywords/ | 关键字 + 数据驱动步骤执行器（熔断/取证策略在此） | 出现业务流程代码 |
| core/ | 配置/日志/异常/熔断/重试/会话/AppiumService 内嵌服务端/代理 | 出现业务语义 |
| probe/ | 探针：页面元素采集与稳定性评分 | — |
| tests/ | 用例，纯数据循环 | 任何业务逻辑 |
| reports/ | allure 结果 / run_id 日志 / 探针快照 | 手工修改 |

## 工作约定

- 写用例前先跑探针（`pytest -m probe`），从 `reports/probe/` 确认定位器后再落 locators/
- 定位优先级：content-desc > resource-id > uiautomator(text) > xpath（禁绝对路径）
- 所有 driver 操作走 `core/proxy.py` 的 DriverProxy
- 失败自动取证：截图 + page_source + 日志尾，全在 allure 附件里
- 熔断：模块连续失败 5 次自动 fail-fast，冷却 120s 后半开试探（参数在 conf/env.yaml）

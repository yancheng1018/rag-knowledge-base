# minimal-frontend.workflow.md · 实施工作流存档

> /plan-feature 定稿收尾产物（2026-11-08）。用途：① /review-spec 核验编排会话对规格的
> 转述保真度；② 失败后重跑的脚本单一来源。启动须用户确认，不自动执行。

## 编排参数

- 子代理：1 名「实施者·minimal-frontend」，模型 = `account:bigmodel-individual-coding-plan/GLM-5.3-Flash$high`（用户级 AGENTS.md 弱模型 high 档）
- 方法论单一事实源：子代理被指示先读 `C:/Users/Yucheng/.zcode/commands/implement-spec.md`（工作流路径，跳过其中手动确认），再执行 `docs/context/minimal-frontend.spec.md`
- 门禁（world.run，脚本独跑、子代理不跑全量）：
  1. `uv run pytest -m "not integration"`（timeout 600s）
  2. `uv run ruff check .`
  3. `uv run ruff format --check .`
- 修复环：门禁未过 → 失败输出回喂实施者定点修复，同一问题最多 3 轮，仍失败按用户级
  AGENTS.md 第 3 条停下上报（不放宽断言/不删测试）
- 门禁与规格 §7 的映射：规格命令块的 `echo PIPESTATUS` 专为弱模型手动 bash 路径设计；
  工作流 world.run 直取退出码，语义等价
- 产物：`docs/context/minimal-frontend.report.md`（implement-spec.md 九要素）以 artifact 卡片
  发布给用户

## 子代理指令原文（persona + ask 首轮）

- persona：你是按规格施工的实施子代理。规格即契约：只做规格内步骤，不改设计、不改测试
  断言、不动 docs/context/api-contract.md 与 tests/test_api_contract.py。同一问题修复尝试
  最多 3 次，仍失败就如实停下并在交接报告写明，绝不放宽断言、删测试或降检查强度。规格
  未覆盖或自相矛盾之处，升级上报而不是自行猜测。
- ask（第 1 轮）：先完整阅读 implement-spec.md（工作流子代理路径，跳过「开始前 3 行确认」），
  再执行规格：完成 S1-S7 全部步骤，并按其「报告九要素」写交接报告到 report 路径。门禁
  分工：编排脚本统一跑全量回归与 lint，子代理只自检 `uv run pytest tests/test_static_frontend.py`；
  浏览器全链路走查按规格 §8 留待审查阶段，本阶段不做。

## 脚本全文（CreateWorkflow 提交稿，逐字一致）

```ts
interface ImplOutcome {
  /** S1-S7 各步骤完成自述，每步一行：步骤号 + 文件路径 + 一句话。 */
  done: string[];
  /** 受阻或未完成项及原因；无则空数组。 */
  blockers: string[];
  /** 交接报告路径，应为 docs/context/minimal-frontend.report.md。 */
  reportPath: string;
}

interface WorkflowReport {
  /** 两三句：回答本次实施完成了什么、门禁是否通过。 */
  conclusion: string;
  findings: {
    /** 位置：文件路径（可带 :行号）。 */
    where: string;
    /** 一句话：问题/受阻内容。 */
    what: string;
    /** 依据：子代理自述或门禁输出摘要。 */
    evidence: string;
    /** verified=门禁或独立确认；unconfirmed=仅子代理自述。 */
    status: "verified" | "unconfirmed";
    /** low/medium/high；high 仅留给数据丢失/崩溃/错误结果。 */
    severity: "low" | "medium" | "high";
  }[];
  /** 本次跑过的检查：命令与结果。 */
  verified: string[];
  /** 未覆盖与原因。 */
  notCovered: string[];
}

const SPEC_PATH = "docs/context/minimal-frontend.spec.md";
const REPORT_PATH = "docs/context/minimal-frontend.report.md";
const COMMAND_DOC = "C:/Users/Yucheng/.zcode/commands/implement-spec.md";

const implementer = agent("实施者·minimal-frontend", {
  system:
    "你是按规格施工的实施子代理。规格即契约：只做规格内步骤，不改设计、不改测试断言、" +
    "不动 docs/context/api-contract.md 与 tests/test_api_contract.py。同一问题修复尝试最多 3 次，" +
    "仍失败就如实停下并在交接报告写明，绝不放宽断言、删测试或降检查强度。规格未覆盖或自相矛盾" +
    "之处，升级上报而不是自行猜测。",
  model: "account:bigmodel-individual-coding-plan/GLM-5.3-Flash$high",
});

let feedback = "无（首轮实施）。";
let passed = false;
let gateSummary = "";
let outcome: ImplOutcome = { done: [], blockers: [], reportPath: "" };

for (let round = 1; round <= 3; round += 1) {
  phase("按规格实施并按门禁反馈修复");
  outcome = await implementer.ask<ImplOutcome>(
    `第 ${round} 轮。先完整阅读 ${COMMAND_DOC}（工作流子代理路径，跳过其中“开始前 3 行确认”），` +
      `再执行规格 ${SPEC_PATH}：完成 S1-S7 全部步骤，并按其“报告九要素”写交接报告到 ${REPORT_PATH}。` +
      `门禁分工：编排脚本在你完成后统一运行全量回归与 lint（规格 §7 命令），你只需自检新增测试` +
      `（uv run pytest tests/test_static_frontend.py），不要自己跑全量；浏览器全链路走查按规格 §8 留待` +
      `审查阶段，本阶段不做。上轮门禁反馈：${feedback}`,
  );

  phase("全量回归与 lint 门禁");
  const pytest = await world.run("uv", ["run", "pytest", "-m", "not integration"], {
    output: { tail: 16384 },
    timeoutMs: 600000,
  });
  const ruffCheck = await world.run("uv", ["run", "ruff", "check", "."], { output: { tail: 8192 } });
  const ruffFormat = await world.run("uv", ["run", "ruff", "format", "--check", "."], {
    output: { tail: 8192 },
  });

  gateSummary =
    `uv run pytest -m "not integration" 退出码 ${pytest.exitCode}；` +
    `uv run ruff check . 退出码 ${ruffCheck.exitCode}；` +
    `uv run ruff format --check . 退出码 ${ruffFormat.exitCode}`;
  log(`第 ${round} 轮门禁：${gateSummary}`);

  if (pytest.exitCode === 0 && ruffCheck.exitCode === 0 && ruffFormat.exitCode === 0) {
    passed = true;
    break;
  }
  feedback =
    `pytest（最后 2000 字符）：\n${pytest.stdout.slice(-2000)}\n` +
    `ruff check：\n${ruffCheck.stdout.slice(-800)}${ruffCheck.stderr.slice(-800)}\n` +
    `ruff format --check：\n${ruffFormat.stdout.slice(-800)}`;
}

phase("汇总改动并发布交接报告");
const gitStatus = await world.run("git", ["status", "--short"]);
const changed = gitStatus.stdout.trim();

try {
  await artifact.file("report", REPORT_PATH, {
    title: "minimal-frontend 实施交接报告",
    description: "弱模型实施子代理按规格施工后写就的交接报告（report 九要素）。",
    primary: true,
  });
} catch {
  await implementer.ask(
    `${REPORT_PATH} 缺失或不可读。按 implement-spec.md 的报告九要素补写该文件后返回。`,
  );
  await artifact.file("report", REPORT_PATH, {
    title: "minimal-frontend 实施交接报告",
    description: "弱模型实施子代理按规格施工后写就的交接报告（report 九要素）。",
    primary: true,
  });
}

const result: WorkflowReport = {
  conclusion: passed
    ? `实施完成并通过门禁（${gateSummary}）；交接报告见 ${REPORT_PATH}，阶段进入待审查状态。`
    : `三轮门禁未全过（${gateSummary}），按“同一根因最多 3 次”停下上报；受阻项见 findings 与 ${REPORT_PATH}。`,
  findings: outcome.blockers.map((b) => ({
    where: REPORT_PATH,
    what: b,
    evidence: "实施子代理自述（待编排会话/用户复核）",
    status: "unconfirmed",
    severity: "medium",
  })),
  verified: [
    `门禁三连：${gateSummary}`,
    `工作区改动（git status --short）：\n${changed || "（无改动）"}`,
  ],
  notCovered: [
    "浏览器全链路走查与人工观感验收（规格 §8）：留待 /review-spec 阶段，需 Qdrant+Ollama 环境",
    "前端 JS 行为无自动化用例（pytest 仅锚定静态服务与路由遮蔽），由审查阶段浏览器走查覆盖",
  ],
};
return result;
```

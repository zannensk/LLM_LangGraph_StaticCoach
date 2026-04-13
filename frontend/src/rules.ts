// src/rules.ts

// 任务类型
export type TaskType =
  | "compare_groups"   // 比较差异
  | "relationship"     // 分析关系
  | "prediction"       // 预测
  | "causal"           // 因果推断
  | "latent";          // 潜变量 / 降维

// Y 的类型
export type YType =
  | "continuous"
  | "binary"
  | "multiclass"
  | "count"
  | "time_series"
  | "ordinal"
  | "text_image";

// 数据形态
export interface DataShape {
  distribution?: "normal" | "skewed" | "unknown";
  hasMissing?: boolean;
  hasOutliers?: boolean;
  sampleSize?: number;
  groups?: number; // 比较差异时：组数
}

// ===== 预处理规则 =====

export interface PreprocessRule {
  id: string;
  name: string;
  condition: {
    hasMissing?: boolean;
    hasOutliers?: boolean;
    distribution?: "normal" | "skewed" | "unknown";
  };
  actions: string[];         // 操作建议
  explanation: string;       // 解释
  ollamaPrompt?: string;     // 可选：丢给本地模型的更详细解释模板
}

export const preprocessRules: PreprocessRule[] = [
  {
    id: "missing_basic",
    name: "缺失值（基础处理）",
    condition: { hasMissing: true },
    actions: [
      "数值型变量：可用中位数填补，或使用多重插补（MICE）。",
      "类别型变量：可增加一个 'Missing' 类别，或使用缺失指示变量。",
      "考虑先检查缺失模式（完全随机/条件随机/非随机），避免盲目删除。"
    ],
    explanation:
      "缺失值如果简单丢弃（listwise deletion），可能导致样本偏倚；在样本量有限时，优先考虑合理的插补方法。",
    ollamaPrompt:
      "你是一个统计学老师，用通俗的方式解释为什么在数据分析中不能简单丢弃所有缺失值，以及中位数填补、多重插补和增加缺失指示变量分别适用于什么场景。"
  },
  {
    id: "outliers_winsorize",
    name: "离群值 + 偏态分布",
    condition: { hasOutliers: true, distribution: "skewed" },
    actions: [
      "使用箱线图 / IQR 方法识别极端 outliers。",
      "对极端 outliers 使用 Winsorization（例如截断到 1%–99% 分位）。",
      "尝试对 Y 做对数变换（log）或 Box-Cox 变换后再建模。"
    ],
    explanation:
      "在偏态分布中，极端值会严重影响均值和回归系数。合适的变换或截断可以提升模型稳定性，但要在结果解释时说明处理方式。",
    ollamaPrompt:
      "请用例子解释什么是 IQR、什么是 Winsorization，以及为什么它们可以减弱极端值对回归分析的影响。"
  },
  {
    id: "outliers_normal",
    name: "离群值 + 近似正态",
    condition: { hasOutliers: true, distribution: "normal" },
    actions: [
      "先检查这些 outliers 是否是录入错误（data entry error）。",
      "如果是正常极端个体：在建模时考虑使用稳健回归（robust regression）或对该变量做轻微变换。",
      "对 t-test / ANOVA 等方法，检查结果对是否删除 outliers 是否敏感（敏感性分析）。"
    ],
    explanation:
      "在近似正态情况下，少量 outliers 可以通过稳健方法处理；如果是录入错误，应直接更正或删除。",
  },
  {
    id: "no_issue",
    name: "无明显缺失/离群",
    condition: { hasMissing: false, hasOutliers: false },
    actions: [
      "继续进行分布检查和描述统计。",
      "根据后续模型需要，决定是否对变量做标准化或中心化。",
    ],
    explanation:
      "当没有明显缺失或离群问题时，重点转向模型假设（如线性、同方差性）和特征工程。",
  },
  {
    id: "skewed_no_outliers",
    name: "偏态但无明显离群",
    condition: { hasOutliers: false, distribution: "skewed" },
    actions: [
      "根据业务含义决定是否需要对 Y 或 X 做 log / sqrt / Box-Cox 变换。",
      "如果样本量大（n > 30/50），许多参数方法（如线性回归）仍可依赖中心极限定理；但要特别关注残差诊断。",
      "对于严重偏态的收入/金额型变量，log 变换往往更易解释。"
    ],
    explanation:
      "偏态分布在行为和经济数据中非常常见。是否变换取决于：模型要求、解释方便程度以及对残差的影响。",
  }
];

// ===== 模型选择规则 =====

export interface ModelRule {
  id: string;
  name: string;
  taskType: TaskType;
  yType?: YType;
  extraConditions?: {
    groups?: 2 | "multi";
    distribution?: "normal" | "skewed" | "unknown";
    randomized?: boolean;
    hasTimeToEvent?: boolean;
  };
  suggestedModels: string[];
  explanation: string;
  ollamaPrompt?: string;
}

export const modelRules: ModelRule[] = [
  // 1) 比较差异：两组 / 多组
  {
    id: "compare_two_means_ttest",
    name: "两组均值（正态）",
    taskType: "compare_groups",
    yType: "continuous",
    extraConditions: { groups: 2, distribution: "normal" },
    suggestedModels: ["独立样本 t-test"],
    explanation:
      "目标是比较两组均值是否不同，Y 为连续并近似正态 → 使用 t-test 检验均值差是否显著。",
    ollamaPrompt:
      "请用简单例子解释什么是独立样本 t 检验，它的零假设和备择假设是什么，以及 p 值应该如何解读。"
  },
  {
    id: "compare_two_means_nonparam",
    name: "两组均值（非参数）",
    taskType: "compare_groups",
    yType: "continuous",
    extraConditions: { groups: 2, distribution: "skewed" },
    suggestedModels: ["Mann–Whitney U test"],
    explanation:
      "当 Y 强烈偏态或存在严重离群值时，t-test 的均值假设不稳健，可以使用 Mann–Whitney U 等非参数检验比较两组分布的中位数/位置差异。",
  },
  {
    id: "compare_multi_means_anova",
    name: "多组均值（ANOVA）",
    taskType: "compare_groups",
    yType: "continuous",
    extraConditions: { groups: "multi", distribution: "normal" },
    suggestedModels: ["单因素 ANOVA"],
    explanation:
      "多组均值比较（≥3 组），在正态和方差齐性假设下，可以使用单因素 ANOVA 检验是否至少有一组的均值不同。",
  },
  {
    id: "compare_multi_means_kruskal",
    name: "多组均值（非参数）",
    taskType: "compare_groups",
    yType: "continuous",
    extraConditions: { groups: "multi", distribution: "skewed" },
    suggestedModels: ["Kruskal–Wallis 检验"],
    explanation:
      "当多组数据明显偏态或存在严重 outliers 时，Kruskal–Wallis 作为 ANOVA 的非参数替代，用于比较多组的分布位置。",
  },
  {
    id: "compare_binary_prop",
    name: "两组比例比较",
    taskType: "compare_groups",
    yType: "binary",
    extraConditions: { groups: 2 },
    suggestedModels: ["两样本比例检验（z-test）", "卡方检验"],
    explanation:
      "当 Y 为 0/1，并关心两组成功率/转化率差异时，可使用两样本比例检验或卡方检验。"
  },

  // 2) 分析关系（相关 / 回归）
  {
    id: "relationship_continuous_continuous",
    name: "连续-连续关系",
    taskType: "relationship",
    yType: "continuous",
    suggestedModels: ["散点图 + Pearson 相关系数", "线性回归"],
    explanation:
      "两个连续变量之间的线性关系可以用 Pearson 相关衡量，再用线性回归估计精确的斜率、CI 和控制协变量。"
  },
  {
    id: "relationship_ordinal",
    name: "等级/排序变量解释",
    taskType: "relationship",
    yType: "ordinal",
    suggestedModels: ["有序 Logistic 回归（ordinal regression）"],
    explanation:
      "当 Y 是等级/评分（如 1–5 Likert）且不想简单当成连续变量时，有序 Logistic 回归更合适。"
  },

  // 3) 预测
  {
    id: "prediction_binary",
    name: "二分类预测",
    taskType: "prediction",
    yType: "binary",
    suggestedModels: ["Logistic 回归", "决策树 / 随机森林", "XGBoost"],
    explanation:
      "Y 为 0/1 时，基线模型是 Logistic 回归；若追求预测性能，可选树模型和集成方法（RF / XGBoost），并用 AUC/PR 评估。",
  },
  {
    id: "prediction_multiclass",
    name: "多分类预测",
    taskType: "prediction",
    yType: "multiclass",
    suggestedModels: ["多项 Logistic 回归（Softmax）", "随机森林", "XGBoost", "SVM"],
    explanation:
      "多分类问题可以使用多项 Logistic（Softmax）作为线性基线，并用树模型或 SVM 提升性能。"
  },
  {
    id: "prediction_regression",
    name: "连续 Y 预测",
    taskType: "prediction",
    yType: "continuous",
    suggestedModels: ["线性回归", "随机森林回归", "XGBoost 回归", "神经网络"],
    explanation:
      "连续 Y 的预测问题，可从线性回归起步，随后根据数据规模和非线性程度，引入 RF / XGBoost / NN。"
  },
  {
    id: "prediction_count",
    name: "计数预测",
    taskType: "prediction",
    yType: "count",
    suggestedModels: ["Poisson 回归", "负二项回归"],
    explanation:
      "计数数据（例如点击次数、购买次数）往往服从 Poisson 或过度离散，此时 Poisson 或负二项回归是更自然的模型。"
  },
  {
    id: "prediction_time_series",
    name: "时间序列预测",
    taskType: "prediction",
    yType: "time_series",
    suggestedModels: ["ARIMA/季节性 ARIMA", "Prophet", "LSTM（深度学习）"],
    explanation:
      "时间序列需要考虑自相关和季节性，传统模型有 ARIMA/Prophet，大规模时可用 LSTM/Transformer。"
  },

  // 4) 因果推断
  {
    id: "causal_abtest",
    name: "随机实验 / A/B 测试",
    taskType: "causal",
    extraConditions: { randomized: true },
    suggestedModels: ["均值差 + t-test / 回归调整", "转化率差 + 比例检验"],
    explanation:
      "在随机分配处理的前提下，简单的均值差或比例差就可以识别平均处理效应，回归调整可提升精度。"
  },
  {
    id: "causal_observational_psm",
    name: "观测数据 + 倾向得分匹配",
    taskType: "causal",
    extraConditions: { randomized: false },
    suggestedModels: ["PSM（倾向得分匹配）", "IPW（逆概率加权）"],
    explanation:
      "当处理不是随机分配时，可以通过倾向得分匹配或加权方法，使处理组和对照组在协变量上更平衡，近似模拟实验。"
  },
  {
    id: "causal_observational_did",
    name: "面板数据 + DID",
    taskType: "causal",
    extraConditions: { randomized: false },
    suggestedModels: ["DID（双重差分模型）"],
    explanation:
      "当有处理前后时间维度、处理组/对照组时，可用 DID 估计政策或功能上线的因果效应。"
  },
  {
    id: "causal_observational_iv",
    name: "工具变量 IV",
    taskType: "causal",
    extraConditions: { randomized: false },
    suggestedModels: ["工具变量回归（2SLS）"],
    explanation:
      "当存在内生性（例如加急配送由用户自选）且有外生工具变量时，可以用 IV 方法识别局部平均处理效应。"
  },

  // 5) 潜变量 / 降维
  {
    id: "latent_psych_scale",
    name: "心理量表构建与验证",
    taskType: "latent",
    suggestedModels: ["EFA（探索性因子分析）", "CFA（验证性因子分析）", "SEM（结构方程模型）"],
    explanation:
      "多题项量表往往通过 EFA 探索潜在因子结构，再用 CFA/SEM 验证结构并估计潜变量之间关系。"
  },
  {
    id: "latent_pca",
    name: "PCA 降维",
    taskType: "latent",
    suggestedModels: ["PCA（主成分分析）"],
    explanation:
      "当特征维度高、且主要关注解释总体变异而不是具体因果含义时，PCA 是一种常用的线性降维方法。"
  }
];

// ===== 可视化规则 =====

export interface VisualizationRule {
  id: string;
  name: string;
  taskType: TaskType;
  yType?: YType;
  recommendedPlots: string[];
  explanation: string;
}

export const visualizationRules: VisualizationRule[] = [
  {
    id: "viz_compare_groups_continuous",
    name: "组间比较（连续 Y）",
    taskType: "compare_groups",
    yType: "continuous",
    recommendedPlots: [
      "箱线图（Boxplot）展示各组分布与中位数",
      "均值 + 95% CI 的柱状图或点线图",
    ],
    explanation:
      "箱线图能直观展示分布差异，均值+CI 图帮助决策者理解效应大小和不确定性。"
  },
  {
    id: "viz_relationship_continuous",
    name: "相关关系（连续-连续）",
    taskType: "relationship",
    yType: "continuous",
    recommendedPlots: [
      "散点图 + 回归线",
      "残差图（Residual plot）用于诊断线性假设"
    ],
    explanation:
      "散点图配合回归线是解释线性关系最直接的方式，残差图用于检查模型假设。"
  },
  {
    id: "viz_prediction_binary",
    name: "分类模型评估（二分类）",
    taskType: "prediction",
    yType: "binary",
    recommendedPlots: [
      "ROC 曲线（AUC 指标）",
      "PR 曲线（在正负样本极不平衡时更有意义）",
      "混淆矩阵（TP/FP/FN/TN）"
    ],
    explanation:
      "ROC/PR 曲线提供整体性能视角，混淆矩阵帮助业务理解不同错误类型的代价。"
  },
  {
    id: "viz_causal_ab",
    name: "因果效果展示（A/B）",
    taskType: "causal",
    recommendedPlots: [
      "处理组 vs 对照组的均值 + CI 对比图",
      "效应大小森林图（effect size + CI）"
    ],
    explanation:
      "对于因果效应，核心是展示处理组和对照组的差异及其不确定性，而不是只给一个 p 值。"
  },
  {
    id: "viz_latent_sem",
    name: "潜变量模型展示",
    taskType: "latent",
    recommendedPlots: [
      "路径图（SEM 图）展示潜变量与观测变量关系",
      "因子载荷表/热力图"
    ],
    explanation:
      "对于潜变量模型，可视化重点是结构（因子结构、路径方向）而非单个系数。"
  }
];

// ===== 结果解释模板（给 Ollama 用的 Prompt）=====

export interface InterpretationTemplate {
  id: string;
  name: string;
  modelFamily: string; // 如 "t-test", "linear_regression", "logistic_regression"
  template: string;    // 可以包含占位符，如 {{effect}}, {{pValue}}
}

export const interpretationTemplates: InterpretationTemplate[] = [
  {
    id: "ttest_basic",
    name: "t-test 结果解释",
    modelFamily: "t-test",
    template:
      "现在有一个独立样本 t 检验的结果：\n" +
      "- 组 A 的均值 = {{meanA}}\n" +
      "- 组 B 的均值 = {{meanB}}\n" +
      "- 均值差 = {{effect}}\n" +
      "- 95% CI = {{ci}}\n" +
      "- p 值 = {{pValue}}\n\n" +
      "请用通俗易懂的中文，面向非统计背景的产品经理，用 3-5 句话解释：\n" +
      "1）我们在比较什么？\n" +
      "2）结果代表什么含义？\n" +
      "3）这个差异在实际业务中是否重要？\n"
  },
  {
    id: "linear_reg_basic",
    name: "线性回归结果解释",
    modelFamily: "linear_regression",
    template:
      "我们进行了一个线性回归，关注的自变量是 {{xName}}，因变量是 {{yName}}。\n" +
      "回归结果：\n" +
      "- β 系数 = {{beta}}\n" +
      "- 95% CI = {{ci}}\n" +
      "- p 值 = {{pValue}}\n\n" +
      "请用非技术语言解释：\n" +
      "1）当 {{xName}} 增加 1 个单位时，{{yName}} 预期会怎样变化？\n" +
      "2）这个效应在统计上是否显著？\n" +
      "3）在业务上可以如何解读这个效应？\n"
  },
  {
    id: "logistic_reg_or",
    name: "Logistic 回归 OR 解释",
    modelFamily: "logistic_regression",
    template:
      "我们做了一个 Logistic 回归，用 {{xName}} 来预测事件 {{eventName}} 是否发生（0/1）。\n" +
      "结果显示：\n" +
      "- Odds Ratio (OR) = {{orValue}}\n" +
      "- 95% CI = {{ci}}\n" +
      "- p 值 = {{pValue}}\n\n" +
      "请向一个没有统计背景的产品经理解释：\n" +
      "1）OR = {{orValue}} 直观上代表什么？\n" +
      "2）这个结果是否具有统计显著性？\n" +
      "3）在产品决策上，这意味着什么？\n"
  },
  {
    id: "ab_test_summary",
    name: "A/B 测试总结",
    modelFamily: "ab_test",
    template:
      "我们做了一个 A/B 测试：\n" +
      "- 对照组（A）转化率 = {{convA}}\n" +
      "- 处理组（B）转化率 = {{convB}}\n" +
      "- 绝对提升 = {{liftAbs}}\n" +
      "- 相对提升 = {{liftRel}}\n" +
      "- p 值 = {{pValue}}\n" +
      "- 95% CI = {{ci}}\n\n" +
      "请用 3 句话总结给业务负责人：\n" +
      "1）测试目的是什么？\n" +
      "2）主要发现是什么？\n" +
      "3）你建议上线还是继续测试？为什么？\n"
  }
];

// ===== 案例库（每个案例覆盖你的 8 列 Pipeline）=====

export interface CaseItem {
  id: string;
  name: string;
  description: string;     // 问题/任务
  taskType: TaskType;
  yType: YType;
  dataShape: DataShape;
  suggestedPreprocessIds: string[]; // 对应 preprocessRules.id
  suggestedModelIds: string[];      // 对应 modelRules.id
  suggestedVizIds: string[];        // 对应 visualizationRules.id
  interpretationTemplateId?: string;
  notes?: string;          // 额外说明/教学用途
}

export const caseLibrary: CaseItem[] = [
  {
    id: "case_vr_learning",
    name: "VR 教学是否提升学习成绩",
    description: "比较使用 VR 教学系统 vs 传统教学的学生考试成绩，样本约 100 人。",
    taskType: "compare_groups",
    yType: "continuous",
    dataShape: {
      distribution: "normal",
      hasMissing: false,
      hasOutliers: false,
      groups: 2,
      sampleSize: 100
    },
    suggestedPreprocessIds: ["no_issue"],
    suggestedModelIds: ["compare_two_means_ttest"],
    suggestedVizIds: ["viz_compare_groups_continuous"],
    interpretationTemplateId: "ttest_basic",
    notes:
      "这是一个典型的组间均值比较问题。如果是随机分班，则兼具因果解释；否则主要做描述 + 相关推断。"
  },
  {
    id: "case_ai_chat_satisfaction",
    name: "AI 助手是否提升用户满意度",
    description:
      "比较使用 AI 聊天助手功能前后，用户满意度评分（1–7 Likert）。数据近似连续处理。",
    taskType: "compare_groups",
    yType: "continuous",
    dataShape: {
      distribution: "normal",
      hasMissing: true,
      hasOutliers: false,
      groups: 2,
      sampleSize: 300
    },
    suggestedPreprocessIds: ["missing_basic"],
    suggestedModelIds: ["compare_two_means_ttest"],
    suggestedVizIds: ["viz_compare_groups_continuous"],
    interpretationTemplateId: "ttest_basic",
    notes:
      "可用配对 t-test（前后对比）或独立样本 t-test（不同用户）。Likert 可以近似为连续，但也可考虑有序回归。"
  },
  {
    id: "case_churn_prediction",
    name: "预测用户是否流失（Churn）",
    description:
      "给定用户过去 30 天行为特征，预测未来 30 天是否流失（0/1）。",
    taskType: "prediction",
    yType: "binary",
    dataShape: {
      distribution: "unknown",
      hasMissing: true,
      hasOutliers: true,
      sampleSize: 10000
    },
    suggestedPreprocessIds: ["missing_basic", "outliers_winsorize"],
    suggestedModelIds: ["prediction_binary"],
    suggestedVizIds: ["viz_prediction_binary"],
    interpretationTemplateId: "logistic_reg_or",
    notes:
      "可先用 Logistic 回归作为可解释基线，再用 XGBoost 提升预测表现，使用 ROC/AUC 和 PR 曲线评估。"
  },
  {
    id: "case_push_ctr_causal",
    name: "推送策略是否提升点击率（因果）",
    description:
      "为了评估新的推送策略是否提升 CTR，随机将用户分为 A（旧策略）和 B（新策略）。",
    taskType: "causal",
    yType: "binary",
    dataShape: {
      distribution: "unknown",
      hasMissing: false,
      hasOutliers: false,
      groups: 2,
      sampleSize: 50000
    },
    suggestedPreprocessIds: ["no_issue"],
    suggestedModelIds: ["causal_abtest"],
    suggestedVizIds: ["viz_causal_ab"],
    interpretationTemplateId: "ab_test_summary",
    notes:
      "这是标准 A/B 测试场景。可报告转化率差、相对提升、置信区间以及最小可检测效应。"
  },
  {
    id: "case_poisson_support_tickets",
    name: "预测每天工单数量（计数回归）",
    description:
      "客服团队希望预测每天收到的工单数量，以合理配置人力。历史数据记录了每日工单数量及多种特征（如活跃用户数、功能发布等）。",
    taskType: "prediction",
    yType: "count",
    dataShape: {
      distribution: "skewed",
      hasMissing: false,
      hasOutliers: true,
      sampleSize: 365
    },
    suggestedPreprocessIds: ["outliers_winsorize"],
    suggestedModelIds: ["prediction_count"],
    suggestedVizIds: [],
    notes:
      "工单数量是典型计数数据，先检查是否过度离散；如是，则 Poisson 可能不够，需要负二项回归。"
  },
  {
    id: "case_time_to_churn",
    name: "用户留存时间的生存分析",
    description:
      "分析用户从注册到流失的时间，数据包含部分尚未流失的用户（删失数据）。",
    taskType: "relationship",
    yType: "time_series",
    dataShape: {
      distribution: "unknown",
      hasMissing: false,
      hasOutliers: false,
      sampleSize: 5000
    },
    suggestedPreprocessIds: [],
    suggestedModelIds: [],
    suggestedVizIds: [],
    notes:
      "这里更适合使用生存分析（Kaplan–Meier 曲线、Cox 回归）。可扩展规则库时单独为 'time-to-event' 添加模型规则。"
  },
  {
    id: "case_psych_scale_sem",
    name: "构建 AI 信任心理量表",
    description:
      "收集包含多个条目的问卷，测量用户对 AI 系统的信任、可解释性和感知风险等，目标是构建并验证潜在因子结构。",
    taskType: "latent",
    yType: "continuous",
    dataShape: {
      distribution: "normal",
      hasMissing: true,
      hasOutliers: false,
      sampleSize: 800
    },
    suggestedPreprocessIds: ["missing_basic"],
    suggestedModelIds: ["latent_psych_scale"],
    suggestedVizIds: ["viz_latent_sem"],
    notes:
      "典型的 EFA + CFA/SEM 流程：先探索因子，再验证模型拟合（CFI, TLI, RMSEA 等），并估计潜变量之间路径。"
  },
  {
    id: "case_pca_dim_reduction",
    name: "高维行为特征降维做聚类",
    description:
      "几十个行为特征（点击、停留、转化等）用于用户聚类。为便于可视化和聚类稳定性，先做降维。",
    taskType: "latent",
    yType: "continuous",
    dataShape: {
      distribution: "unknown",
      hasMissing: false,
      hasOutliers: true,
      sampleSize: 20000
    },
    suggestedPreprocessIds: ["outliers_winsorize"],
    suggestedModelIds: ["latent_pca"],
    suggestedVizIds: [],
    notes:
      "PCA 可用于提取主成分，之后可用 k-means / GMM 在主成分空间进行聚类，并用二维散点图展示。"
  }
];


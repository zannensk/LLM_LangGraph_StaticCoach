import React, { useState } from "react";
import { PipelineStep } from "./types";
import { PipelineStep as StepComponent } from "./components/PipelineStep";
import { ExplanationPanel } from "./components/ExplanationPanel";
import { runFullPipeline } from "./services/api";

// Agent 步骤定义
const AGENT1_STEPS: PipelineStep[] = [
  { id: "step1", name: "问题定义", status: "pending", agent: "agent1" },
  { id: "step2", name: "变量识别", status: "pending", agent: "agent1" },
];

const AGENT2_STEPS: PipelineStep[] = [
  { id: "step3", name: "任务类型识别", status: "pending", agent: "agent2" },
  { id: "step4", name: "Y 类型判断", status: "pending", agent: "agent2" },
  { id: "step5", name: "数据形态分析", status: "pending", agent: "agent2" },
  { id: "step6", name: "数据预处理", status: "pending", agent: "agent2" },
];

const AGENT3_STEPS: PipelineStep[] = [
  { id: "step7", name: "模型选择", status: "pending", agent: "agent3" },
  { id: "step8", name: "模型训练", status: "pending", agent: "agent3" },
  { id: "step9", name: "结果可视化", status: "pending", agent: "agent3" },
  { id: "step10", name: "业务解释", status: "pending", agent: "agent3" },
];

const App: React.FC = () => {
  const [agent1Steps, setAgent1Steps] = useState<PipelineStep[]>(AGENT1_STEPS);
  const [agent2Steps, setAgent2Steps] = useState<PipelineStep[]>(AGENT2_STEPS);
  const [agent3Steps, setAgent3Steps] = useState<PipelineStep[]>(AGENT3_STEPS);
  
  const [currentStepId, setCurrentStepId] = useState<string | null>(null);
  const [userInput, setUserInput] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [currentExplanation, setCurrentExplanation] = useState<string>("");
  const [currentData, setCurrentData] = useState<any>(null);

  // 获取所有步骤
  const allSteps = [...agent1Steps, ...agent2Steps, ...agent3Steps];
  const currentStep = allSteps.find(s => s.id === currentStepId) || null;

  // 更新步骤状态（通用函数）- 使用函数式更新确保状态正确
  const updateStepStatus = (stepId: string, status: PipelineStep['status'], data?: any) => {
    if (stepId.startsWith('step1') || stepId.startsWith('step2')) {
      setAgent1Steps(prevSteps => 
        prevSteps.map(step => step.id === stepId ? { ...step, status, data } : step)
      );
    } else if (stepId.startsWith('step3') || stepId.startsWith('step4') || 
               stepId.startsWith('step5') || stepId.startsWith('step6')) {
      setAgent2Steps(prevSteps => 
        prevSteps.map(step => step.id === stepId ? { ...step, status, data } : step)
      );
    } else {
      // step7-step10都在这里
      setAgent3Steps(prevSteps => {
        const updated = prevSteps.map(step => {
          if (step.id === stepId) {
            console.log(`Updating ${stepId} - Status: ${status}, Has data: ${!!data}`);
            if (stepId === 'step10' && data) {
              console.log(`Step10 data keys:`, Object.keys(data));
              console.log(`Step10 business_explanation:`, data.business_explanation);
            }
            return { ...step, status, data };
          }
          return step;
        });
        return updated;
      });
    }
  };

  // 运行完整流程
  const handleRunPipeline = async () => {
    if (!userInput.trim()) {
      alert("请输入问题描述");
      return;
    }

    setIsRunning(true);
    setCurrentStepId(null);
    setCurrentExplanation("");
    setCurrentData(null);

    // 重置所有步骤
    setAgent1Steps(AGENT1_STEPS.map(s => ({ ...s, status: 'pending' as const })));
    setAgent2Steps(AGENT2_STEPS.map(s => ({ ...s, status: 'pending' as const })));
    setAgent3Steps(AGENT3_STEPS.map(s => ({ ...s, status: 'pending' as const })));

    try {
      // Agent 1: 步骤1 - 问题定义
      updateStepStatus("step1", "active");
      setCurrentStepId("step1");
      setCurrentExplanation("正在生成问题定义和模拟数据...");
      
      const response = await runFullPipeline(userInput);
      
      if (!response.success) {
        console.error('Pipeline failed:', response);
        throw new Error(response.error || "流程执行失败");
      }
      
      if (!response.data) {
        throw new Error("后端返回数据为空，请检查后端日志");
      }

      const result = response.data;

      // Agent 1: 步骤1 - 问题定义
      updateStepStatus("step1", "completed", result.problem_definition);
      setCurrentStepId("step1");
      setCurrentData(result.problem_definition);
      setCurrentExplanation(result.problem_definition?.explanation || "已生成问题定义和模拟数据");
      await new Promise(resolve => setTimeout(resolve, 1000));

      // Agent 1: 步骤2 - 变量识别
      updateStepStatus("step2", "active");
      setCurrentStepId("step2");
      setCurrentExplanation("正在识别变量...");
      await new Promise(resolve => setTimeout(resolve, 800));
      updateStepStatus("step2", "completed", result.problem_definition);
      setCurrentData(result.problem_definition);
      setCurrentExplanation("变量识别完成");

      // Agent 2: 步骤3 - 任务类型识别
      if (result.pipeline_analysis) {
        updateStepStatus("step3", "active");
        setCurrentStepId("step3");
        setCurrentExplanation("正在识别任务类型...");
        await new Promise(resolve => setTimeout(resolve, 800));
        updateStepStatus("step3", "completed", result.pipeline_analysis);
        setCurrentData(result.pipeline_analysis);
        setCurrentExplanation(`任务类型：${result.pipeline_analysis.task_type || '未知'}`);

        // Agent 2: 步骤4 - Y类型判断
        updateStepStatus("step4", "active");
        setCurrentStepId("step4");
        setCurrentExplanation("正在判断Y类型...");
        await new Promise(resolve => setTimeout(resolve, 800));
        updateStepStatus("step4", "completed", result.pipeline_analysis);
        setCurrentExplanation(`Y类型：${result.pipeline_analysis.y_type || '未知'}`);

        // Agent 2: 步骤5 - 数据形态分析
        updateStepStatus("step5", "active");
        setCurrentStepId("step5");
        setCurrentData(result.pipeline_analysis);
        setCurrentExplanation("正在分析数据形态...");
        await new Promise(resolve => setTimeout(resolve, 1000));
        updateStepStatus("step5", "completed", result.pipeline_analysis);
        setCurrentExplanation("数据形态分析完成");
        await new Promise(resolve => setTimeout(resolve, 1500));

        // Agent 2: 步骤6 - 数据预处理
        updateStepStatus("step6", "active");
        setCurrentStepId("step6");
        setCurrentData(result.pipeline_analysis);
        setCurrentExplanation("正在执行数据预处理...");
        await new Promise(resolve => setTimeout(resolve, 1000));
        updateStepStatus("step6", "completed", result.pipeline_analysis);
        setCurrentExplanation("数据预处理完成：" + 
          (result.pipeline_analysis.preprocess_steps?.length 
            ? result.pipeline_analysis.preprocess_steps.join('; ') 
            : '无需预处理'));
        await new Promise(resolve => setTimeout(resolve, 1500));
      }

      // Agent 3: 步骤7 - 模型选择
      if (result.model_results) {
        updateStepStatus("step7", "active");
        setCurrentStepId("step7");
        setCurrentExplanation("正在选择模型...");
        await new Promise(resolve => setTimeout(resolve, 800));
        updateStepStatus("step7", "completed", result.model_results);
        setCurrentData(result.model_results);
        setCurrentExplanation(`选择的模型：${result.model_results.model || '未知'}`);

        // Agent 3: 步骤8 - 模型训练
        updateStepStatus("step8", "active");
        setCurrentStepId("step8");
        setCurrentData(result.model_results);
        setCurrentExplanation("正在训练模型...");
        await new Promise(resolve => setTimeout(resolve, 1500));
        updateStepStatus("step8", "completed", result.model_results);
        setCurrentData(result.model_results);
        setCurrentExplanation("模型训练完成，已生成结果指标");
        await new Promise(resolve => setTimeout(resolve, 1500));

        // Agent 3: 步骤9 - 结果可视化
        updateStepStatus("step9", "active");
        setCurrentStepId("step9");
        setCurrentData(result.model_results);
        setCurrentExplanation("正在生成可视化图表...");
        await new Promise(resolve => setTimeout(resolve, 1000));
        updateStepStatus("step9", "completed", result.model_results);
        setCurrentData(result.model_results);
        setCurrentExplanation("可视化图表已生成");
        await new Promise(resolve => setTimeout(resolve, 1500));

        // Agent 3: 步骤10 - 业务解释
        updateStepStatus("step10", "active");
        setCurrentStepId("step10");
        setCurrentData(result.model_results);
        setCurrentExplanation("正在生成业务解释...");
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        // 确保业务解释数据存在
        const businessData = {
          ...result.model_results,
          business_explanation: result.model_results?.business_explanation || "业务解释正在生成中..."
        };
        
        // 同步到 Agent3 步骤列表，确保点击时有数据
        setAgent3Steps(prev =>
          prev.map(s => s.id === 'step10'
            ? { ...s, status: 'completed', data: businessData }
            : s)
        );
        updateStepStatus("step10", "completed", businessData);
        
        // 确保step10完成后，保持当前步骤为step10，这样业务解释不会消失
        setCurrentStepId("step10");
        setCurrentData(businessData);
        setCurrentExplanation(businessData.business_explanation || "业务解释已生成");
      }

    } catch (error: any) {
      console.error("Pipeline error:", error);
      const allSteps = [...agent1Steps, ...agent2Steps, ...agent3Steps];
      const activeStep = allSteps.find(s => s.status === 'active');
      if (activeStep) {
        updateStepStatus(activeStep.id, "error");
      }
      const errorMessage = error.message || String(error);
      setCurrentExplanation(`错误: ${errorMessage}\n\n请检查：\n1. 后端服务是否运行在 http://localhost:8000\n2. 查看浏览器控制台（F12）获取详细错误信息\n3. 查看后端终端日志`);
      setCurrentData({ error: errorMessage });
    } finally {
      setIsRunning(false);
      // 不要重置currentStepId，保持当前步骤（特别是step10）的显示
      // 这样业务解释不会在流程结束后消失
    }
  };

  // 处理步骤点击 - 允许点击任何已完成的步骤
  const handleStepClick = (step: PipelineStep) => {
    if (step.status === 'pending') {
      setCurrentExplanation("该步骤尚未完成，无法查看");
      setCurrentData(null);
      return;
    }

    setCurrentStepId(step.id);

    // 若当前step无数据，尝试从已保存的步骤中获取
    const allSteps = [...agent1Steps, ...agent2Steps, ...agent3Steps];
    const stored = step.data ? step : allSteps.find(s => s.id === step.id);
    const data = stored?.data || null;
    setCurrentData(data);

    if (!data) {
      setCurrentExplanation("该步骤暂无数据");
      return;
    }

    if (['step1', 'step2'].includes(step.id)) {
      setCurrentExplanation(data.explanation || "Agent 1: 问题定义和变量识别");
    } else if (['step3', 'step4', 'step5', 'step6'].includes(step.id)) {
      if (step.id === 'step3') {
        setCurrentExplanation(`任务类型：${data.task_type || '未知'}`);
      } else if (step.id === 'step4') {
        setCurrentExplanation(`Y类型：${data.y_type || '未知'}`);
      } else if (step.id === 'step5') {
        setCurrentExplanation("数据形态分析完成");
      } else if (step.id === 'step6') {
        setCurrentExplanation("数据预处理完成：" +
          (data.preprocess_steps?.length
            ? data.preprocess_steps.join('; ')
            : '无需预处理'));
      }
    } else if (['step7', 'step8', 'step9', 'step10'].includes(step.id)) {
      if (step.id === 'step7') {
        setCurrentExplanation(`选择的模型：${data.model || '未知'}`);
      } else if (step.id === 'step8') {
        setCurrentExplanation("模型训练完成，已生成结果指标");
      } else if (step.id === 'step9') {
        setCurrentExplanation("可视化图表已生成");
      } else if (step.id === 'step10') {
        setCurrentExplanation(data.business_explanation || "业务解释数据未找到，请检查后端是否成功生成");
      }
    } else {
      setCurrentExplanation("该步骤暂无解释");
    }
  };

  return (
    <div className="h-screen w-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-slate-50 flex flex-col overflow-hidden">
      {/* 顶部工具栏 */}
      <div className="border-b border-slate-800/50 bg-slate-900/80 backdrop-blur-sm p-4 shadow-lg">
        <div className="max-w-[1920px] mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-emerald-500 to-blue-500 rounded-lg flex items-center justify-center text-xl font-bold">
              📊
            </div>
            <h1 className="text-2xl font-bold bg-gradient-to-r from-emerald-400 to-blue-400 bg-clip-text text-transparent">
              Stats Pipeline Builder
            </h1>
          </div>
          <div className="flex items-center gap-4 flex-1 max-w-2xl ml-8">
            <input
              type="text"
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              placeholder="输入你的研究问题，例如：VR 教学是否提升学习成绩？"
              className="flex-1 bg-slate-800/80 border border-slate-700/50 rounded-xl px-4 py-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-emerald-500/50 focus:border-emerald-500/50 transition-all"
              disabled={isRunning}
              onKeyPress={(e) => e.key === 'Enter' && !isRunning && handleRunPipeline()}
            />
            <button
              onClick={handleRunPipeline}
              disabled={isRunning || !userInput.trim()}
              className="px-6 py-3 bg-gradient-to-r from-emerald-600 to-emerald-500 hover:from-emerald-700 hover:to-emerald-600 disabled:from-slate-700 disabled:to-slate-700 disabled:text-slate-500 disabled:cursor-not-allowed text-white rounded-xl font-semibold text-sm transition-all shadow-lg hover:shadow-emerald-500/50 disabled:shadow-none"
            >
              {isRunning ? "运行中..." : "运行流程"}
            </button>
          </div>
        </div>
      </div>

      {/* 主内容区：左侧三列 + 右侧解释 */}
      <div className="flex-1 flex overflow-hidden">
        {/* 左侧：三列 Agent 步骤 */}
        <div className="w-[600px] border-r border-slate-800/50 bg-slate-900/40 backdrop-blur-sm overflow-y-auto">
          <div className="p-4 grid grid-cols-3 gap-4 h-full">
            {/* Agent 1 列 */}
            <div className="space-y-3">
              <div className="sticky top-0 z-10 bg-gradient-to-r from-blue-600/20 to-blue-500/10 border border-blue-500/30 rounded-lg p-3 mb-3 backdrop-blur-sm">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 bg-blue-500 rounded-lg flex items-center justify-center text-white font-bold text-sm">
                    1
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-blue-400">Agent 1</h3>
                    <p className="text-xs text-slate-400">问题 & 数据</p>
                  </div>
                </div>
              </div>
              <div className="space-y-2">
                {agent1Steps.map((step) => (
                  <StepComponent
                    key={step.id}
                    step={step}
                    isActive={currentStepId === step.id}
                    onClick={() => handleStepClick(step)}
                    stepNumber={parseInt(step.id.replace('step', ''))}
                  />
                ))}
              </div>
            </div>

            {/* Agent 2 列 */}
            <div className="space-y-3">
              <div className="sticky top-0 z-10 bg-gradient-to-r from-purple-600/20 to-purple-500/10 border border-purple-500/30 rounded-lg p-3 mb-3 backdrop-blur-sm">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 bg-purple-500 rounded-lg flex items-center justify-center text-white font-bold text-sm">
                    2
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-purple-400">Agent 2</h3>
                    <p className="text-xs text-slate-400">分析 & 预处理</p>
                  </div>
                </div>
              </div>
              <div className="space-y-2">
                {agent2Steps.map((step) => (
                  <StepComponent
                    key={step.id}
                    step={step}
                    isActive={currentStepId === step.id}
                    onClick={() => handleStepClick(step)}
                    stepNumber={parseInt(step.id.replace('step', ''))}
                  />
                ))}
              </div>
            </div>

            {/* Agent 3 列 */}
            <div className="space-y-3">
              <div className="sticky top-0 z-10 bg-gradient-to-r from-emerald-600/20 to-emerald-500/10 border border-emerald-500/30 rounded-lg p-3 mb-3 backdrop-blur-sm">
                <div className="flex items-center gap-2">
                  <div className="w-8 h-8 bg-emerald-500 rounded-lg flex items-center justify-center text-white font-bold text-sm">
                    3
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-emerald-400">Agent 3</h3>
                    <p className="text-xs text-slate-400">建模 & 解释</p>
                  </div>
                </div>
              </div>
              <div className="space-y-2">
                {agent3Steps.map((step) => (
                  <StepComponent
                    key={step.id}
                    step={step}
                    isActive={currentStepId === step.id}
                    onClick={() => handleStepClick(step)}
                    stepNumber={parseInt(step.id.replace('step', ''))}
                  />
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* 右侧：解释面板 */}
        <div className="flex-1 bg-slate-950/50 overflow-hidden">
          <ExplanationPanel
            step={currentStep}
            explanation={currentExplanation}
            data={currentData}
          />
        </div>
      </div>
    </div>
  );
};

export default App;

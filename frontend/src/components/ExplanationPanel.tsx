import React from 'react';
import { PipelineStep } from '../types';

interface ExplanationPanelProps {
  step: PipelineStep | null;
  explanation?: string;
  data?: any;
}

// Agent 1 数据预览表格组件
const DataPreviewTable: React.FC<{ data: any[] }> = ({ data }) => {
  if (!data || !Array.isArray(data) || data.length === 0) {
    return <div className="text-slate-500 text-sm">数据为空</div>;
  }
  
  try {
    const firstRow = data[0];
    if (!firstRow || typeof firstRow !== 'object') {
      return <div className="text-slate-500 text-sm">数据格式错误</div>;
    }
    
    const columns = Object.keys(firstRow);
    if (columns.length === 0) {
      return <div className="text-slate-500 text-sm">数据无列</div>;
    }
    
    return (
      <div className="overflow-x-auto">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="border-b border-slate-700">
              {columns.map(col => (
                <th key={col} className="text-left p-2 text-slate-400 font-semibold">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.slice(0, 10).map((row, idx) => (
              <tr key={idx} className="border-b border-slate-800 hover:bg-slate-800/30">
                {columns.map(col => (
                  <td key={col} className="p-2 text-slate-300">
                    {row[col] === null || row[col] === undefined ? '' : 
                     typeof row[col] === 'number' ? (isNaN(row[col]) ? '' : row[col].toFixed(2)) : 
                     String(row[col])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {data.length > 10 && (
          <div className="text-xs text-slate-500 mt-2 text-center">
            显示前 10 行，共 {data.length} 行
          </div>
        )}
      </div>
    );
  } catch (error) {
    console.error('DataPreviewTable error:', error);
    return <div className="text-red-400 text-sm">渲染数据表格时出错: {error instanceof Error ? error.message : '未知错误'}</div>;
  }
};

// 数据形态可视化组件
const DataShapeVisualization: React.FC<{ dataShape: any }> = ({ dataShape }) => {
  if (!dataShape) return null;
  
  return (
    <div className="grid grid-cols-2 gap-4">
      <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700">
        <div className="text-xs text-slate-400 mb-1">样本量</div>
        <div className="text-2xl font-bold text-emerald-400">{dataShape.sampleSize || 'N/A'}</div>
      </div>
      <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700">
        <div className="text-xs text-slate-400 mb-1">分布</div>
        <div className="text-lg font-semibold text-blue-400 capitalize">
          {dataShape.distribution || 'unknown'}
        </div>
      </div>
      <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700">
        <div className="text-xs text-slate-400 mb-1">缺失值</div>
        <div className={`text-lg font-semibold ${dataShape.hasMissing ? 'text-red-400' : 'text-emerald-400'}`}>
          {dataShape.hasMissing ? '是' : '否'}
        </div>
      </div>
      <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700">
        <div className="text-xs text-slate-400 mb-1">离群值</div>
        <div className={`text-lg font-semibold ${dataShape.hasOutliers ? 'text-red-400' : 'text-emerald-400'}`}>
          {dataShape.hasOutliers ? '是' : '否'}
        </div>
      </div>
      {dataShape.groups && (
        <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700 col-span-2">
          <div className="text-xs text-slate-400 mb-1">组数</div>
          <div className="text-lg font-semibold text-purple-400">{dataShape.groups} 组</div>
        </div>
      )}
    </div>
  );
};

// 模型指标解释组件
const MetricExplanation: React.FC<{ metric: string; value: any }> = ({ metric, value }) => {
  const explanations: Record<string, string> = {
    'p_value': 'p值：在零假设为真的前提下，观察到当前结果或更极端结果的概率。p < 0.05 通常认为统计显著。',
    't_statistic': 't统计量：衡量两组均值差异相对于标准误差的大小。绝对值越大，差异越明显。',
    'mean_difference': '均值差：两组均值的直接差值，表示实际效应大小。',
    'ci_95_lower': '95%置信区间下界：真实效应大小的95%置信区间的下限。',
    'ci_95_upper': '95%置信区间上界：真实效应大小的95%置信区间的上限。',
    'significant': '统计显著性：p < 0.05 时为true，表示两组差异在统计上显著。',
    'group1_mean': '组1均值：第一组的平均值。',
    'group2_mean': '组2均值：第二组的平均值。',
    'r2_score': 'R²得分：模型解释的方差比例，范围0-1，越接近1越好。',
    'accuracy': '准确率：分类正确的样本占总样本的比例。',
    'auc': 'AUC：ROC曲线下面积，衡量分类模型性能，范围0-1，越接近1越好。',
  };
  
  const explanation = explanations[metric] || '';
  
  return (
    <div className="bg-slate-800/30 rounded-lg p-3 border border-slate-700">
      <div className="flex justify-between items-start mb-1">
        <span className="text-sm font-semibold text-slate-300">{metric}</span>
        <span className="text-sm font-mono text-emerald-400">
          {typeof value === 'boolean' ? (value ? 'True' : 'False') : String(value)}
        </span>
      </div>
      {explanation && (
        <div className="text-xs text-slate-400 mt-2 leading-relaxed">{explanation}</div>
      )}
    </div>
  );
};

export const ExplanationPanel: React.FC<ExplanationPanelProps> = ({
  step,
  explanation,
  data
}) => {
  if (!step) {
    return (
      <div className="h-full flex items-center justify-center text-slate-500">
        <div className="text-center">
          <div className="text-4xl mb-4">📊</div>
          <p className="text-lg font-semibold mb-2">欢迎使用 Stats Pipeline Builder</p>
          <p className="text-sm">点击左侧步骤查看详细解释和结果</p>
        </div>
      </div>
    );
  }

  // 根据步骤ID判断属于哪个Agent
  const getAgentInfo = () => {
    if (['step1', 'step2'].includes(step.id)) return { name: 'Agent 1', colorClass: 'bg-blue-500/20 text-blue-400 border-blue-500/30' };
    if (['step3', 'step4', 'step5', 'step6'].includes(step.id)) return { name: 'Agent 2', colorClass: 'bg-purple-500/20 text-purple-400 border-purple-500/30' };
    if (['step7', 'step8', 'step9', 'step10'].includes(step.id)) return { name: 'Agent 3', colorClass: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30' };
    return { name: 'Unknown', colorClass: 'bg-slate-500/20 text-slate-400 border-slate-500/30' };
  };

  const agentInfo = getAgentInfo();

  return (
    <div className="h-full overflow-y-auto p-6 space-y-6">
      {/* Agent 标识和步骤标题 */}
      <div className="border-b border-slate-700 pb-4">
        <div className="flex items-center gap-3 mb-2">
          <span className={`px-3 py-1 rounded text-xs font-semibold ${agentInfo.colorClass}`}>
            {agentInfo.name}
          </span>
          <h2 className="text-2xl font-bold text-slate-100">{step.name}</h2>
        </div>
        <div className="flex items-center gap-2">
          <span className={`
            px-2 py-1 rounded text-xs font-semibold
            ${step.status === 'completed' ? 'bg-emerald-500/20 text-emerald-400' : ''}
            ${step.status === 'active' ? 'bg-blue-500/20 text-blue-400' : ''}
            ${step.status === 'error' ? 'bg-red-500/20 text-red-400' : ''}
            ${step.status === 'pending' ? 'bg-slate-700 text-slate-400' : ''}
          `}>
            {step.status === 'completed' ? '已完成' : ''}
            {step.status === 'active' ? '进行中' : ''}
            {step.status === 'error' ? '错误' : ''}
            {step.status === 'pending' ? '待处理' : ''}
          </span>
        </div>
      </div>

      {/* Agent 1: 问题定义和变量识别 */}
      {['step1', 'step2'].includes(step.id) && data && (
        <>
          {/* 问题定义 */}
          {data.problem && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-blue-400 mb-3 flex items-center gap-2">
                <span>📝</span>
                <span>问题定义</span>
              </h3>
              <p className="text-slate-300 leading-relaxed">{data.problem}</p>
            </div>
          )}

          {/* 变量识别 */}
          <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
            <h3 className="text-sm font-semibold text-blue-400 mb-3 flex items-center gap-2">
              <span>🔍</span>
              <span>变量识别</span>
            </h3>
            {data.variables && (data.variables.y || (data.variables.x && data.variables.x.length > 0) || (data.variables.control && data.variables.control.length > 0)) ? (
              <div className="space-y-3">
                {data.variables.y && (
                  <div className="bg-slate-900/50 rounded p-3">
                    <div className="text-xs text-slate-400 mb-1">因变量 (Y)</div>
                    <div className="text-emerald-400 font-semibold">{data.variables.y}</div>
                    <div className="text-xs text-slate-500 mt-1">这是我们要分析或预测的目标变量</div>
                  </div>
                )}
                {data.variables.x && data.variables.x.length > 0 && (
                  <div className="bg-slate-900/50 rounded p-3">
                    <div className="text-xs text-slate-400 mb-1">自变量 (X)</div>
                    <div className="flex flex-wrap gap-2 mb-2">
                      {data.variables?.x?.map((x: string, idx: number) => (
                        <span key={idx} className="px-2 py-1 bg-blue-500/20 text-blue-400 rounded text-sm">
                          {x}
                        </span>
                      )) || <span className="text-slate-500 text-sm">未识别X变量</span>}
                    </div>
                    <div className="text-xs text-slate-500">这些变量用于解释或预测因变量的变化</div>
                  </div>
                )}
                {data.variables.control && data.variables.control.length > 0 && (
                  <div className="bg-slate-900/50 rounded p-3">
                    <div className="text-xs text-slate-400 mb-1">控制变量</div>
                    <div className="flex flex-wrap gap-2 mb-2">
                      {data.variables?.control?.map((c: string, idx: number) => (
                        <span key={idx} className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded text-sm">
                          {c}
                        </span>
                      )) || <span className="text-slate-500 text-sm">无控制变量</span>}
                    </div>
                    <div className="text-xs text-slate-500">用于控制其他可能影响结果的变量</div>
                  </div>
                )}
              </div>
            ) : (
              <div className="bg-slate-900/50 rounded p-4 text-center">
                <div className="text-slate-400 text-sm mb-2">⚠️ 变量信息未识别</div>
                <div className="text-xs text-slate-500">
                  {data.dataset_preview && data.dataset_preview.length > 0 ? (
                    <>
                      <p>数据列：{Object.keys(data.dataset_preview[0]).join(', ')}</p>
                      <p className="mt-1">请检查数据列名是否符合预期</p>
                    </>
                  ) : (
                    <p>暂无数据预览信息</p>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* 数据预览 */}
          {data.dataset_preview && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-blue-400 mb-3 flex items-center gap-2">
                <span>📊</span>
                <span>数据预览</span>
              </h3>
              <DataPreviewTable data={data.dataset_preview} />
            </div>
          )}

          {/* Agent 1 解释 */}
          {explanation && (
            <div className="bg-blue-500/10 rounded-lg p-4 border border-blue-500/30">
              <h3 className="text-sm font-semibold text-blue-400 mb-3 flex items-center gap-2">
                <span>💡</span>
                <span>Agent 1 解释</span>
              </h3>
              <p className="text-slate-300 leading-relaxed whitespace-pre-wrap">{explanation}</p>
            </div>
          )}
        </>
      )}

      {/* Agent 2: 任务类型、Y类型、数据形态、预处理 */}
      {['step3', 'step4', 'step5', 'step6'].includes(step.id) && data && (
        <>
          {/* 任务类型 */}
          {step.id === 'step3' && data.task_type && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-purple-400 mb-3 flex items-center gap-2">
                <span>🎯</span>
                <span>任务类型识别</span>
              </h3>
              <div className="bg-purple-500/20 rounded-lg p-4 border border-purple-500/30">
                <div className="text-2xl font-bold text-purple-400 capitalize">{data.task_type}</div>
                <div className="text-xs text-slate-400 mt-2">
                  {data.task_type === 'compare_groups' && '比较两组或多组之间的差异'}
                  {data.task_type === 'prediction' && '预测目标变量的值'}
                  {data.task_type === 'relationship' && '分析变量之间的相关关系'}
                  {data.task_type === 'causal' && '推断因果关系'}
                  {data.task_type === 'latent' && '构建潜变量模型'}
                </div>
              </div>
            </div>
          )}

          {/* Y类型 */}
          {step.id === 'step4' && data.y_type && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-purple-400 mb-3 flex items-center gap-2">
                <span>📈</span>
                <span>Y 类型判断</span>
              </h3>
              <div className="bg-purple-500/20 rounded-lg p-4 border border-purple-500/30">
                <div className="text-2xl font-bold text-purple-400 capitalize">{data.y_type}</div>
                <div className="text-xs text-slate-400 mt-2">
                  {data.y_type === 'continuous' && '连续变量：可以取任意数值'}
                  {data.y_type === 'binary' && '二分类变量：只有两个取值（0/1）'}
                  {data.y_type === 'multiclass' && '多分类变量：有多个类别'}
                  {data.y_type === 'count' && '计数变量：非负整数'}
                  {data.y_type === 'ordinal' && '有序变量：有顺序的类别'}
                </div>
              </div>
            </div>
          )}

          {/* 数据形态分析 */}
          {step.id === 'step5' && data.data_shape && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-purple-400 mb-3 flex items-center gap-2">
                <span>📊</span>
                <span>数据形态分析</span>
              </h3>
              <DataShapeVisualization dataShape={data.data_shape} />
            </div>
          )}

          {/* 数据预处理 */}
          {step.id === 'step6' && data.preprocess_steps && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-purple-400 mb-3 flex items-center gap-2">
                <span>🔧</span>
                <span>数据预处理步骤</span>
              </h3>
              <div className="space-y-3">
                {(data.preprocess_steps || []).map((stepItem: any, idx: number) => {
                  // 处理stepItem可能是字符串或对象的情况
                  const stepText = typeof stepItem === 'string' ? stepItem : 
                                   stepItem?.action || stepItem?.step || JSON.stringify(stepItem);
                  const stepExplanation = typeof stepItem === 'object' && stepItem?.explanation ? 
                                          stepItem.explanation : 
                                          (data.preprocess_explanations && data.preprocess_explanations[idx] ? 
                                           data.preprocess_explanations[idx] : '');
                  
                  return (
                    <div key={idx} className="bg-purple-500/10 rounded-lg p-4 border border-purple-500/20">
                      <div className="flex items-start gap-3 mb-2">
                        <span className="text-purple-400 font-bold text-lg">{idx + 1}.</span>
                        <div className="flex-1">
                          <div className="text-slate-200 font-semibold text-sm mb-1">{stepText}</div>
                          {stepExplanation && (
                            <div className="text-slate-400 text-xs leading-relaxed mt-2 pl-4 border-l-2 border-purple-500/30">
                              {stepExplanation}
                            </div>
                          )}
                          {typeof stepItem === 'object' && stepItem?.overall_explanation && (
                            <div className="text-slate-500 text-xs leading-relaxed mt-2 pl-4 border-l-2 border-purple-500/20 italic">
                              {stepItem.overall_explanation}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Agent 2 解释 */}
          {explanation && (
            <div className="bg-purple-500/10 rounded-lg p-4 border border-purple-500/30">
              <h3 className="text-sm font-semibold text-purple-400 mb-3 flex items-center gap-2">
                <span>💡</span>
                <span>Agent 2 解释</span>
              </h3>
              <p className="text-slate-300 leading-relaxed whitespace-pre-wrap">{explanation}</p>
            </div>
          )}
        </>
      )}

      {/* Agent 3: 模型选择、训练、可视化、业务解释 */}
      {['step7', 'step8', 'step9', 'step10'].includes(step.id) && data && (
        <>
          {/* 模型选择 */}
          {step.id === 'step7' && data.model && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-emerald-400 mb-3 flex items-center gap-2">
                <span>🤖</span>
                <span>模型选择</span>
              </h3>
              <div className="bg-emerald-500/20 rounded-lg p-4 border border-emerald-500/30">
                <div className="text-xl font-bold text-emerald-400">{data.model}</div>
                <div className="text-xs text-slate-400 mt-2">
                  {data.model.includes('t-test') && '独立样本t检验：适用于比较两组连续变量的均值，要求数据近似正态分布'}
                  {data.model.includes('Logistic') && '逻辑回归：适用于二分类预测问题，输出概率值'}
                  {data.model.includes('Linear') && '线性回归：适用于连续变量预测，建立线性关系'}
                  {data.model.includes('ANOVA') && '方差分析：适用于比较多组均值'}
                </div>
              </div>
            </div>
          )}

          {/* 模型结果表 */}
          {['step8', 'step9', 'step10'].includes(step.id) && data.metrics && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-emerald-400 mb-3 flex items-center gap-2">
                <span>📊</span>
                <span>模型结果</span>
              </h3>
              <div className="space-y-2">
                {data.metrics && Object.entries(data.metrics).map(([key, value]) => (
                  <MetricExplanation key={key} metric={key} value={value} />
                ))}
              </div>
            </div>
          )}

          {/* 可视化 */}
          {['step9', 'step10'].includes(step.id) && data && (
            <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
              <h3 className="text-sm font-semibold text-emerald-400 mb-3 flex items-center gap-2">
                <span>📈</span>
                <span>可视化图表</span>
              </h3>
              {(() => {
                const vizBase64 = data.visualization_base64;
                console.log("Rendering visualization for step:", step.id);
                console.log("Has visualization_base64:", !!vizBase64);
                console.log("visualization_base64 type:", typeof vizBase64);
                console.log("visualization_base64 length:", vizBase64?.length || 0);
                
                // 检查 visualization_base64 是否存在且有效
                if (vizBase64 && typeof vizBase64 === 'string' && vizBase64.trim().length > 100) {
                  // 确保 base64 字符串没有多余的空格或换行
                  const cleanBase64 = vizBase64.trim().replace(/\s/g, '');
                  
                  // 验证 base64 字符串格式（PNG 图片应该以 iVBORw0KGgo 开头）
                  const isValidBase64 = /^[A-Za-z0-9+/=]+$/.test(cleanBase64);
                  const isPNG = cleanBase64.startsWith('iVBORw0KGgo');
                  
                  console.log("Base64 validation:", {
                    isValidBase64,
                    isPNG,
                    length: cleanBase64.length,
                    first20Chars: cleanBase64.substring(0, 20),
                    last20Chars: cleanBase64.substring(Math.max(0, cleanBase64.length - 20))
                  });
                  
                  if (!isValidBase64 || !isPNG) {
                    console.warn("Invalid base64 or not PNG format!");
                  }
                  
                  const imageSrc = `data:image/png;base64,${cleanBase64}`;
                  
                  return (
                    <div className="bg-slate-900/50 rounded-lg p-4">
                      <img 
                        src={imageSrc}
                        alt="Visualization"
                        className="w-full rounded-lg shadow-lg bg-slate-800"
                        style={{ 
                          maxWidth: '100%', 
                          height: 'auto',
                          display: 'block',
                          backgroundColor: '#1e293b' // 确保背景色匹配
                        }}
                        crossOrigin="anonymous"
                        onError={(e) => {
                          console.error("Image load error:", e);
                          console.error("Error details:", {
                            src: imageSrc.substring(0, 100) + '...',
                            base64Length: cleanBase64.length,
                            firstChars: cleanBase64.substring(0, 50),
                            lastChars: cleanBase64.substring(cleanBase64.length - 50)
                          });
                          const target = e.currentTarget;
                          const parent = target.parentElement;
                          if (parent) {
                            parent.innerHTML = `
                              <div class="bg-red-900/20 rounded-lg p-4 border border-red-700 text-center">
                                <div class="text-2xl mb-2">❌</div>
                                <p class="text-red-400 text-sm font-semibold mb-2">图表加载失败</p>
                                <div class="text-left text-xs text-slate-400 space-y-1">
                                  <p>Base64长度: ${cleanBase64.length}</p>
                                  <p>格式验证: ${isValidBase64 ? '✓' : '✗'}</p>
                                  <p>PNG格式: ${isPNG ? '✓' : '✗'}</p>
                                  <p class="break-all">前50字符: ${cleanBase64.substring(0, 50)}</p>
                                  <p class="break-all">后50字符: ${cleanBase64.substring(Math.max(0, cleanBase64.length - 50))}</p>
                                </div>
                                <p class="text-slate-500 text-xs mt-2">请检查后端是否正确生成了PNG图片</p>
                              </div>
                            `;
                          }
                        }}
                        onLoad={(e) => {
                          console.log("✅ Image loaded successfully!");
                          console.log("Image details:", {
                            naturalWidth: e.currentTarget.naturalWidth,
                            naturalHeight: e.currentTarget.naturalHeight,
                            base64Length: cleanBase64.length
                          });
                        }}
                      />
                    </div>
                  );
                } else {
                  return (
                    <div className="bg-slate-900/50 rounded-lg p-8 border-2 border-dashed border-slate-700 text-center">
                      <div className="text-4xl mb-2">📊</div>
                      <p className="text-slate-400 text-sm">可视化图表未生成</p>
                      <p className="text-slate-500 text-xs mt-1">
                        {vizBase64 ? `Base64存在但为空 (类型: ${typeof vizBase64})` : '数据中缺少 visualization_base64 字段'}
                      </p>
                      <p className="text-slate-600 text-xs mt-1">请检查后端是否正确生成了图表</p>
                      <div className="mt-4 text-left text-xs text-slate-500">
                        <p>数据键: {Object.keys(data).join(', ')}</p>
                      </div>
                    </div>
                  );
                }
              })()}
            </div>
          )}

          {/* 业务解释 */}
          {step.id === 'step10' && data && (
            <div className="bg-gradient-to-r from-emerald-500/10 to-blue-500/10 rounded-lg p-6 border border-emerald-500/30">
              <h3 className="text-lg font-semibold text-emerald-400 mb-4 flex items-center gap-2">
                <span>💼</span>
                <span>业务解释</span>
              </h3>
              {data.business_explanation ? (
                <div className="bg-slate-900/30 rounded-lg p-4 mb-4">
                  <p className="text-slate-200 leading-relaxed whitespace-pre-wrap text-base">
                    {data.business_explanation}
                  </p>
                </div>
              ) : (
                <div className="bg-slate-900/30 rounded-lg p-4 mb-4 border border-yellow-500/30">
                  <p className="text-yellow-400 text-sm">
                    ⚠️ 业务解释数据未找到。请检查：
                    <br />1. 后端是否成功生成了业务解释
                    <br />2. 数据是否正确传递到前端
                    <br />3. 查看浏览器控制台（F12）获取详细信息
                  </p>
                  <p className="text-slate-400 text-xs mt-2">
                    Debug信息：data keys = {data ? Object.keys(data).join(', ') : 'null'}
                  </p>
                </div>
              )}
              
              {/* 业务总结（3行） */}
              <div className="mt-4 space-y-2">
                <h4 className="text-sm font-semibold text-emerald-400 mb-2">📋 业务总结</h4>
                <div className="space-y-2 text-sm">
                  {(() => {
                    // 从业务解释中提取总结信息
                    const explanation = data.business_explanation || '';
                    const lines = explanation.split('\n').filter(l => l.trim());
                    
                    // 尝试提取三个问题的答案
                    let analysis = '';
                    let findings = '';
                    let implications = '';
                    
                    // 简单提取逻辑：查找包含关键词的句子
                    lines.forEach(line => {
                      const lower = line.toLowerCase();
                      if (lower.includes('分析') || lower.includes('进行') || lower.includes('使用') || lower.includes('模型')) {
                        if (!analysis) analysis = line.trim();
                      } else if (lower.includes('发现') || lower.includes('结果') || lower.includes('显示') || lower.includes('差异') || lower.includes('显著') || lower.includes('p值') || lower.includes('p=')) {
                        if (!findings) findings = line.trim();
                      } else if (lower.includes('意味着') || lower.includes('建议') || lower.includes('决策') || lower.includes('业务') || lower.includes('可以') || lower.includes('应该')) {
                        if (!implications) implications = line.trim();
                      }
                    });
                    
                    // 如果没有提取到，使用前3行
                    if (!analysis && lines.length > 0) analysis = lines[0];
                    if (!findings && lines.length > 1) findings = lines[1];
                    if (!implications && lines.length > 2) implications = lines[2];
                    
                    // 如果还是没有，使用默认值
                    if (!analysis) {
                      analysis = data.model ? `我们使用${data.model}进行了统计分析` : '我们进行了统计分析';
                    }
                    if (!findings && data.metrics) {
                      const metricKeys = Object.keys(data.metrics);
                      if (metricKeys.length > 0) {
                        findings = `模型结果显示：${metricKeys.slice(0, 3).map(k => `${k}=${data.metrics[k]}`).join(', ')}`;
                      }
                    }
                    if (!findings) findings = '请查看模型结果部分获取详细发现。';
                    if (!implications) implications = '分析结果为业务决策提供了数据支持，建议结合具体业务场景进行解读。';
                    
                    return (
                      <>
                        <div className="bg-slate-800/50 rounded-lg p-4 border-l-4 border-emerald-500">
                          <div className="text-emerald-400 font-semibold mb-2">1. 我们进行了什么分析？</div>
                          <div className="text-slate-300 text-sm leading-relaxed">
                            {analysis}
                          </div>
                        </div>
                        <div className="bg-slate-800/50 rounded-lg p-4 border-l-4 border-blue-500">
                          <div className="text-blue-400 font-semibold mb-2">2. 主要发现是什么？</div>
                          <div className="text-slate-300 text-sm leading-relaxed">
                            {findings}
                          </div>
                        </div>
                        <div className="bg-slate-800/50 rounded-lg p-4 border-l-4 border-purple-500">
                          <div className="text-purple-400 font-semibold mb-2">3. 这对业务决策意味着什么？</div>
                          <div className="text-slate-300 text-sm leading-relaxed">
                            {implications}
                          </div>
                        </div>
                      </>
                    );
                  })()}
                </div>
              </div>
            </div>
          )}

          {/* Agent 3 解释 */}
          {explanation && step.id !== 'step10' && (
            <div className="bg-emerald-500/10 rounded-lg p-4 border border-emerald-500/30">
              <h3 className="text-sm font-semibold text-emerald-400 mb-3 flex items-center gap-2">
                <span>💡</span>
                <span>Agent 3 解释</span>
              </h3>
              <p className="text-slate-300 leading-relaxed whitespace-pre-wrap">{explanation}</p>
            </div>
          )}
        </>
      )}

      {/* 通用解释（如果没有特定Agent内容） */}
      {explanation && !['step1', 'step2', 'step3', 'step4', 'step5', 'step6', 'step7', 'step8', 'step9', 'step10'].includes(step.id) && (
        <div className="bg-slate-800/50 rounded-lg p-4 border border-slate-700">
          <h3 className="text-sm font-semibold text-emerald-400 mb-3 flex items-center gap-2">
            <span>💡</span>
            <span>解释</span>
          </h3>
          <p className="text-slate-300 leading-relaxed whitespace-pre-wrap">{explanation}</p>
        </div>
      )}

      {/* 默认提示 */}
      {!explanation && !data && (
        <div className="text-center text-slate-500 py-8">
          <p>暂无数据</p>
        </div>
      )}
    </div>
  );
};

import { 
  TaskType, 
  YType, 
  DataShape, 
  PreprocessRule, 
  ModelRule, 
  VisualizationRule,
  preprocessRules,
  modelRules,
  visualizationRules
} from '../rules';

// 匹配预处理规则
export function matchPreprocessRules(dataShape: DataShape): PreprocessRule[] {
  return preprocessRules.filter((rule) => {
    const cond = rule.condition;
    return (
      (cond.hasMissing === undefined || cond.hasMissing === dataShape.hasMissing) &&
      (cond.hasOutliers === undefined || cond.hasOutliers === dataShape.hasOutliers) &&
      (cond.distribution === undefined || cond.distribution === dataShape.distribution)
    );
  });
}

// 匹配模型规则
export function matchModelRules(
  taskType: TaskType | undefined,
  yType: YType | undefined,
  dataShape: DataShape,
  randomized?: boolean
): ModelRule[] {
  if (!taskType) return [];
  
  return modelRules.filter((rule) => {
    // 必须匹配任务类型
    if (rule.taskType !== taskType) return false;
    
    // 如果规则要求特定 Y 类型，必须匹配
    if (rule.yType && rule.yType !== yType) return false;
    
    // 检查额外条件
    const extra = rule.extraConditions || {};
    const s = dataShape;
    
    // 组数匹配
    if (extra.groups !== undefined) {
      if (extra.groups === 2 && s.groups !== 2) return false;
      if (extra.groups === "multi" && (!s.groups || s.groups <= 2)) return false;
    }
    
    // 分布匹配
    if (extra.distribution && extra.distribution !== s.distribution) return false;
    
    // 随机化匹配（用于因果推断）
    if (extra.randomized !== undefined && extra.randomized !== randomized) return false;
    
    return true;
  });
}

// 匹配可视化规则
export function matchVisualizationRules(
  taskType: TaskType | undefined,
  yType: YType | undefined
): VisualizationRule[] {
  if (!taskType) return [];
  
  return visualizationRules.filter((rule) => {
    if (rule.taskType !== taskType) return false;
    if (rule.yType && rule.yType !== yType) return false;
    return true;
  });
}


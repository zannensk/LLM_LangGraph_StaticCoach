// 类型定义

export interface PipelineStep {
  id: string;
  name: string;
  status: 'pending' | 'active' | 'completed' | 'error';
  data?: any;
  agent?: 'agent1' | 'agent2' | 'agent3';
}

export interface AgentResponse {
  success: boolean;
  data?: any;
  error?: string;
  explanation?: string;
}

export interface ProblemDefinition {
  problem: string;
  variables?: {
    y?: string;
    x?: string[];
    control?: string[];
  };
  dataset_csv?: string;
}

export interface PipelineAnalysis {
  task_type?: string;
  y_type?: string;
  data_shape?: {
    distribution?: string;
    hasMissing?: boolean;
    hasOutliers?: boolean;
    sampleSize?: number;
    groups?: number;
  };
  preprocess_steps?: string[];
  clean_dataset_csv?: string;
}

export interface ModelResults {
  model: string;
  metrics: {
    [key: string]: any;
  };
  visualization_code?: string;
  visualization_base64?: string;
  business_explanation?: string;
}

export interface PipelineState {
  steps: PipelineStep[];
  currentStepId?: string;
  problemDefinition?: ProblemDefinition;
  pipelineAnalysis?: PipelineAnalysis;
  modelResults?: ModelResults;
}


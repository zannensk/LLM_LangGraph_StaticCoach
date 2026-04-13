// API 服务

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export interface ApiResponse<T> {
  success: boolean;
  data?: T;
  error?: string;
  explanation?: string;
}

// Agent 1: 生成问题和模拟数据
export async function generateProblemAndData(
  userInput?: string
): Promise<ApiResponse<any>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/agent1/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ user_input: userInput }),
    });
    return await response.json();
  } catch (error) {
    return {
      success: false,
      error: `网络错误: ${error}`,
    };
  }
}

// Agent 2: 解析问题并预处理
export async function analyzeAndPreprocess(
  problemDefinition: any
): Promise<ApiResponse<any>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/agent2/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(problemDefinition),
    });
    return await response.json();
  } catch (error) {
    return {
      success: false,
      error: `网络错误: ${error}`,
    };
  }
}

// Agent 3: 模型选择和训练
export async function trainModel(
  pipelineAnalysis: any
): Promise<ApiResponse<any>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/agent3/train`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(pipelineAnalysis),
    });
    return await response.json();
  } catch (error) {
    return {
      success: false,
      error: `网络错误: ${error}`,
    };
  }
}

// Master Agent: 完整流程
export async function runFullPipeline(
  userInput?: string
): Promise<ApiResponse<any>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/master/run`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ user_input: userInput }),
    });
    
    if (!response.ok) {
      const errorText = await response.text();
      console.error('API Error:', response.status, errorText);
      return {
        success: false,
        error: `服务器错误 (${response.status}): ${errorText || response.statusText}`,
      };
    }
    
    const data = await response.json();
    return data;
  } catch (error: any) {
    console.error('Network Error:', error);
    return {
      success: false,
      error: `网络错误: ${error.message || error}. 请确保后端服务正在运行 (${API_BASE_URL})`,
    };
  }
}


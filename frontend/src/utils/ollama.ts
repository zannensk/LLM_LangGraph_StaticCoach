// Ollama API 集成工具

export interface OllamaConfig {
  baseUrl?: string;
  model?: string;
}

const DEFAULT_CONFIG: OllamaConfig = {
  baseUrl: 'http://localhost:11434',
  model: 'llama2'
};

export async function callOllama(
  prompt: string,
  config: OllamaConfig = {}
): Promise<string> {
  const { baseUrl = DEFAULT_CONFIG.baseUrl, model = DEFAULT_CONFIG.model } = config;
  
  try {
    const response = await fetch(`${baseUrl}/api/generate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        prompt,
        stream: false,
      }),
    });
    
    if (!response.ok) {
      throw new Error(`Ollama API error: ${response.statusText}`);
    }
    
    const data = await response.json();
    return data.response || '';
  } catch (error) {
    console.error('Ollama API call failed:', error);
    throw error;
  }
}

export function checkOllamaAvailable(baseUrl: string = DEFAULT_CONFIG.baseUrl): Promise<boolean> {
  return fetch(`${baseUrl}/api/tags`)
    .then(res => res.ok)
    .catch(() => false);
}


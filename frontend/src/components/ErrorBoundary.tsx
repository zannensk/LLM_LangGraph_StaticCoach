import React, { Component, ErrorInfo, ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
  errorInfo: ErrorInfo | null;
}

class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null
    };
  }

  static getDerivedStateFromError(error: Error): State {
    return {
      hasError: true,
      error,
      errorInfo: null
    };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught an error:', error, errorInfo);
    this.setState({
      error,
      errorInfo
    });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen w-full bg-slate-950 text-slate-50 flex items-center justify-center p-6">
          <div className="max-w-2xl w-full bg-slate-900 rounded-xl border border-red-500/30 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="text-4xl">⚠️</div>
              <h1 className="text-2xl font-bold text-red-400">应用错误</h1>
            </div>
            
            <div className="bg-slate-800/50 rounded-lg p-4 mb-4 border border-red-500/20">
              <p className="text-slate-200 mb-2">
                <strong className="text-red-400">错误信息：</strong>
              </p>
              <p className="text-sm text-slate-300 font-mono mb-4">
                {this.state.error?.message || '未知错误'}
              </p>
              
              {this.state.errorInfo && (
                <details className="mt-4">
                  <summary className="text-sm text-slate-400 cursor-pointer hover:text-slate-300 mb-2">
                    查看详细错误堆栈
                  </summary>
                  <pre className="text-xs text-slate-400 bg-slate-900/50 p-3 rounded overflow-auto max-h-60">
                    {this.state.errorInfo.componentStack}
                  </pre>
                </details>
              )}
            </div>
            
            <div className="flex gap-3">
              <button
                onClick={() => window.location.reload()}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
              >
                刷新页面
              </button>
              <button
                onClick={() => this.setState({ hasError: false, error: null, errorInfo: null })}
                className="px-4 py-2 bg-slate-700 hover:bg-slate-600 text-white rounded-lg transition-colors"
              >
                重试
              </button>
            </div>
            
            <div className="mt-4 text-xs text-slate-500">
              <p>如果问题持续存在，请：</p>
              <ul className="list-disc list-inside mt-2 space-y-1">
                <li>检查浏览器控制台（F12）获取更多信息</li>
                <li>检查后端服务是否正常运行</li>
                <li>清除浏览器缓存后重试</li>
              </ul>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;


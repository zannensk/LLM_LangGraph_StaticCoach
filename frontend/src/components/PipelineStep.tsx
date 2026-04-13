import React from 'react';
import { PipelineStep as StepType } from '../types';

interface PipelineStepProps {
  step: StepType;
  isActive: boolean;
  onClick: () => void;
  stepNumber: number;
}

export const PipelineStep: React.FC<PipelineStepProps> = ({
  step,
  isActive,
  onClick,
  stepNumber
}) => {
  const getStatusIcon = () => {
    switch (step.status) {
      case 'completed':
        return '✓';
      case 'active':
        return '→';
      case 'error':
        return '✗';
      default:
        return stepNumber;
    }
  };

  const getAgentColor = () => {
    if (step.id.startsWith('step1') || step.id.startsWith('step2')) {
      return {
        bg: 'bg-blue-500/10',
        border: 'border-blue-500/30',
        text: 'text-blue-400',
        hover: 'hover:bg-blue-500/20',
        active: 'bg-blue-500/20 border-blue-500/50',
        iconBg: 'bg-blue-500'
      };
    } else if (step.id.startsWith('step3') || step.id.startsWith('step4') || 
               step.id.startsWith('step5') || step.id.startsWith('step6')) {
      return {
        bg: 'bg-purple-500/10',
        border: 'border-purple-500/30',
        text: 'text-purple-400',
        hover: 'hover:bg-purple-500/20',
        active: 'bg-purple-500/20 border-purple-500/50',
        iconBg: 'bg-purple-500'
      };
    } else {
      return {
        bg: 'bg-emerald-500/10',
        border: 'border-emerald-500/30',
        text: 'text-emerald-400',
        hover: 'hover:bg-emerald-500/20',
        active: 'bg-emerald-500/20 border-emerald-500/50',
        iconBg: 'bg-emerald-500'
      };
    }
  };

  const colors = getAgentColor();

  const getStatusColor = () => {
    switch (step.status) {
      case 'completed':
        return 'bg-emerald-500/20 border-emerald-500/50 text-emerald-400';
      case 'active':
        return colors.active + ' ' + colors.text;
      case 'error':
        return 'bg-red-500/20 border-red-500/50 text-red-400';
      default:
        return `${colors.bg} ${colors.border} ${colors.text}`;
    }
  };

  const getIconBg = () => {
    switch (step.status) {
      case 'completed':
        return 'bg-emerald-500';
      case 'active':
        return colors.iconBg;
      case 'error':
        return 'bg-red-500';
      default:
        return 'bg-slate-700';
    }
  };

  // 判断是否可点击：已完成、进行中、错误状态都可以点击
  const isClickable = step.status !== 'pending';
  
  return (
    <div
      className={`
        relative p-3 rounded-xl border transition-all duration-200
        ${getStatusColor()}
        ${isActive ? 'ring-2 ring-blue-500/50 shadow-lg scale-[1.02]' : ''}
        ${isClickable ? `${colors.hover} cursor-pointer hover:shadow-md` : 'cursor-not-allowed opacity-60'}
      `}
      onClick={(e) => {
        // 允许点击任何非pending状态的步骤
        e.stopPropagation();
        if (isClickable) {
          console.log('PipelineStep clicked:', step.id, 'status:', step.status, 'hasData:', !!step.data);
          onClick();
        } else {
          console.log('PipelineStep not clickable:', step.id, 'status:', step.status);
        }
      }}
    >
      <div className="flex items-center gap-3">
        <div className={`
          w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold text-white
          ${getIconBg()}
          transition-all
        `}>
          {getStatusIcon()}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-xs text-slate-200 leading-tight">
            {step.name}
          </h3>
          {step.status === 'active' && (
            <div className="flex items-center gap-2 mt-1">
              <div className="w-1.5 h-1.5 bg-blue-400 rounded-full animate-pulse"></div>
              <span className="text-[10px] text-slate-400">处理中...</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

import React from 'react';

interface SelectProps {
  value: any;
  onChange: (v: string) => void;
  options: [string, string][];
  placeholder?: string;
  className?: string;
}

export const Select: React.FC<SelectProps> = ({ 
  value, 
  onChange, 
  options, 
  placeholder = "请选择...",
  className = ""
}) => (
  <select
    className={`w-full bg-slate-900 border border-slate-700 rounded px-2 py-1 text-xs text-slate-200 ${className}`}
    value={value ?? ""}
    onChange={(e) => onChange(e.target.value)}
  >
    <option value="">{placeholder}</option>
    {options.map(([v, label]) => (
      <option key={v} value={v}>
        {label}
      </option>
    ))}
  </select>
);


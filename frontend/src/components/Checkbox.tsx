import React from 'react';

interface CheckboxProps {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export const Checkbox: React.FC<CheckboxProps> = ({ label, checked, onChange }) => (
  <label className="inline-flex items-center gap-1 cursor-pointer">
    <input
      type="checkbox"
      className="w-3 h-3 rounded border-slate-600 bg-slate-800 text-emerald-500 focus:ring-emerald-500"
      checked={checked}
      onChange={(e) => onChange(e.target.checked)}
    />
    <span className="text-xs text-slate-300">{label}</span>
  </label>
);


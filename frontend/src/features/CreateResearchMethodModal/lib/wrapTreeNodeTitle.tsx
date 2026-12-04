import { Tooltip } from '@/shared/ui/Tooltip';
import type { ReactNode } from 'react';

/** Поля узла TreeSelect: antd Tooltip в дереве и строка для фильтра/значения в поле. */
export function treeNodeTitleFields(text: string): { title: ReactNode; label: string } {
  return {
    title: (
      <Tooltip title={text} placement="top">
        <span className="method-prefill-tree-node-label">{text}</span>
      </Tooltip>
    ),
    label: text,
  };
}

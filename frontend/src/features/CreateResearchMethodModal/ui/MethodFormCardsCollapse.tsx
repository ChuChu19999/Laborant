import { Collapse } from 'antd';
import { useCollapsibleItemKeys } from '../model/useCollapsibleItemKeys';
import { MethodFormCardDeleteButton } from './MethodFormCardDeleteButton';
import type { ReactNode } from 'react';

type MethodFormCardItem = {
  key: string;
  label: string;
  deleteLabel: string;
  onDelete: () => void;
  children: ReactNode;
};

type MethodFormCardsCollapseProps = {
  items: MethodFormCardItem[];
  collapseAllSignal?: number;
};

function toKeyList(keys: string | string[]): string[] {
  return Array.isArray(keys) ? keys : [keys];
}

/** Сворачиваемые карточки переменных и условий внутри секции формы метода. */
export function MethodFormCardsCollapse({
  items,
  collapseAllSignal = 0,
}: MethodFormCardsCollapseProps) {
  const itemKeys = items.map(item => item.key);
  const [openKeys, setOpenKeys] = useCollapsibleItemKeys(itemKeys, collapseAllSignal);

  if (items.length === 0) {
    return null;
  }

  return (
    <Collapse
      className="method-form-cards"
      activeKey={openKeys}
      onChange={keys => setOpenKeys(toKeyList(keys))}
      items={items.map(item => ({
        key: item.key,
        label: item.label,
        extra: <MethodFormCardDeleteButton label={item.deleteLabel} onClick={item.onDelete} />,
        children: item.children,
      }))}
    />
  );
}

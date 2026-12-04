import React from 'react';
import { Tooltip as AntTooltip } from 'antd';
import { CircleHelpIcon } from '../icons';
import './Tooltip.css';

interface TooltipLocalProps extends Omit<
  React.ComponentProps<typeof AntTooltip>,
  'placement' | 'trigger'
> {
  placement?: 'top' | 'bottom' | 'left' | 'right';
  trigger?: 'hover' | 'focus' | 'click';
  children?: React.ReactNode;
  title?: React.ReactNode;
}

const TooltipLocal = ({
  placement = 'right',
  trigger = 'hover',
  children,
  ...props
}: TooltipLocalProps) => {
  const content = children ?? <CircleHelpIcon size={22} className="animated-icon" />;
  const wrapperClassName = children ? 'tooltip-trigger' : 'tooltip-icon-wrapper';
  return (
    <AntTooltip placement={placement} trigger={trigger} {...props}>
      <span className={wrapperClassName}>{content}</span>
    </AntTooltip>
  );
};

export default TooltipLocal;

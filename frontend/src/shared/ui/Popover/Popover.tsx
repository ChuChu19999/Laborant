import { Popover as AntPopover } from 'antd';
import type { PopoverProps } from 'antd';

/** Обёртка antd Popover: для подсказок со ссылками и действиями. */
const Popover = ({ mouseLeaveDelay = 0.4, trigger = 'hover', ...props }: PopoverProps) => {
  return <AntPopover mouseLeaveDelay={mouseLeaveDelay} trigger={trigger} {...props} />;
};

export default Popover;

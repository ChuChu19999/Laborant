import { Helmet } from 'react-helmet';
import { LottieAnimation } from '@/shared/ui/LottieAnimation';
import type { ReactNode } from 'react';
import './ErrorCard.css';

interface ErrorCardProps {
  title: string;
  text: string;
  loadAnimation: () => Promise<{ default: object }>;
  actions?: ReactNode;
}

const ErrorCard = ({ title, text, loadAnimation, actions }: ErrorCardProps) => {
  return (
    <div className="error-card-wrapper">
      <Helmet>
        <title>{title}</title>
      </Helmet>

      <div className="layout">
        <div className="error-card-animation">
          <LottieAnimation loadAnimation={loadAnimation} />
        </div>

        <div className="text">
          <p className="text-title">Упс!</p>
          <p className="text-main">{text}</p>
          {actions ? <div className="error-card-actions">{actions}</div> : null}
        </div>
      </div>
    </div>
  );
};

export default ErrorCard;

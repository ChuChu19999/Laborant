import { useEffect, useState, type ComponentType, type CSSProperties } from 'react';
import { Spin } from '@/shared/ui/Spin';
import './LottieAnimation.css';

type LottieComponent = ComponentType<{
  animationData: object;
  loop?: boolean;
  autoplay?: boolean;
  className?: string;
  style?: CSSProperties;
  rendererSettings?: {
    preserveAspectRatio?: string;
    viewBoxOnly?: boolean;
  };
}>;

interface LottieAnimationProps {
  loadAnimation: () => Promise<{ default: object }>;
  className?: string;
  loop?: boolean;
  style?: CSSProperties;
}

const LottieAnimation = ({
  loadAnimation,
  className,
  loop = true,
  style,
}: LottieAnimationProps) => {
  const [ready, setReady] = useState<{
    Lottie: LottieComponent;
    animationData: object;
  } | null>(null);

  useEffect(() => {
    let cancelled = false;

    void Promise.all([import('lottie-react'), loadAnimation()]).then(
      ([lottieModule, animationModule]) => {
        if (cancelled) {
          return;
        }

        setReady({
          Lottie: lottieModule.default,
          animationData: animationModule.default,
        });
      }
    );

    return () => {
      cancelled = true;
    };
  }, [loadAnimation]);

  if (!ready) {
    return (
      <div className={`lottie-animation-fallback ${className ?? ''}`} style={style}>
        <Spin />
      </div>
    );
  }

  const { Lottie, animationData } = ready;

  return (
    <Lottie
      animationData={animationData}
      loop={loop}
      autoplay
      className={className}
      style={{ width: '100%', height: '100%', ...style }}
      rendererSettings={{
        preserveAspectRatio: 'xMidYMid meet',
      }}
    />
  );
};

export default LottieAnimation;

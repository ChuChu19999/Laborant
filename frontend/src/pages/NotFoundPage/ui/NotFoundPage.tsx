import { useNavigate } from 'react-router-dom';
import { loadAccessDeniedAnimation } from '@/shared/assets';
import { Button } from '@/shared/ui/Button';
import { ErrorCard } from '@/shared/ui/ErrorCard';
import './NotFoundPage.css';

const NotFoundPage = () => {
  const navigate = useNavigate();

  return (
    <div className="page404-wrapper">
      <ErrorCard
        title="Ошибка 404"
        text="Кажется, вы зашли не на ту страницу"
        loadAnimation={loadAccessDeniedAnimation}
        actions={
          <Button type="primary" onClick={() => void navigate('/')}>
            На главную
          </Button>
        }
      />
    </div>
  );
};

export default NotFoundPage;

import { Link } from 'react-router-dom';
import {
  DICTIONARY_HINT_NO_ACCESS_DEFAULT,
  DICTIONARY_HINT_NO_ACCESS_ENGINEER,
  DICTIONARY_SOURCES,
  buildDictionarySourcePath,
  canAccessDictionarySource,
  isDictionaryHintEngineer,
  type DictionarySourceKey,
} from '../../lib/dictionarySourceHint';
import { usePermissionsContext } from '../../lib/permissions';
import './DictionarySourceHint.css';

interface DictionarySourceHintProps {
  source: DictionarySourceKey;
  laboratoryId?: number | null;
  departmentId?: number | null;
}

/** Текст подсказки: откуда варианты списка и ссылка или сообщение про доступ. */
const DictionarySourceHint = ({
  source,
  laboratoryId,
  departmentId,
}: DictionarySourceHintProps) => {
  const { permissionsData } = usePermissionsContext();
  const { pageTitle } = DICTIONARY_SOURCES[source];
  const canAccess = canAccessDictionarySource(source, permissionsData, laboratoryId, departmentId);
  const path = buildDictionarySourcePath(source, laboratoryId, departmentId);
  const isEngineer = isDictionaryHintEngineer(permissionsData.role_types);

  return (
    <span className="dictionary-source-hint">
      Варианты выбора в этом списке задаются в справочнике на странице{' '}
      {canAccess ? (
        <Link to={path} className="dictionary-source-hint__link">
          «{pageTitle}»
        </Link>
      ) : (
        <>«{pageTitle}»</>
      )}
      .
      {!canAccess ? (
        <> {isEngineer ? DICTIONARY_HINT_NO_ACCESS_ENGINEER : DICTIONARY_HINT_NO_ACCESS_DEFAULT}</>
      ) : null}
    </span>
  );
};

export default DictionarySourceHint;

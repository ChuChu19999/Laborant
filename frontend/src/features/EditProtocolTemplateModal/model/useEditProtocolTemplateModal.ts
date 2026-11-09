import { useEffect, useState } from 'react';
import {
  type CellStyle,
  useAvailableProtocolTemplates,
  useCreateProtocolTemplate,
  useProtocolTemplate,
  useSaveProtocolTemplateExcelSection,
  useUpdateProtocolTemplate,
} from '@/entities/Protocol';
import { extractErrorMessage } from '@/shared/lib/errors';
import { notify } from '@/shared/lib/notify';

export const PROTOCOL_TEMPLATE_SECTIONS = [
  {
    id: 'header',
    name: 'Шапка',
    description: 'Редактирование шапки протокола',
  },
] as const;

export const DEFAULT_FOOTER_FONT_SIZE = 11;

export type ProtocolTemplateSection = (typeof PROTOCOL_TEMPLATE_SECTIONS)[number];

export type UseEditProtocolTemplateModalParams = {
  open: boolean;
  onClose: () => void;
  laboratoryId: number;
  departmentId?: number;
};

const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.readAsDataURL(file);
    reader.onload = () => {
      const result = reader.result as string;
      const base64 = result.split(',')[1];
      if (base64 === undefined) {
        reject(new Error('Ошибка при чтении файла шаблона'));
        return;
      }
      resolve(base64);
    };
    reader.onerror = () => reject(new Error('Не удалось прочитать файл шаблона'));
  });
};

/** Оркестрация модалки шаблонов протоколов: выбор/создание/Excel-секции. */
export const useEditProtocolTemplateModal = ({
  open,
  onClose,
  laboratoryId,
  departmentId,
}: UseEditProtocolTemplateModalParams) => {
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedSection, setSelectedSection] = useState<ProtocolTemplateSection | null>(null);
  const [isCreatingNew, setIsCreatingNew] = useState(false);
  const [newTemplateName, setNewTemplateName] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [footerFontSize, setFooterFontSize] = useState(DEFAULT_FOOTER_FONT_SIZE);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [excelData, setExcelData] = useState<(string | null)[][] | null>(null);
  const [cellStyles, setCellStyles] = useState<Record<string, CellStyle>>({});

  const createTemplateMutation = useCreateProtocolTemplate();
  const updateTemplateMutation = useUpdateProtocolTemplate();
  const saveExcelSectionMutation = useSaveProtocolTemplateExcelSection();

  const { data: availableTemplates = [], isLoading: templatesLoading } =
    useAvailableProtocolTemplates(laboratoryId, departmentId, open && !!laboratoryId);
  const templates = availableTemplates.filter(t => !t.deleted_at);

  const { data: activeTemplate, isLoading: templateLoading } = useProtocolTemplate(
    selectedTemplateId,
    open && !!selectedTemplateId
  );

  useEffect(() => {
    if (!open) {
      setSelectedTemplateId(null);
      setSelectedSection(null);
      setIsCreatingNew(false);
      setNewTemplateName('');
      setSelectedFile(null);
      setFooterFontSize(DEFAULT_FOOTER_FONT_SIZE);
      setErrors({});
      setExcelData(null);
      setCellStyles({});
    }
  }, [open]);

  useEffect(() => {
    if (activeTemplate?.footer_font_size != null) {
      setFooterFontSize(activeTemplate.footer_font_size);
    }
  }, [activeTemplate?.id, activeTemplate?.footer_font_size]);

  const handleTemplateChange = (value: unknown) => {
    if (value === 'new') {
      setIsCreatingNew(true);
      setSelectedTemplateId(null);
      setSelectedSection(null);
      setFooterFontSize(DEFAULT_FOOTER_FONT_SIZE);
    } else if (typeof value === 'number') {
      setIsCreatingNew(false);
      setSelectedTemplateId(value);
    }
  };

  const handleFileSelect = (file: File) => {
    setSelectedFile(file);
    setErrors(prev => ({ ...prev, file: '' }));
    return false;
  };

  const clearSelectedFile = () => {
    setSelectedFile(null);
    setErrors(prev => ({ ...prev, file: '' }));
  };

  const updateNewTemplateName = (value: string) => {
    setNewTemplateName(value);
    setErrors(prev => ({ ...prev, name: '' }));
  };

  const updateFooterFontSize = (value: number | null) => {
    setFooterFontSize(value ?? DEFAULT_FOOTER_FONT_SIZE);
    setErrors(prev => ({ ...prev, footer_font_size: '' }));
  };

  const handleCreateNewTemplate = async () => {
    if (!newTemplateName.trim()) {
      setErrors(prev => ({ ...prev, name: 'Введите название шаблона' }));
      return;
    }

    if (!selectedFile) {
      setErrors(prev => ({ ...prev, file: 'Выберите файл шаблона' }));
      return;
    }

    if (!Number.isInteger(footerFontSize) || footerFontSize < 1 || footerFontSize > 72) {
      setErrors(prev => ({
        ...prev,
        footer_font_size: 'Укажите размер шрифта от 1 до 72',
      }));
      return;
    }

    try {
      setLoading(true);
      const fileBase64 = await fileToBase64(selectedFile);

      const createdTemplate = await createTemplateMutation.mutateAsync({
        name: newTemplateName.trim(),
        file_name: selectedFile.name,
        file: fileBase64,
        laboratory_id: laboratoryId,
        department_id: departmentId,
        footer_font_size: footerFontSize,
      });
      setSelectedTemplateId(createdTemplate.id);
      setIsCreatingNew(false);
      setNewTemplateName('');
      setSelectedFile(null);
      setFooterFontSize(createdTemplate.footer_font_size ?? DEFAULT_FOOTER_FONT_SIZE);
      notify.success('Шаблон успешно добавлен');
    } catch (error) {
      notify.error(extractErrorMessage(error, 'Не удалось добавить шаблон'));
    } finally {
      setLoading(false);
    }
  };

  const handleSectionSelect = (section: ProtocolTemplateSection) => {
    setSelectedSection(section);
  };

  const handleDataChange = (
    newData: (string | null)[][],
    newTemplateId: number | null,
    styles: Record<string, CellStyle> | null
  ) => {
    setExcelData(newData);
    if (styles !== null) {
      setCellStyles(styles);
    }
    if (newTemplateId && selectedTemplateId !== newTemplateId) {
      setSelectedTemplateId(newTemplateId);
    }
  };

  const handleBackToSections = () => {
    setSelectedSection(null);
  };

  const handleSaveFooterFontSize = async () => {
    if (!activeTemplate) {
      return;
    }
    if (!Number.isInteger(footerFontSize) || footerFontSize < 1 || footerFontSize > 72) {
      setErrors(prev => ({
        ...prev,
        footer_font_size: 'Укажите размер шрифта от 1 до 72',
      }));
      return;
    }
    if (footerFontSize === activeTemplate.footer_font_size) {
      notify.info('Размер шрифта колонтитула не изменился');
      return;
    }
    setLoading(true);
    try {
      const updated = await updateTemplateMutation.mutateAsync({
        id: activeTemplate.id,
        data: { footer_font_size: footerFontSize },
      });
      setFooterFontSize(updated.footer_font_size);
      notify.success('Размер шрифта колонтитула сохранён');
    } catch (error) {
      notify.error(extractErrorMessage(error, 'Не удалось сохранить размер шрифта'));
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      if (isCreatingNew) {
        await handleCreateNewTemplate();
        return;
      }

      if (!activeTemplate) {
        notify.info('Выберите шаблон для редактирования');
        return;
      }

      if (!selectedSection) {
        await handleSaveFooterFontSize();
        return;
      }

      setLoading(true);

      if (selectedSection.id === 'header') {
        if (!excelData) {
          notify.error('Нет данных для сохранения');
          setLoading(false);
          return;
        }

        const formData = new FormData();
        formData.append('data', JSON.stringify(excelData));
        formData.append('styles', JSON.stringify(cellStyles));
        formData.append('template_id', activeTemplate.id.toString());
        formData.append('section', selectedSection.id);

        const response = await saveExcelSectionMutation.mutateAsync(formData);

        if (response.template_id) {
          setSelectedTemplateId(response.template_id);
        }

        notify.success('Изменения сохранены');
        setSelectedSection(null);
        return;
      }
    } catch (error) {
      notify.error(extractErrorMessage(error, 'Ошибка при сохранении изменений'));
    } finally {
      setLoading(false);
    }
  };

  const handleModalClose = () => {
    setSelectedTemplateId(null);
    setSelectedSection(null);
    setIsCreatingNew(false);
    setNewTemplateName('');
    setSelectedFile(null);
    setFooterFontSize(DEFAULT_FOOTER_FONT_SIZE);
    setErrors({});
    setExcelData(null);
    setCellStyles({});
    onClose();
  };

  return {
    selectedTemplateId,
    loading,
    selectedSection,
    isCreatingNew,
    newTemplateName,
    selectedFile,
    footerFontSize,
    errors,
    templates,
    templatesLoading,
    activeTemplate,
    templateLoading,
    sections: PROTOCOL_TEMPLATE_SECTIONS,
    handleTemplateChange,
    handleFileSelect,
    clearSelectedFile,
    updateNewTemplateName,
    updateFooterFontSize,
    handleSectionSelect,
    handleDataChange,
    handleBackToSections,
    handleSave,
    handleModalClose,
  };
};
